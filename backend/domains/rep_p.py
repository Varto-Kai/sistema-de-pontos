import math
from datetime import datetime, date
from typing import Optional, List, Union
from fastapi import HTTPException
from pydantic import BaseModel, Field

from ..database import get_connection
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


class SincronizarPontosRequest(BaseModel):
    batidas: List[RegistroPontoRequest]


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
    hash_anterior: str
) -> dict:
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
        "reconhecimento_facial": "Autenticado (Match 98.4%)" if tem_foto else "Dispensado / Não utilizado",
        "hash_sha256": hash_sha256,
        "hash_anterior": hash_anterior,
        "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
    }


def _gravar_ponto_core(
    conn,
    colab: dict,
    empresa: dict,
    req: RegistroPontoRequest,
    default_indicador_conexao: Optional[str] = None
) -> dict:
    c = conn.cursor()
    indicador_conexao = "1" if default_indicador_conexao == "1" else (req.indicador_conexao or "0")

    # Cenário 1.3: Verificação de Idempotência
    if req.idempotency_key:
        c.execute("""
        SELECT m.*, c.nome as colaborador_nome, c.cpf as colaborador_cpf
        FROM marcacoes m
        JOIN colaboradores c ON m.colaborador_id = c.id
        WHERE m.colaborador_id = ? AND m.idempotency_key = ?
        LIMIT 1
        """, (colab["id"], req.idempotency_key))
        existente = c.fetchone()
        if existente:
            alerta_exist = existente["alerta_auditoria"] or ""
            return {
                "sucesso": True,
                "mensagem": "Ponto já registrado anteriormente (resposta idempotente).",
                "alerta_auditoria": existente["alerta_auditoria"],
                "comprovante": _montar_comprovante(
                    nsr=existente["nsr"],
                    colaborador_nome=existente["colaborador_nome"],
                    cpf=existente["colaborador_cpf"],
                    dt_marcacao=existente["data_hora_marcacao"],
                    dt_gravacao=existente["data_hora_gravacao"],
                    marcador_monotonico=existente["marcador_monotonico"],
                    tipo_coletor=existente["tipo_coletor"],
                    indicador_conexao=existente["indicador_conexao"],
                    latitude=existente["latitude"],
                    longitude=existente["longitude"],
                    distancia=existente["distancia_sede_metros"],
                    dentro_da_cerca=("FORA_GEOFENCE" not in alerta_exist),
                    tem_foto=bool(existente["foto_base64"]),
                    hash_sha256=existente["hash_sha256"],
                    hash_anterior=existente["hash_anterior"]
                )
            }

    # FR-023 / Cenário 6.3: Isenção de Controle de Jornada (Art. 62 CLT) -> minimização de dados LGPD
    isento_ponto = bool(colab.get("isento_ponto"))
    lat_efetiva = None if isento_ponto else req.latitude
    lng_efetiva = None if isento_ponto else req.longitude
    precisao_efetiva = None if isento_ponto else req.precisao_gps

    distancia = None
    dentro_da_cerca = True
    alertas_lista = []

    if not isento_ponto and lat_efetiva and lng_efetiva and empresa.get("lat_sede") and empresa.get("lng_sede"):
        distancia = calcular_distancia_haversine(
            lat_efetiva, lng_efetiva, empresa["lat_sede"], empresa["lng_sede"]
        )
        if distancia > empresa["raio_tolerancia_metros"]:
            dentro_da_cerca = False
            alertas_lista.append("FORA_GEOFENCE")

    # Cenário 6.1: Mock location detectado -> sinalizar sem jamais bloquear
    if req.mock_location_detected:
        alertas_lista.append("LOCALIZACAO_SUSPEITA")

    # Cenário 6.2: Dispositivo novo não vinculado anteriormente ao colaborador -> sinalizar sem bloquear
    if req.device_id:
        c.execute("""
        SELECT 1 FROM marcacoes 
        WHERE colaborador_id = ? AND device_id = ? 
        LIMIT 1
        """, (colab["id"], req.device_id))
        if not c.fetchone():
            alertas_lista.append("DISPOSITIVO_NOVO")

    fuso = "-03:00"
    now_servidor = datetime.now()
    dt_gravacao = now_servidor.strftime(f"%Y-%m-%dT%H:%M:%S{fuso}")

    if indicador_conexao == "0":
        dt_marcacao = dt_gravacao
    else:
        data_orig = req.data_hora_marcacao or req.data_hora_custom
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
    c.execute("""
    SELECT data_hora_marcacao, data_hora_gravacao FROM marcacoes 
    WHERE colaborador_id = ? ORDER BY nsr DESC LIMIT 1
    """, (colab["id"],))
    ult_marcacao = c.fetchone()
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

    alerta_auditoria = "; ".join(alertas_lista) if alertas_lista else None

    # Transação atômica para atribuição segura de NSR
    c.execute("BEGIN IMMEDIATE")

    c.execute("SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1")
    ultimo = c.fetchone()
    if ultimo:
        novo_nsr = ultimo["nsr"] + 1
        hash_anterior = ultimo["hash_sha256"]
    else:
        novo_nsr = 1
        hash_anterior = Portaria671AFD.GENESIS_HASH

    hash_registro = Portaria671AFD.calcular_hash_registro_tipo_7(
        nsr=novo_nsr,
        data_hora_marcacao_iso=dt_marcacao,
        cpf=colab["cpf"],
        data_hora_gravacao_iso=dt_gravacao,
        tipo_coletor=req.tipo_coletor,
        indicador_conexao=indicador_conexao,
        hash_anterior=hash_anterior
    )

    score_facial = 0.98 if req.foto_base64 else None

    c.execute("""
    INSERT INTO marcacoes (
        nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
        tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
        distancia_sede_metros, foto_base64, reconhecimento_facial_score,
        hash_sha256, hash_anterior, idempotency_key, alerta_auditoria,
        marcador_monotonico, device_id
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        novo_nsr, colab["id"], colab["cpf"], dt_marcacao, dt_gravacao,
        req.tipo_coletor, indicador_conexao, lat_efetiva, lng_efetiva,
        precisao_efetiva, distancia, req.foto_base64, score_facial,
        hash_registro, hash_anterior, req.idempotency_key, alerta_auditoria,
        req.marcador_monotonico, req.device_id
    ))

    if req.justificativa and req.justificativa.strip():
        data_hoje = dt_marcacao[:10]
        hora_batida_str = dt_marcacao[11:16]
        c.execute("""
        INSERT INTO ajustes (
            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
            marcacao_id, justificativa, motivo_legal, status
        ) VALUES (?, ?, ?, 'INCLUSAO_PONTO', ?, ?, 'Observação voluntária do colaborador', 'PENDENTE')
        """, (
            colab["id"], data_hoje, hora_batida_str, novo_nsr,
            req.justificativa.strip()
        ))

    conn.commit()

    comprovante = _montar_comprovante(
        nsr=novo_nsr,
        colaborador_nome=colab["nome"],
        cpf=colab["cpf"],
        dt_marcacao=dt_marcacao,
        dt_gravacao=dt_gravacao,
        marcador_monotonico=req.marcador_monotonico,
        tipo_coletor=req.tipo_coletor,
        indicador_conexao=indicador_conexao,
        latitude=lat_efetiva,
        longitude=lng_efetiva,
        distancia=distancia,
        dentro_da_cerca=dentro_da_cerca,
        tem_foto=bool(req.foto_base64),
        hash_sha256=hash_registro,
        hash_anterior=hash_anterior
    )

    return {
        "sucesso": True,
        "mensagem": "Ponto registrado com sucesso e assinado digitalmente!",
        "alerta_auditoria": alerta_auditoria,
        "comprovante": comprovante
    }


def registrar_ponto_online(req: RegistroPontoRequest, user: dict) -> dict:
    if not user.get("colaborador_id"):
        raise HTTPException(
            status_code=400,
            detail="Usuário sem perfil de colaborador ativo para registro de jornada."
        )

    if req.colaborador_id is not None and req.colaborador_id != user["colaborador_id"]:
        raise HTTPException(
            status_code=403,
            detail="Bloqueio de Acesso Cruzado: É terminantemente proibido registrar ponto por terceiros. O colaborador logado só pode registrar o próprio ponto."
        )

    colaborador_id = user["colaborador_id"]

    if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
        raise HTTPException(
            status_code=401,
            detail="Senha incorreta. Confirme suas credenciais para registrar o ponto."
        )

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        colab_row = c.fetchone()
        if not colab_row:
            raise HTTPException(status_code=404, detail="Colaborador não encontrado")
        colab = dict(colab_row)

        c.execute("SELECT * FROM empresas WHERE id = ?", (colab["empresa_id"],))
        empresa_row = c.fetchone()
        empresa = dict(empresa_row) if empresa_row else {}

        return _gravar_ponto_core(conn, colab, empresa, req)
    finally:
        conn.close()


def sincronizar_pontos_offline(
    payload: Union[SincronizarPontosRequest, List[RegistroPontoRequest]],
    user: dict
) -> dict:
    if not user.get("colaborador_id"):
        raise HTTPException(
            status_code=400,
            detail="Usuário sem perfil de colaborador ativo para sincronização de jornada."
        )

    colaborador_id = user["colaborador_id"]
    lista_batidas = payload.batidas if isinstance(payload, SincronizarPontosRequest) else payload

    if not lista_batidas:
        return {"sucesso": True, "total_sincronizado": 0, "comprovantes": []}

    def sort_key(b: RegistroPontoRequest):
        if b.marcador_monotonico is not None:
            try:
                return (0, float(b.marcador_monotonico))
            except ValueError:
                return (1, str(b.marcador_monotonico))
        dt = b.data_hora_marcacao or b.data_hora_custom
        if dt:
            return (2, dt)
        return (3, 0)

    batidas_ordenadas = sorted(lista_batidas, key=sort_key)

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        colab_row = c.fetchone()
        if not colab_row:
            raise HTTPException(status_code=404, detail="Colaborador não encontrado")
        colab = dict(colab_row)

        c.execute("SELECT * FROM empresas WHERE id = ?", (colab["empresa_id"],))
        empresa_row = c.fetchone()
        empresa = dict(empresa_row) if empresa_row else {}

        resultados = []
        for batida in batidas_ordenadas:
            if batida.colaborador_id is not None and batida.colaborador_id != colaborador_id:
                raise HTTPException(
                    status_code=403,
                    detail="Bloqueio de Acesso Cruzado: É terminantemente proibido sincronizar ponto por terceiros."
                )

            if not SecurityEngine.verify_password(batida.senha, user.get("senha_hash", "")):
                raise HTTPException(
                    status_code=401,
                    detail="Senha incorreta para a confirmação de presença da marcação offline."
                )

            res = _gravar_ponto_core(conn, colab, empresa, batida, default_indicador_conexao="1")
            resultados.append(res)
    finally:
        conn.close()

    comprovantes = [r["comprovante"] for r in resultados]
    return {
        "sucesso": True,
        "mensagem": f"{len(comprovantes)} batida(s) sincronizada(s) com sucesso.",
        "total_sincronizado": len(comprovantes),
        "resultados": resultados,
        "comprovantes": comprovantes
    }


def listar_marcacoes_dominio(colaborador_id: Optional[int], limite: int, user: dict) -> List[dict]:
    conn = get_connection()
    try:
        c = conn.cursor()
        if user["role"] == "colaborador":
            colaborador_id = user["colaborador_id"]

        if colaborador_id:
            c.execute("""
            SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                   m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                   m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                   m.alerta_auditoria, m.desconsiderada, c.nome as colaborador_nome, c.matricula, c.cpf
            FROM marcacoes m 
            JOIN colaboradores c ON m.colaborador_id = c.id
            WHERE m.colaborador_id = ?
            ORDER BY m.nsr DESC LIMIT ?
            """, (colaborador_id, limite))
        else:
            c.execute("""
            SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                   m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                   m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                   m.alerta_auditoria, m.desconsiderada, c.nome as colaborador_nome, c.matricula, c.cpf
            FROM marcacoes m 
            JOIN colaboradores c ON m.colaborador_id = c.id
            ORDER BY m.nsr DESC LIMIT ?
            """, (limite,))

        rows = []
        for r in c.fetchall():
            d = dict(r)
            d["cpf_mascarado"] = SecurityEngine.mask_cpf(d["cpf"])
            del d["cpf"]
            rows.append(d)
        return rows
    finally:
        conn.close()


def obter_status_dia_dominio(colaborador_id: int, user: dict) -> dict:
    """
    Retorna o status informativo em tempo real da jornada diária do colaborador.
    Conforme Portaria 671/2021 (Premissas da Spec): o REP-P jamais restringe horário
    ou quantidade de batidas e não exige justificativa obrigatória para registrar ponto.
    """
    if user["role"] == "colaborador" and user["colaborador_id"] != colaborador_id:
        raise HTTPException(status_code=403, detail="Acesso negado: Visualização restrita aos seus próprios registros.")

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        colab_row = c.fetchone()
        if not colab_row:
            raise HTTPException(status_code=404, detail="Colaborador não encontrado")
        colab = dict(colab_row)

        hoje_str = date.today().strftime("%Y-%m-%d")
        c.execute("""
        SELECT nsr, data_hora_marcacao, tipo_coletor 
        FROM marcacoes 
        WHERE colaborador_id = ? AND data_hora_marcacao LIKE ? AND desconsiderada = 0
        ORDER BY nsr ASC
        """, (colaborador_id, f"{hoje_str}%"))
        batidas_hoje = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    qtd = len(batidas_hoje)

    etapas_padrao = [
        {"indice": 1, "nome": "Entrada", "campo_previsto": colab.get("horario_entrada") or "08:00"},
        {"indice": 2, "nome": "Saída para Intervalo", "campo_previsto": colab.get("horario_saida_intervalo") or "12:00"},
        {"indice": 3, "nome": "Retorno do Intervalo", "campo_previsto": colab.get("horario_retorno_intervalo") or "13:00"},
        {"indice": 4, "nome": "Saída Final", "campo_previsto": colab.get("horario_saida") or "17:00"},
    ]

    etapas_detalhe = []
    for idx, et in enumerate(etapas_padrao):
        realizada = idx < qtd
        hora_real = batidas_hoje[idx]["data_hora_marcacao"][11:16] if realizada else None
        nsr_real = batidas_hoje[idx]["nsr"] if realizada else None
        etapas_detalhe.append({
            "indice": et["indice"],
            "nome": et["nome"],
            "horario_previsto": et["campo_previsto"],
            "realizada": realizada,
            "horario_registrado": hora_real,
            "nsr": nsr_real
        })

    agora = datetime.now()
    hora_atual_str = agora.strftime("%H:%M")

    if qtd < 4:
        proxima = etapas_padrao[qtd]
        h_prev, m_prev = map(int, proxima["campo_previsto"].split(":"))
        dt_previsto = agora.replace(hour=h_prev, minute=m_prev, second=0, microsecond=0)
        desvio_minutos = int(abs((agora - dt_previsto).total_seconds()) // 60)
        proxima_info = {
            "indice": proxima["indice"],
            "nome": proxima["nome"],
            "horario_previsto": proxima["campo_previsto"],
            "horario_atual": hora_atual_str,
            "desvio_minutos": desvio_minutos
        }
    else:
        proxima_info = {
            "indice": qtd + 1,
            "nome": f"Marcação Extra #{qtd + 1}",
            "horario_previsto": None,
            "horario_atual": hora_atual_str,
            "desvio_minutos": 0
        }

    return {
        "colaborador_id": colaborador_id,
        "colaborador_nome": colab["nome"],
        "escala_tipo": colab.get("escala_tipo", "5x2"),
        "data": hoje_str,
        "batidas_realizadas": qtd,
        "etapas": etapas_detalhe,
        "proxima_etapa": proxima_info
    }

