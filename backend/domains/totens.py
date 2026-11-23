"""
backend/domains/totens.py: Casos de Uso para Gestão da Frota de Totens e Estações Kiosk (ADR-007).
"""
import uuid
import secrets
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field

from ..calculation_engine import CalculationEngine
from ..core.exceptions import (
    BusinessRuleError,
    UnauthorizedError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import (
    TotensRepositoryPort,
    RepPRepositoryPort,
    ColaboradoresRepositoryPort,
    BiometriaFacialPort,
)
from ..security import SecurityEngine
from .rep_p import ComandoRegistroMarcacao, EvidenciaAutenticacao, registrar_marcacao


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


def _resolver_empresa_totem(
    totem: dict,
    rep_p_repo: RepPRepositoryPort,
    colab_repo: ColaboradoresRepositoryPort,
) -> dict:
    empresa = rep_p_repo.buscar_empresa_por_id(totem.get("empresa_id"))
    if not empresa:
        empresa = colab_repo.obter_empresa_padrao()
    return empresa


def _validar_colaborador_ativo(colab: dict) -> None:
    if colab.get("status_contratual") and colab["status_contratual"].lower() != "ativo":
        raise BusinessRuleError("Colaborador inativo no sistema.")


def _autenticar_colaborador_pin_com_codigo(
    identificador: str,
    pin: str,
    colab_repo: ColaboradoresRepositoryPort,
) -> Tuple[Optional[dict], Optional[Tuple[str, Exception]]]:
    ident = identificador.strip()
    ident_limpo = re.sub(r"\D", "", ident)

    colab = colab_repo.buscar_colaborador_por_matricula(ident)
    if not colab:
        colab = colab_repo.buscar_colaborador_por_cpf(ident)
    if not colab and ident_limpo:
        colab = colab_repo.buscar_colaborador_por_cpf(ident_limpo)
    if not colab:
        return None, (
            "COLABORADOR_NAO_ENCONTRADO",
            ResourceNotFoundError("Colaborador não encontrado com a matrícula ou CPF informado."),
        )

    try:
        _validar_colaborador_ativo(colab)
    except BusinessRuleError as exc:
        return None, ("COLABORADOR_INATIVO", exc)

    if not colab.get("pin_ponto_hash"):
        return None, (
            "PIN_NAO_CADASTRADO",
            BusinessRuleError("Colaborador não possui PIN de ponto cadastrado."),
        )

    if not SecurityEngine.verify_password(pin, colab["pin_ponto_hash"]):
        return None, (
            "PIN_INCORRETO",
            BusinessRuleError("PIN de ponto incorreto."),
        )

    return colab, None


def _autenticar_colaborador_pin(
    identificador: str,
    pin: str,
    colab_repo: ColaboradoresRepositoryPort,
) -> dict:
    colab, erro = _autenticar_colaborador_pin_com_codigo(identificador, pin, colab_repo)
    if erro is not None:
        raise erro[1]
    return colab  # type: ignore[return-value]


def _montar_resposta_totem(colab: dict, res_core: dict, mensagem: str) -> dict:
    comprovante = res_core["comprovante"]
    nome_completo = colab.get("nome", "")
    primeiro_nome = nome_completo.split()[0] if nome_completo else ""
    resposta = {
        "sucesso": True,
        "mensagem": mensagem,
        "colaborador_id": colab["id"],
        "colaborador_nome": nome_completo,
        "primeiro_nome": primeiro_nome,
        "nsr": comprovante["nsr"],
        "data_hora_marcacao": comprovante["data_hora_marcacao"],
        "hash_sha256": comprovante["hash_sha256"],
        "alerta_auditoria": res_core.get("alerta_auditoria"),
        "comprovante": comprovante,
    }
    score_facial = res_core.get("reconhecimento_facial_score")
    if score_facial is not None:
        resposta["score_facial"] = score_facial
    return resposta


def processar_fallback_pin_totem_dominio(
    req: TotemFallbackPinRequest,
    totem: dict,
    rep_p_repo: RepPRepositoryPort,
    colab_repo: ColaboradoresRepositoryPort,
) -> dict:
    try:
        empresa = _resolver_empresa_totem(totem, rep_p_repo, colab_repo)
        colab = _autenticar_colaborador_pin(req.identificador, req.pin, colab_repo)

        comando = ComandoRegistroMarcacao(
            tipo_coletor="05",
            indicador_conexao="0",
            latitude=empresa.get("lat_sede"),
            longitude=empresa.get("lng_sede"),
            precisao_gps=5.0,
            foto_base64=req.foto_base64,
            idempotency_key=req.idempotency_key,
            data_hora_marcacao=req.data_hora_marcacao,
            device_id=totem.get("identificador_dispositivo"),
            alerta_extra="BIOMETRIA_FALLBACK_PIN",
            evidencia=EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=True),
        )

        res_core = registrar_marcacao(
            repo=rep_p_repo,
            colab=colab,
            empresa=empresa,
            comando=comando,
        )

        return _montar_resposta_totem(colab, res_core, "Ponto registrado com sucesso via PIN!")
    finally:
        rep_p_repo.fechar()


class TotemReconhecerRegistrarRequest(BaseModel):
    foto_base64: str = Field(..., min_length=10, description="Frame capturado pelo totem em base64")
    liveness_confirmado: Optional[bool] = True
    idempotency_key: Optional[str] = None
    data_hora_marcacao: Optional[str] = None


def processar_reconhecimento_e_registro_totem_dominio(
    req: TotemReconhecerRegistrarRequest,
    totem: dict,
    rep_p_repo: RepPRepositoryPort,
    colab_repo: ColaboradoresRepositoryPort,
    biometria_port: BiometriaFacialPort,
) -> dict:
    try:
        # 1. Prova de vida (Liveness passivo)
        liveness_ok, score_liveness, motivo = biometria_port.validar_liveness(req.foto_base64)
        if not liveness_ok or score_liveness < 0.5:
            raise BusinessRuleError(f"Falha na prova de vida (liveness): {motivo}. Por favor, posicione-se em frente à câmera ou utilize seu PIN de ponto.")

        # 2. Extração do embedding do frame enviado
        vetor_captura = biometria_port.extrair_embedding(req.foto_base64)

        # 3. Listagem de biometrias ativas da organização
        biometrias = colab_repo.listar_biometrias_ativas()
        if not biometrias:
            raise BusinessRuleError("Nenhuma biometria cadastrada no sistema. Utilize o PIN de ponto.")

        melhor_match = None
        maior_score = 0.0

        for bio in biometrias:
            try:
                vetor_cadastrado = json.loads(bio["embedding_vetor"])
                score = biometria_port.calcular_similaridade(vetor_captura, vetor_cadastrado)
                if score > maior_score:
                    maior_score = score
                    melhor_match = bio
            except Exception:
                continue

        # Threshold de 85% para match facial
        if not melhor_match or maior_score < 0.85:
            raise BusinessRuleError(f"Face não reconhecida com confiança suficiente (score: {round(maior_score * 100, 1)}% < 85%). Por favor, tente novamente ou utilize o PIN de ponto.")

        # 4. Obter empresa/filial do totem e validar colaborador ativo
        empresa = _resolver_empresa_totem(totem, rep_p_repo, colab_repo)

        colab = colab_repo.buscar_colaborador_detalhe(melhor_match["colaborador_id"])
        if not colab:
            raise ResourceNotFoundError("Colaborador associado à face não encontrado.")

        _validar_colaborador_ativo(colab)

        # 5. Registro do Ponto sob coletor 05 (Totem Compartilhado)
        comando = ComandoRegistroMarcacao(
            tipo_coletor="05",
            indicador_conexao="0",
            latitude=empresa.get("lat_sede"),
            longitude=empresa.get("lng_sede"),
            precisao_gps=5.0,
            foto_base64=req.foto_base64,
            idempotency_key=req.idempotency_key,
            data_hora_marcacao=req.data_hora_marcacao,
            device_id=totem.get("identificador_dispositivo"),
            evidencia=EvidenciaAutenticacao(
                score_facial=round(maior_score, 4),
                dispositivo_confiavel=True,
            ),
        )

        res_core = registrar_marcacao(
            repo=rep_p_repo,
            colab=colab,
            empresa=empresa,
            comando=comando,
        )

        return _montar_resposta_totem(
            colab,
            res_core,
            "Ponto registrado com sucesso via Reconhecimento Facial!",
        )
    finally:
        rep_p_repo.fechar()


class TotemBatidaOfflineItem(BaseModel):
    identificador: str = Field(..., description="Matrícula ou CPF")
    pin: str = Field(..., min_length=4, max_length=10)
    foto_base64: Optional[str] = None
    idempotency_key: str = Field(..., description="Chave de idempotência")
    data_hora_marcacao: str = Field(..., description="Timestamp ISO gerado localmente")


class TotemSincronizarRequest(BaseModel):
    batidas: List[TotemBatidaOfflineItem]


def _offline_sort_key(pair: Tuple[int, TotemBatidaOfflineItem]) -> Tuple[int, object]:
    _, item = pair
    try:
        return (0, CalculationEngine.parse_iso_datetime(item.data_hora_marcacao))
    except Exception:
        return (1, item.data_hora_marcacao or "")


def sincronizar_batidas_offline_totem_dominio(
    req: TotemSincronizarRequest,
    totem: dict,
    rep_p_repo: RepPRepositoryPort,
    colab_repo: ColaboradoresRepositoryPort,
) -> dict:
    try:
        empresa = _resolver_empresa_totem(totem, rep_p_repo, colab_repo)

        detalhes = []
        falhas = []
        qtd_sucesso = 0

        batidas_ordenadas = sorted(enumerate(req.batidas), key=_offline_sort_key)

        for orig_idx, item in batidas_ordenadas:
            colab, erro_info = _autenticar_colaborador_pin_com_codigo(
                item.identificador, item.pin, colab_repo
            )
            if erro_info is not None:
                codigo_erro, exc = erro_info
                falhas.append({
                    "index": orig_idx,
                    "idempotency_key": item.idempotency_key,
                    "identificador": item.identificador,
                    "motivo": getattr(exc, "detail", str(exc)),
                    "codigo_erro": codigo_erro,
                })
                continue

            comando = ComandoRegistroMarcacao(
                tipo_coletor="05",
                indicador_conexao="1",
                latitude=empresa.get("lat_sede"),
                longitude=empresa.get("lng_sede"),
                precisao_gps=5.0,
                foto_base64=item.foto_base64,
                idempotency_key=item.idempotency_key,
                data_hora_marcacao=item.data_hora_marcacao,
                device_id=totem.get("identificador_dispositivo"),
                alerta_extra="BIOMETRIA_FALLBACK_PIN",
                evidencia=EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=True),
            )

            res_core = registrar_marcacao(
                repo=rep_p_repo,
                colab=colab,
                empresa=empresa,
                comando=comando,
            )

            comprovante = res_core["comprovante"]
            detalhes.append({
                "colaborador_id": colab["id"],
                "colaborador_nome": colab["nome"],
                "nsr": comprovante["nsr"],
                "data_hora_marcacao": comprovante["data_hora_marcacao"],
                "hash_sha256": comprovante["hash_sha256"],
                "hash_anterior": comprovante.get("hash_anterior"),
                "tipo_coletor": "05",
                "coletor": comprovante.get("coletor", "Totem Compartilhado"),
                "indicador_conexao": comprovante.get("indicador_conexao", "1"),
                "idempotency_key": item.idempotency_key
            })
            qtd_sucesso += 1

        return {
            "sucesso": True,
            "total_enviadas": len(req.batidas),
            "sincronizadas": qtd_sucesso,
            "detalhes": detalhes,
            "falhas": falhas,
        }
    finally:
        rep_p_repo.fechar()
