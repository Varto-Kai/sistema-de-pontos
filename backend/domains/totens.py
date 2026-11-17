"""
backend/domains/totens.py: Casos de Uso para Gestão da Frota de Totens e Estações Kiosk (ADR-007).
"""
import uuid
import secrets
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field

from ..core.exceptions import (
    BusinessRuleError,
    UnauthorizedError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import TotensRepositoryPort, RepPRepositoryPort, ColaboradoresRepositoryPort
from ..security import SecurityEngine
from .rep_p import RegistroPontoRequest, _gravar_ponto_core


class ParearTotemRequest(BaseModel):
    empresa_id: int = Field(..., description="ID da filial ou estabelecimento físico")
    nome: str = Field(..., min_length=3, max_length=100, description="Nome de identificação do Totem")
    local_instalacao: Optional[str] = Field(None, max_length=150, description="Ex: Portaria Principal, Recepção Térreo")


class HeartbeatTotemRequest(BaseModel):
    bateria_nivel: Optional[int] = Field(None, ge=0, le=100, description="Nível de carga da bateria (0-100)")
    versao_app: Optional[str] = Field(None, max_length=20, description="Versão do software kiosk em execução")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def autenticar_estacao_totem(token: Optional[str], repo: TotensRepositoryPort) -> dict:
    if not token or not isinstance(token, str):
        raise UnauthorizedError("Token de Estação Totem ausente no cabeçalho X-Totem-Token.")

    thash = _hash_token(token.strip())
    totem = repo.buscar_totem_por_token_hash(thash)
    if not totem:
        raise UnauthorizedError("Estação Totem não reconhecida ou credencial inválida.")

    if not totem.get("ativo"):
        raise UnauthorizedError("Esta estação Totem foi revogada pelo administrador.")

    return totem


def parear_novo_totem_dominio(
    req: ParearTotemRequest,
    user: dict,
    repo: TotensRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Apenas administradores e gestores podem provisionar novas estações de Totem.")

    raw_token = f"kiosk_sec_{secrets.token_urlsafe(32)}"
    thash = _hash_token(raw_token)
    device_id = str(uuid.uuid4())

    dados = {
        "empresa_id": req.empresa_id,
        "identificador_dispositivo": device_id,
        "token_hash": thash,
        "nome": req.nome.strip(),
        "local_instalacao": req.local_instalacao.strip() if req.local_instalacao else None,
        "ip_origem": client_ip,
        "criado_por_usuario_id": user.get("id"),
    }

    totem = repo.criar_totem(dados)

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="TOTEM_PAREADO",
        tipo_recurso="totens",
        recurso_id=str(totem["id"]),
        detalhes=json.dumps({
            "nome": req.nome,
            "empresa_id": req.empresa_id,
            "identificador_dispositivo": device_id
        }),
        ip_origem=client_ip
    )

    return {
        "sucesso": True,
        "totem_id": totem["id"],
        "token": raw_token,
        "identificador_dispositivo": device_id,
        "nome": totem["nome"],
        "mensagem": "Estação Totem pareada com sucesso."
    }


def processar_heartbeat_totem_dominio(
    totem: dict,
    req: HeartbeatTotemRequest,
    repo: TotensRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    repo.atualizar_heartbeat_totem(
        totem_id=totem["id"],
        bateria_nivel=req.bateria_nivel,
        versao_app=req.versao_app,
        ip_origem=client_ip,
    )
    return {
        "status": "ok",
        "timestamp_servidor": datetime.now().isoformat(),
        "totem_id": totem["id"],
        "nome": totem["nome"],
    }


def listar_frota_totens_dominio(
    user: dict,
    repo: TotensRepositoryPort,
    empresa_id: Optional[int] = None,
) -> List[dict]:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Acesso restrito ao DP e administradores.")

    totens = repo.listar_totens(empresa_id=empresa_id)
    agora = datetime.now()

    resultado = []
    for t in totens:
        item = dict(t)
        # Calcula status online: último ping registrado nos últimos 300 segundos (5 min)
        is_online = False
        if item.get("ultimo_ping_at") and item.get("ativo"):
            try:
                ping_dt = datetime.fromisoformat(item["ultimo_ping_at"].replace("Z", ""))
                is_online = (agora - ping_dt).total_seconds() <= 300
            except Exception:
                pass

        item["is_online"] = is_online
        item["ativo"] = bool(item.get("ativo"))
        # Não expõe hash do token na listagem
        item.pop("token_hash", None)
        resultado.append(item)

    return resultado


def revogar_totem_dominio(
    totem_id: int,
    user: dict,
    repo: TotensRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Apenas administradores podem revogar totens.")

    totem = repo.buscar_totem_por_id(totem_id)
    if not totem:
        raise ResourceNotFoundError(f"Totem {totem_id} não encontrado.")

    repo.revogar_totem(totem_id)

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="TOTEM_REVOGADO",
        tipo_recurso="totens",
        recurso_id=str(totem_id),
        detalhes=json.dumps({"nome": totem.get("nome"), "motivo": "Revogação pelo administrador"}),
        ip_origem=client_ip,
    )

    return {
        "sucesso": True,
        "totem_id": totem_id,
        "mensagem": f"Totem '{totem.get('nome')}' revogado com sucesso."
    }


class TotemFallbackPinRequest(BaseModel):
    identificador: str = Field(..., min_length=1, description="Matrícula ou CPF")
    pin: str = Field(..., min_length=4, max_length=10, description="PIN numérico de ponto")
    foto_base64: Optional[str] = None
    idempotency_key: Optional[str] = None
    data_hora_marcacao: Optional[str] = None


def processar_fallback_pin_totem_dominio(
    req: TotemFallbackPinRequest,
    totem: dict,
    rep_p_repo: RepPRepositoryPort,
    colab_repo: ColaboradoresRepositoryPort,
) -> dict:
    empresa = rep_p_repo.buscar_empresa_por_id(totem.get("empresa_id"))
    if not empresa:
        empresa = colab_repo.obter_empresa_padrao()

    ident = req.identificador.strip()
    ident_limpo = re.sub(r"\D", "", ident)

    colab = colab_repo.buscar_colaborador_por_matricula(ident)
    if not colab:
        colab = colab_repo.buscar_colaborador_por_cpf(ident)
    if not colab and ident_limpo:
        colab = colab_repo.buscar_colaborador_por_cpf(ident_limpo)
    if not colab:
        raise ResourceNotFoundError("Colaborador não encontrado com a matrícula ou CPF informado.")

    if colab.get("status_contratual") and colab["status_contratual"].lower() != "ativo":
        raise BusinessRuleError("Colaborador inativo no sistema.")

    if not colab.get("pin_ponto_hash"):
        raise BusinessRuleError("Colaborador não possui PIN de ponto cadastrado.")

    if not SecurityEngine.verify_password(req.pin, colab["pin_ponto_hash"]):
        raise BusinessRuleError("PIN de ponto incorreto.")

    ponto_req = RegistroPontoRequest(
        colaborador_id=colab["id"],
        senha="TOTEM_FALLBACK_PIN",
        tipo_coletor="05",
        indicador_conexao="0",
        latitude=empresa.get("lat_sede"),
        longitude=empresa.get("lng_sede"),
        precisao_gps=5.0,
        foto_base64=req.foto_base64,
        idempotency_key=req.idempotency_key,
        data_hora_marcacao=req.data_hora_marcacao,
        device_id=totem.get("identificador_dispositivo")
    )

    res_core = _gravar_ponto_core(
        repo=rep_p_repo,
        colab=colab,
        empresa=empresa,
        req=ponto_req,
        alerta_extra="BIOMETRIA_FALLBACK_PIN"
    )

    comprovante = res_core["comprovante"]
    nome_completo = colab.get("nome", "")
    primeiro_nome = nome_completo.split()[0] if nome_completo else ""

    return {
        "sucesso": True,
        "mensagem": "Ponto registrado com sucesso via PIN!",
        "colaborador_id": colab["id"],
        "colaborador_nome": nome_completo,
        "primeiro_nome": primeiro_nome,
        "nsr": comprovante["nsr"],
        "data_hora_marcacao": comprovante["data_hora_marcacao"],
        "hash_sha256": comprovante["hash_sha256"],
        "alerta_auditoria": res_core.get("alerta_auditoria"),
        "comprovante": comprovante
    }
