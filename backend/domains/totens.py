"""
backend/domains/totens.py: Casos de Uso para Gestão da Frota de Totens e Estações Kiosk (ADR-007).
"""
import uuid
import secrets
import hashlib
import json
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field

from ..core.exceptions import (
    BusinessRuleError,
    UnauthorizedError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import TotensRepositoryPort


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
