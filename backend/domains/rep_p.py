"""
Domínio 1 — Coleta REP-P, Cadeia SHA-256 & Sincronização Offline (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de `RepPRepositoryPort`, `Portaria671AFD`, `CalculationEngine` e `SecurityEngine`.
"""
import math
import uuid
import base64
from datetime import datetime, date, timedelta, timezone
from typing import Optional, List, Union
from pydantic import BaseModel, ConfigDict, Field

from ..core.exceptions import (
    BusinessRuleError,
    UnauthorizedError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..services.error_reporter import (
    ErroGravacaoOficialPonto,
    registrar_erro_ponto,
)
from ..core.ports import RepPRepositoryPort
from ..portaria671 import Portaria671AFD
from ..calculation_engine import CalculationEngine
from ..security import SecurityEngine


# ==========================================
# Contratos de Entrada — Domínio 1 (Coleta REP-P)
# ==========================================
class RegistroPontoRequest(BaseModel):
    colaborador_id: Optional[int] = None
    senha: str = Field(..., min_length=1, description="Senha do colaborador para confirmação de presença (não-repúdio)")
    tipo_coletor: str = "02"
    indicador_conexao: str = "0"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    precisao_gps: Optional[float] = 10.0
    foto_base64: Optional[str] = None
    data_hora_custom: Optional[str] = None
    data_hora_marcacao: Optional[str] = None
    marcador_monotonico: Optional[str] = None
    justificativa: Optional[str] = None
    idempotency_key: Optional[str] = None
    mock_location_detected: Optional[bool] = False
    device_id: Optional[str] = None


class EmitirCredencialOfflineRequest(BaseModel):
    senha: str = Field(..., min_length=1, description="Senha do colaborador para emissão de credencial")
    device_id: str = Field(..., min_length=4, max_length=128, description="Identificador persistente do dispositivo/navegador")


class BatidaOfflineRequest(BaseModel):
    colaborador_id: Optional[int] = None
    senha: Optional[str] = None  # Retrocompatibilidade com testes legados
    credencial_offline_id: Optional[str] = None
    assinatura_offline: Optional[str] = None
    tipo_coletor: str = "02"
    indicador_conexao: str = "1"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    precisao_gps: Optional[float] = 10.0
    foto_base64: Optional[str] = None
    data_hora_custom: Optional[str] = None
    data_hora_marcacao: Optional[str] = None
    marcador_monotonico: Optional[str] = None
    justificativa: Optional[str] = None
    idempotency_key: Optional[str] = None
    mock_location_detected: Optional[bool] = False
    device_id: Optional[str] = None


class SincronizarPontosRequest(BaseModel):
    batidas: List[Union[BatidaOfflineRequest, RegistroPontoRequest]]


class EvidenciaAutenticacao(BaseModel):
    """Evidência de autenticação construída exclusivamente no servidor pelos canais de coleta."""

    model_config = ConfigDict(frozen=True)

    score_facial: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    dispositivo_confiavel: bool = False


class ComandoRegistroMarcacao(BaseModel):
    """Comando interno agnóstico de canal para ingestão de Marcação no REP-P."""

    model_config = ConfigDict(frozen=True)

    tipo_coletor: str = "02"
    indicador_conexao: str = "0"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    precisao_gps: Optional[float] = 10.0
    foto_base64: Optional[str] = None
    data_hora_marcacao: Optional[str] = None
    marcador_monotonico: Optional[str] = None
    justificativa: Optional[str] = None
    idempotency_key: Optional[str] = None
    mock_location_detected: Optional[bool] = False
    device_id: Optional[str] = None
    alerta_extra: Optional[str] = None
    evidencia: EvidenciaAutenticacao = Field(default_factory=EvidenciaAutenticacao)


COLETOR_NOMES = {
    "01": "Aplicativo Mobile Tangerino (Android/iOS)",
    "02": "Navegador Web / Computador",
    "03": "Aplicativo Desktop",
    "04": "Relógio de Ponto Físico (REP)",
    "05": "Totem Compartilhado"
}


def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """Calcula a distância entre duas coordenadas geográficas em metros."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 1)


def _montar_comprovante(
    nsr: int,
    colaborador_nome: str,
    cpf: str,
    dt_marcacao: str,
    dt_gravacao: str,
    marcador_monotonico: Optional[str],
    tipo_coletor: str,
    indicador_conexao: str,
    latitude: Optional[float],
    longitude: Optional[float],
    distancia: Optional[float],
    dentro_da_cerca: bool,
    tem_foto: bool,
    hash_sha256: str,
    hash_anterior: str,
    score_facial: Optional[float] = None,
) -> dict:
    if score_facial is not None:
        reconhecimento_txt = f"Autenticado (Match {round(score_facial * 100, 1)}%)"
    elif tem_foto:
        reconhecimento_txt = "Foto de auditoria registrada (sem validação biométrica)"
    else:
        reconhecimento_txt = "Dispensado / Não utilizado"

    return {
        "nsr": nsr,
        "colaborador": colaborador_nome,
        "cpf_mascarado": SecurityEngine.mask_cpf(cpf),
        "data_hora_marcacao": dt_marcacao,
        "data_hora_gravacao": dt_gravacao,
        "marcador_monotonico": marcador_monotonico,
        "coletor": COLETOR_NOMES.get(tipo_coletor, "Outro"),
        "indicador_conexao": indicador_conexao,
        "modo": "Online (Servidor Autoritativo)" if indicador_conexao == "0" else "Offline (Sincronizado)",
        "geolocalizacao": {
            "latitude": latitude,
            "longitude": longitude,
            "distancia_sede_metros": distancia,
            "dentro_cerca": dentro_da_cerca
        },
        "reconhecimento_facial": reconhecimento_txt,
        "hash_sha256": hash_sha256,
        "hash_anterior": hash_anterior,
        "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
    }


def registrar_marcacao(
    repo: RepPRepositoryPort,
    colab: dict,
    empresa: dict,
    comando: ComandoRegistroMarcacao,
) -> dict:
    """Ponto de entrada público e agnóstico de canal para ingestão de Marcação (Portaria 671)."""
    indicador_conexao = comando.indicador_conexao or "0"

    # Cenário 1.3: Verificação de Idempotência via Porta de Repositório
    if comando.idempotency_key:
        existente = repo.buscar_marcacao_por_idempotency_key(colab["id"], comando.idempotency_key)
        if existente:
            alerta_exist = existente.get("alerta_auditoria") or ""
            score_exist = existente.get("reconhecimento_facial_score")
            return {
                "sucesso": True,
                "mensagem": "Ponto já registrado anteriormente (resposta idempotente).",
                "alerta_auditoria": existente.get("alerta_auditoria"),
                "reconhecimento_facial_score": score_exist,
                "comprovante": _montar_comprovante(
                    nsr=existente["nsr"],
                    colaborador_nome=existente["colaborador_nome"],
                    cpf=existente["colaborador_cpf"],
                    dt_marcacao=existente["data_hora_marcacao"],
                    dt_gravacao=existente["data_hora_gravacao"],
                    marcador_monotonico=existente.get("marcador_monotonico"),
                    tipo_coletor=existente["tipo_coletor"],
                    indicador_conexao=existente["indicador_conexao"],
                    latitude=existente.get("latitude"),
                    longitude=existente.get("longitude"),
                    distancia=existente.get("distancia_sede_metros"),
                    dentro_da_cerca=("FORA_GEOFENCE" not in alerta_exist),
                    tem_foto=bool(existente.get("foto_base64")),
                    hash_sha256=existente["hash_sha256"],
                    hash_anterior=existente["hash_anterior"],
                    score_facial=score_exist,
                )
            }

    # FR-023 / Cenário 6.3: Isenção de Controle de Jornada (Art. 62 CLT) -> minimização de dados LGPD
    isento_ponto = bool(colab.get("isento_ponto"))
    lat_efetiva = None if isento_ponto else comando.latitude
    lng_efetiva = None if isento_ponto else comando.longitude
    precisao_efetiva = None if isento_ponto else comando.precisao_gps

    distancia = None
    dentro_da_cerca = True
    alertas_lista = []
    if comando.alerta_extra:
        alertas_lista.append(comando.alerta_extra)

    if not isento_ponto and lat_efetiva and lng_efetiva and empresa.get("lat_sede") and empresa.get("lng_sede"):
        distancia = calcular_distancia_haversine(
            lat_efetiva, lng_efetiva, empresa["lat_sede"], empresa["lng_sede"]
        )
        if distancia > empresa.get("raio_tolerancia_metros", 150.0):
            dentro_da_cerca = False
            alertas_lista.append("FORA_GEOFENCE")

    # Cenário 6.1: Mock location detectado -> sinalizar sem jamais bloquear
    if comando.mock_location_detected:
        alertas_lista.append("LOCALIZACAO_SUSPEITA")

    # Cenário 6.2: Dispositivo novo não vinculado anteriormente ao colaborador -> sinalizar sem bloquear
    if comando.device_id and not comando.evidencia.dispositivo_confiavel:
        if not repo.verificar_dispositivo_conhecido(colab["id"], comando.device_id):
            alertas_lista.append("DISPOSITIVO_NOVO")

    fuso = "-03:00"
    now_servidor = datetime.now()
    dt_gravacao = now_servidor.strftime(f"%Y-%m-%dT%H:%M:%S{fuso}")

    if indicador_conexao == "0":
        dt_marcacao = dt_gravacao
    else:
        data_orig = comando.data_hora_marcacao
        if data_orig:
            dt_marcacao = data_orig
            try:
                dt_cliente = CalculationEngine.parse_iso_datetime(dt_marcacao)
                diff_min = abs((now_servidor - dt_cliente).total_seconds() / 60.0)
                if diff_min > 5.0:
                    alertas_lista.append(f"DESVIO_RELOGIO_DETECTADO ({round(diff_min)} min)")
                # Cenário 2.4: Aviso simples para batida offline sincronizada após 24h (1440 min)
                if (now_servidor - dt_cliente).total_seconds() / 3600.0 > 24.0:
                    alertas_lista.append("PENDENCIA_OFFLINE_24H")
            except Exception:
                dt_marcacao = dt_gravacao
        else:
            dt_marcacao = dt_gravacao

    # Cenário 1.4: Detecção de batidas sucessivas em curto intervalo (< 60s)
    ult_marcacao = repo.buscar_ultima_marcacao_colaborador(colab["id"])
    if ult_marcacao:
        try:
            if indicador_conexao == "1":
                dt_ult = CalculationEngine.parse_iso_datetime(ult_marcacao["data_hora_marcacao"])
                dt_atual = CalculationEngine.parse_iso_datetime(dt_marcacao)
            else:
                dt_ult = CalculationEngine.parse_iso_datetime(ult_marcacao["data_hora_gravacao"])
                dt_atual = CalculationEngine.parse_iso_datetime(dt_gravacao)
            if abs((dt_atual - dt_ult).total_seconds()) < 60:
                alertas_lista.append("POSSIVEL_DUPLICIDADE")
        except Exception:
            pass

    # Verificação passiva de desvio de tolerância CLT (> 5 min) — Portaria 671 / TASK-053
    # Conforme Art. 74 e 80, o REP-P registra a marcação livremente sem bloqueio (HTTP 200). Atrasos são registrados em auditoria.
    etapas_padrao = CalculationEngine.obter_etapas_padrao_colaborador(colab)
    data_marcacao_iso = dt_marcacao[:10]
    batidas_hoje = repo.listar_marcacoes_dia(colaborador_id=colab["id"], data_iso=data_marcacao_iso)
    qtd_hoje = len(batidas_hoje)
    if qtd_hoje < len(etapas_padrao):
        etapa_atual = etapas_padrao[qtd_hoje]
        horario_previsto = etapa_atual["campo_previsto"]
        hora_batida_str = dt_marcacao[11:16]
        try:
            h_b, m_b = map(int, hora_batida_str.split(":"))
            h_p, m_p = map(int, horario_previsto.split(":"))
            desvio_minutos = abs((h_b * 60 + m_b) - (h_p * 60 + m_p))
            if desvio_minutos > 5:
                alertas_lista.append(f"ATRASO_TOLERANCIA ({desvio_minutos} min)")
        except Exception:
            pass

    # Verificação passiva de batida em folga compensatória planejada — Portaria 671 / TASK-085
    try:
        if repo.verificar_folga_compensatoria(colab["id"], data_marcacao_iso):
            alertas_lista.append("BATIDA_EM_FOLGA_COMPENSATORIA")
    except Exception:
        pass

    alerta_auditoria = "; ".join(alertas_lista) if alertas_lista else None
    score_facial = comando.evidencia.score_facial

    # Gravação oficial prioritária sob trava NSR exclusiva na camada de banco (Portaria 671 / TASK-132)
    def _gravar_oficial(repo_tx: RepPRepositoryPort) -> dict:
        if comando.idempotency_key:
            existente_tx = repo_tx.buscar_marcacao_por_idempotency_key(colab["id"], comando.idempotency_key)
            if existente_tx:
                return {"idempotente": True, "existente": existente_tx}

        ultimo = repo_tx.obter_ultimo_registro_cadeia()
        if ultimo:
            novo_nsr_tx = (ultimo["nsr"] + 1) if (isinstance(ultimo, dict) and ultimo.get("nsr") is not None) else 1
            hash_ant_tx = (ultimo.get("hash_sha256") if isinstance(ultimo, dict) else None) or Portaria671AFD.GENESIS_HASH
        else:
            novo_nsr_tx = 1
            hash_ant_tx = Portaria671AFD.GENESIS_HASH

        hash_reg_tx = Portaria671AFD.calcular_hash_registro_tipo_7(
            nsr=novo_nsr_tx,
            data_hora_marcacao_iso=dt_marcacao,
            cpf=colab["cpf"],
            data_hora_gravacao_iso=dt_gravacao,
            tipo_coletor=comando.tipo_coletor,
            indicador_conexao=indicador_conexao,
            hash_anterior=hash_ant_tx
        )

        registro_tx = {
            "nsr": novo_nsr_tx,
            "colaborador_id": colab["id"],
            "cpf": colab["cpf"],
            "data_hora_marcacao": dt_marcacao,
            "data_hora_gravacao": dt_gravacao,
            "tipo_coletor": comando.tipo_coletor,
            "indicador_conexao": indicador_conexao,
            "latitude": lat_efetiva,
            "longitude": lng_efetiva,
            "precisao_gps": precisao_efetiva,
            "distancia_sede_metros": distancia,
            "foto_base64": comando.foto_base64,
            "reconhecimento_facial_score": score_facial,
            "hash_sha256": hash_reg_tx,
            "hash_anterior": hash_ant_tx,
            "idempotency_key": comando.idempotency_key,
            "alerta_auditoria": alerta_auditoria,
            "marcador_monotonico": comando.marcador_monotonico,
            "device_id": comando.device_id
        }
        event_id_tx = repo_tx.inserir_marcacao_oficial(
            registro=registro_tx,
            justificativa_voluntaria=comando.justificativa,
        )
        return {
            "idempotente": False,
            "registro": registro_tx,
            "event_id": event_id_tx,
        }

    try:
        resultado_oficial = repo.executar_com_trava_nsr(_gravar_oficial)
    except ErroGravacaoOficialPonto:
        raise
    except Exception as exc:
        codigo_erro = registrar_erro_ponto(
            erro=exc,
            colaborador_id=colab["id"],
            contexto={
                "cpf": colab.get("cpf"),
                "tipo_coletor": comando.tipo_coletor,
                "indicador_conexao": indicador_conexao,
                "idempotency_key": comando.idempotency_key,
                "device_id": comando.device_id,
                "foto_base64": comando.foto_base64,
            },
        )
        raise ErroGravacaoOficialPonto(codigo_erro=codigo_erro) from exc

    if resultado_oficial.get("idempotente"):
        existente = resultado_oficial["existente"]
        alerta_exist = existente.get("alerta_auditoria") or ""
        score_exist = existente.get("reconhecimento_facial_score")
        return {
            "sucesso": True,
            "idempotente": True,
            "mensagem": "Ponto já registrado anteriormente (resposta idempotente).",
            "alerta_auditoria": existente.get("alerta_auditoria"),
            "reconhecimento_facial_score": score_exist,
            "comprovante": _montar_comprovante(
                nsr=existente["nsr"],
                colaborador_nome=existente.get("colaborador_nome") or colab["nome"],
                cpf=existente.get("colaborador_cpf") or colab["cpf"],
                dt_marcacao=existente["data_hora_marcacao"],
                dt_gravacao=existente["data_hora_gravacao"],
                marcador_monotonico=existente.get("marcador_monotonico"),
                tipo_coletor=existente["tipo_coletor"],
                indicador_conexao=existente["indicador_conexao"],
                latitude=existente.get("latitude"),
                longitude=existente.get("longitude"),
                distancia=existente.get("distancia_sede_metros"),
                dentro_da_cerca=("FORA_GEOFENCE" not in alerta_exist),
                tem_foto=bool(existente.get("foto_base64")),
                hash_sha256=existente["hash_sha256"],
                hash_anterior=existente["hash_anterior"],
                score_facial=score_exist,
            ),
        }

    registro = resultado_oficial["registro"]
    novo_nsr = registro["nsr"]
    hash_registro = registro["hash_sha256"]
    hash_anterior = registro["hash_anterior"]

    # Atualização imediata e isolada das tabelas de consulta (nunca cancela o registro oficial)
    repo.projetar_marcacao_isolada(
        registro=registro,
        justificativa_voluntaria=comando.justificativa,
        event_id=resultado_oficial.get("event_id"),
    )

    # Se a marcação ocorreu em folga compensatória planejada, emite evento de invalidação na stream do colaborador (TASK-085)
    if "BATIDA_EM_FOLGA_COMPENSATORIA" in alertas_lista:
        try:
            repo.registrar_invalidacao_folga(colab["id"], data_marcacao_iso, novo_nsr)
        except Exception:
            pass

    comprovante = _montar_comprovante(
        nsr=novo_nsr,
        colaborador_nome=colab["nome"],
        cpf=colab["cpf"],
        dt_marcacao=dt_marcacao,
        dt_gravacao=dt_gravacao,
        marcador_monotonico=comando.marcador_monotonico,
        tipo_coletor=comando.tipo_coletor,
        indicador_conexao=indicador_conexao,
        latitude=lat_efetiva,
        longitude=lng_efetiva,
        distancia=distancia,
        dentro_da_cerca=dentro_da_cerca,
        tem_foto=bool(comando.foto_base64),
        hash_sha256=hash_registro,
        hash_anterior=hash_anterior,
        score_facial=score_facial,
    )

    return {
        "sucesso": True,
        "mensagem": "Ponto registrado com sucesso e assinado digitalmente!",
        "alerta_auditoria": alerta_auditoria,
        "reconhecimento_facial_score": score_facial,
        "comprovante": comprovante
    }


class RegistrarPontoUseCase:
    """Caso de Uso explícito para Registro de Ponto REP-P com Inversão de Dependência (DIP)."""

    def __init__(self, repo: RepPRepositoryPort):
        self.repo = repo

    def execute(self, req: RegistroPontoRequest, user: dict) -> dict:
        return registrar_ponto_online(req=req, user=user, repo=self.repo)


def registrar_ponto_online(
    req: RegistroPontoRequest,
    user: dict,
    repo: RepPRepositoryPort
) -> dict:
    if not user.get("colaborador_id"):
        raise BusinessRuleError(
            "Usuário sem perfil de colaborador ativo para registro de jornada."
        )

    if req.colaborador_id is not None and req.colaborador_id != user["colaborador_id"]:
        raise ForbiddenError(
            "Bloqueio de Acesso Cruzado: É terminantemente proibido registrar ponto por terceiros. O colaborador logado só pode registrar o próprio ponto."
        )

    colaborador_id = user["colaborador_id"]

    if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
        raise UnauthorizedError(
            "Senha incorreta. Confirme suas credenciais para registrar o ponto."
        )

    try:
        colab = repo.buscar_colaborador_por_id(colaborador_id)
        if not colab:
            raise ResourceNotFoundError("Colaborador não encontrado")

        empresa = repo.buscar_empresa_por_id(colab["empresa_id"])
        comando = ComandoRegistroMarcacao(
            tipo_coletor=req.tipo_coletor,
            indicador_conexao=req.indicador_conexao or "0",
            latitude=req.latitude,
            longitude=req.longitude,
            precisao_gps=req.precisao_gps,
            foto_base64=req.foto_base64,
            data_hora_marcacao=req.data_hora_marcacao or req.data_hora_custom,
            marcador_monotonico=req.marcador_monotonico,
            justificativa=req.justificativa,
            idempotency_key=req.idempotency_key,
            mock_location_detected=req.mock_location_detected,
            device_id=req.device_id,
            evidencia=EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=False),
        )
        return registrar_marcacao(repo, colab, empresa, comando)
    finally:
        repo.fechar()


def emitir_credencial_offline(
    req: EmitirCredencialOfflineRequest,
    user: dict,
    repo: RepPRepositoryPort
) -> dict:
    """
    Caso de Uso: Emissão de Credencial de Assinatura Offline (ADR-004 / TASK-044).
    Exige autenticação por senha do colaborador, registra a credencial com TTL
    e entrega o segredo determinístico derivado por HMAC da SECRET_KEY.
    """
    if not user.get("colaborador_id"):
        raise BusinessRuleError(
            "Usuário sem perfil de colaborador ativo para emissão de credencial offline."
        )

    colaborador_id = user["colaborador_id"]
    if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
        raise UnauthorizedError(
            "Senha incorreta. Não foi possível autenticar o dispositivo para operações offline."
        )

    # Revoga credenciais anteriores ativas do mesmo dispositivo
    repo.revogar_credenciais_offline(colaborador_id, req.device_id)

    credencial_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    expira_dt = now + timedelta(hours=SecurityEngine.OFFLINE_CREDENTIAL_TTL_HOURS)
    emitida_em = now.isoformat()
    expira_em = expira_dt.isoformat()

    credencial = {
        "id": credencial_id,
        "colaborador_id": colaborador_id,
        "device_id": req.device_id,
        "emitida_em": emitida_em,
        "expira_em": expira_em,
        "revogada": 0
    }
    repo.inserir_credencial_offline(credencial)

    segredo_bytes = SecurityEngine.derive_offline_secret(credencial_id, colaborador_id, req.device_id)
    segredo_b64 = base64.b64encode(segredo_bytes).decode("ascii")

    return {
        "sucesso": True,
        "credencial_id": credencial_id,
        "colaborador_id": colaborador_id,
        "device_id": req.device_id,
        "segredo": segredo_b64,
        "emitida_em": emitida_em,
        "expira_em": expira_em,
        "ttl_horas": SecurityEngine.OFFLINE_CREDENTIAL_TTL_HOURS
    }


def sincronizar_pontos_offline(
    payload: Union[SincronizarPontosRequest, List[Union[BatidaOfflineRequest, RegistroPontoRequest]]],
    user: dict,
    repo: RepPRepositoryPort
) -> dict:
    if not user.get("colaborador_id"):
        raise BusinessRuleError(
            "Usuário sem perfil de colaborador ativo para sincronização de jornada."
        )

    colaborador_id = user["colaborador_id"]
    lista_batidas = payload.batidas if isinstance(payload, SincronizarPontosRequest) else payload

    if not lista_batidas:
        return {"sucesso": True, "total_sincronizado": 0, "comprovantes": []}

    def sort_key(b):
        marcador = getattr(b, "marcador_monotonico", None)
        if marcador is not None:
            try:
                return (0, float(marcador))
            except ValueError:
                return (1, str(marcador))
        dt = getattr(b, "data_hora_marcacao", None) or getattr(b, "data_hora_custom", None)
        if dt:
            return (2, dt)
        return (3, 0)

    batidas_ordenadas = sorted(lista_batidas, key=sort_key)

    try:
        colab = repo.buscar_colaborador_por_id(colaborador_id)
        if not colab:
            raise ResourceNotFoundError("Colaborador não encontrado")

        empresa = repo.buscar_empresa_por_id(colab["empresa_id"])

        resultados = []
        for batida in batidas_ordenadas:
            b_colab_id = getattr(batida, "colaborador_id", None)
            if b_colab_id is not None and b_colab_id != colaborador_id:
                raise ForbiddenError(
                    "Bloqueio de Acesso Cruzado: É terminantemente proibido sincronizar ponto por terceiros."
                )

            # Prova de presença: Assinatura Criptográfica Offline ou Senha Legada
            cred_id = getattr(batida, "credencial_offline_id", None)
            assinatura = getattr(batida, "assinatura_offline", None)
            senha = getattr(batida, "senha", None)

            if cred_id and assinatura:
                cred = repo.buscar_credencial_offline(cred_id)
                if not cred:
                    raise UnauthorizedError("Credencial offline não encontrada ou inexistente.")
                if cred["colaborador_id"] != colaborador_id:
                    raise ForbiddenError("Credencial offline pertence a outro colaborador.")
                if cred.get("revogada", 0) == 1:
                    raise UnauthorizedError("Credencial offline revogada.")

                try:
                    expira_dt = datetime.fromisoformat(cred["expira_em"].replace("Z", "+00:00"))
                    now_utc = datetime.now(timezone.utc)
                    if now_utc > expira_dt:
                        raise UnauthorizedError("Credencial offline expirada. Conecte-se para renovar.")
                except Exception as e:
                    if isinstance(e, UnauthorizedError):
                        raise

                b_device = getattr(batida, "device_id", None)
                if b_device and b_device != cred["device_id"]:
                    raise UnauthorizedError("Dispositivo divergente da credencial offline emitida.")

                secret = SecurityEngine.derive_offline_secret(cred["id"], colaborador_id, cred["device_id"])
                canonical_msg = SecurityEngine.canonical_offline_message(cred["id"], batida)
                if not SecurityEngine.verify_offline_signature(secret, canonical_msg, assinatura):
                    raise UnauthorizedError("Assinatura offline inválida ou marcação adulterada.")

            elif senha:
                if not SecurityEngine.verify_password(senha, user.get("senha_hash", "")):
                    raise UnauthorizedError(
                        "Senha incorreta para a confirmação de presença da marcação offline."
                    )
            else:
                raise UnauthorizedError(
                    "Marcação offline sem prova de presença (senha ou assinatura offline requerida)."
                )

            comando = ComandoRegistroMarcacao(
                tipo_coletor=getattr(batida, "tipo_coletor", "02"),
                indicador_conexao="1",
                latitude=getattr(batida, "latitude", None),
                longitude=getattr(batida, "longitude", None),
                precisao_gps=getattr(batida, "precisao_gps", 10.0),
                foto_base64=getattr(batida, "foto_base64", None),
                data_hora_marcacao=getattr(batida, "data_hora_marcacao", None) or getattr(batida, "data_hora_custom", None),
                marcador_monotonico=getattr(batida, "marcador_monotonico", None),
                justificativa=getattr(batida, "justificativa", None),
                idempotency_key=getattr(batida, "idempotency_key", None),
                mock_location_detected=getattr(batida, "mock_location_detected", False),
                device_id=getattr(batida, "device_id", None),
                evidencia=EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=False),
            )
            res = registrar_marcacao(repo, colab, empresa, comando)
            resultados.append(res)
    finally:
        repo.fechar()

    comprovantes = [r["comprovante"] for r in resultados]
    return {
        "sucesso": True,
        "mensagem": f"{len(comprovantes)} batida(s) sincronizada(s) com sucesso.",
        "total_sincronizado": len(comprovantes),
        "resultados": resultados,
        "comprovantes": comprovantes
    }


def listar_marcacoes_dominio(
    colaborador_id: Optional[int],
    limite: int,
    user: dict,
    repo: RepPRepositoryPort
) -> List[dict]:
    if user["role"] == "colaborador":
        colaborador_id = user["colaborador_id"]

    registros = repo.listar_marcacoes(colaborador_id=colaborador_id, limite=limite)
    rows = []
    for r in registros:
        d = dict(r)
        d["cpf_mascarado"] = SecurityEngine.mask_cpf(d["cpf"])
        del d["cpf"]
        rows.append(d)
    return rows


def obter_comprovante_visual_dominio(
    marcacao_id: int,
    user: dict,
    repo: RepPRepositoryPort
) -> dict:
    marcacao = repo.buscar_marcacao_por_id(marcacao_id)
    if not marcacao:
        raise ResourceNotFoundError(f"Marcação #{marcacao_id} não encontrada.")

    # Regra LGPD de Minimização e Confidencialidade
    if user.get("role") == "colaborador" and user.get("colaborador_id") != marcacao["colaborador_id"]:
        raise ForbiddenError("Acesso restrito: você só tem permissão para visualizar suas próprias fotos de marcação.")

    colab = repo.buscar_colaborador_por_id(marcacao["colaborador_id"])
    colab_nome = (colab.get("nome") if colab else None) or marcacao.get("colaborador_nome") or "Colaborador"
    cpf_colab = (colab.get("cpf") if colab else None) or marcacao.get("cpf") or marcacao.get("colaborador_cpf") or ""

    return {
        "id": marcacao["id"],
        "nsr": marcacao["nsr"],
        "colaborador_id": marcacao["colaborador_id"],
        "colaborador_nome": colab_nome,
        "cpf_mascarado": SecurityEngine.mask_cpf(cpf_colab),
        "data_hora_marcacao": marcacao["data_hora_marcacao"],
        "data_hora_gravacao": marcacao["data_hora_gravacao"],
        "tipo_coletor": marcacao["tipo_coletor"],
        "coletor_nome": COLETOR_NOMES.get(marcacao["tipo_coletor"], "Outro"),
        "indicador_conexao": marcacao["indicador_conexao"],
        "modo": "Online (Servidor Autoritativo)" if marcacao["indicador_conexao"] == "0" else "Offline (Sincronizado)",
        "reconhecimento_facial_score": marcacao.get("reconhecimento_facial_score"),
        "alerta_auditoria": marcacao.get("alerta_auditoria"),
        "foto_base64": marcacao.get("foto_base64"),
        "hash_sha256": marcacao["hash_sha256"],
        "hash_anterior": marcacao.get("hash_anterior"),
        "latitude": marcacao.get("latitude"),
        "longitude": marcacao.get("longitude"),
        "distancia_sede_metros": marcacao.get("distancia_sede_metros"),
        "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
    }


def obter_status_dia_dominio(
    colaborador_id: int,
    user: dict,
    repo: RepPRepositoryPort
) -> dict:
    """
    Retorna o status informativo em tempo real da jornada diária do colaborador.
    Conforme Portaria 671/2021 (Premissas da Spec): o REP-P jamais restringe horário
    ou quantidade de batidas e não exige justificativa obrigatória para registrar ponto.
    """
    if user["role"] == "colaborador" and user["colaborador_id"] != colaborador_id:
        raise ForbiddenError("Acesso negado: Visualização restrita aos seus próprios registros.")

    colab = repo.buscar_colaborador_por_id(colaborador_id)
    if not colab:
        raise ResourceNotFoundError("Colaborador não encontrado")

    hoje_str = date.today().strftime("%Y-%m-%d")
    batidas_hoje = repo.listar_marcacoes_dia(colaborador_id=colaborador_id, data_iso=hoje_str)

    qtd = len(batidas_hoje)
    etapas_padrao = CalculationEngine.obter_etapas_padrao_colaborador(colab)

    etapas_detalhe = []
    for idx, et in enumerate(etapas_padrao):
        realizada = idx < qtd
        hora_real = batidas_hoje[idx]["data_hora_marcacao"][11:16] if realizada else None
        nsr_real = batidas_hoje[idx]["nsr"] if realizada else None
        etapas_detalhe.append({
            "indice": et["indice"],
            "ordem": et["indice"],
            "nome": et["nome"],
            "horario_previsto": et["campo_previsto"],
            "realizada": realizada,
            "horario_registrado": hora_real,
            "hora": hora_real,
            "nsr": nsr_real
        })

    agora = datetime.now()
    hora_atual_str = agora.strftime("%H:%M")

    if qtd < len(etapas_padrao):
        proxima = etapas_padrao[qtd]
        h_prev, m_prev = map(int, proxima["campo_previsto"].split(":"))
        dt_previsto = agora.replace(hour=h_prev, minute=m_prev, second=0, microsecond=0)
        desvio_minutos = int(abs((agora - dt_previsto).total_seconds()) // 60)
        em_atraso = desvio_minutos > 5
        msg_aviso = "marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior" if em_atraso else None
        proxima_info = {
            "indice": proxima["indice"],
            "ordem": proxima["indice"],
            "nome": proxima["nome"],
            "horario_previsto": proxima["campo_previsto"],
            "horario_atual": hora_atual_str,
            "desvio_minutos": desvio_minutos,
            "aviso_atraso": msg_aviso
        }
    else:
        proxima_info = {
            "indice": qtd + 1,
            "ordem": qtd + 1,
            "nome": f"Marcação Extra #{qtd + 1}",
            "horario_previsto": None,
            "horario_atual": hora_atual_str,
            "desvio_minutos": 0,
            "aviso_atraso": None
        }

    historico = [
        {"hora": m["data_hora_marcacao"][11:16], "nsr": m["nsr"]}
        for m in batidas_hoje
    ]

    return {
        "colaborador_id": colaborador_id,
        "colaborador_nome": colab["nome"],
        "escala_tipo": colab.get("escala_tipo", "5x2"),
        "data": hoje_str,
        "batidas_realizadas": qtd,
        "etapas": etapas_detalhe,
        "proxima_etapa": proxima_info,
        "historico": historico
    }
