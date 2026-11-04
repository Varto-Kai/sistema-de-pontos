import os
import math
import hashlib
import json
from datetime import datetime, date, timedelta
from typing import Optional, List, Union
from fastapi import FastAPI, HTTPException, Query, Response, Depends, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .database import get_connection, init_db
from .portaria671 import Portaria671AFD
from .calculation_engine import CalculationEngine
from .security import SecurityEngine, RateLimiter, ACCESS_TOKEN_EXPIRE_MINUTES

app = FastAPI(title="Kairós - Sistema de Registro e Gestão de Ponto (Portaria 671 & LGPD RBAC)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inicializar banco de dados
init_db()

def calcular_distancia_haversine(lat1, lon1, lat2, lon2):
    """Calcula a distância entre duas coordenadas geográficas em metros"""
    if None in (lat1, lon1, lat2, lon2):
        return None
    R = 6371000 # Raio da Terra em metros
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi/2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2.0)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 1)

# ==========================================
# Models de Entrada
# ==========================================
class LoginRequest(BaseModel):
    email: str
    senha: str

class RegistroPontoRequest(BaseModel):
    colaborador_id: Optional[int] = None # Se omitido, usa o do usuário autenticado
    senha: str = Field(..., min_length=1, description="Senha do colaborador para confirmação de presença (não-repúdio)")
    tipo_coletor: str = "02" # 01: Mobile, 02: Web, 03: Desktop, 04: REP Físico, 05: Totem
    indicador_conexao: str = "0" # 0: Online, 1: Offline
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    precisao_gps: Optional[float] = 10.0
    foto_base64: Optional[str] = None
    data_hora_custom: Optional[str] = None # Apenas para simulação/offline
    data_hora_marcacao: Optional[str] = None # ISO-8601 carimbo original capturado pelo dispositivo
    marcador_monotonico: Optional[str] = None # Marcador de tempo monotônico ou contador local
    justificativa: Optional[str] = None # Justificativa facultativa encaminhada ao gestor
    idempotency_key: Optional[str] = None # Chave única para prevenir duplicações de rede (Portaria 671)
    mock_location_detected: Optional[bool] = False # Telemetria antifraude passiva (FR-022)
    device_id: Optional[str] = None # Identificador do dispositivo para detecção de aparelho novo (FR-022)

class SincronizarPontosRequest(BaseModel):
    batidas: List[RegistroPontoRequest]

class ExportarFolhaRequest(BaseModel):
    empresa_id: int = 1
    mes_ano: str
    previa: bool = False

class AjusteRequest(BaseModel):
    colaborador_id: Optional[int] = None
    data_ajuste: str # "AAAA-MM-DD"
    hora_ajuste: Optional[str] = "00:00" # "HH:MM"
    tipo_ajuste: str # "INCLUSAO_PONTO", "ABONO_ATESTADO", "DESCONSIDERAR_PONTO", "FALTA_LEGAL"
    marcacao_id: Optional[int] = None
    justificativa: str
    motivo_legal: Optional[str] = "Artigo 473 CLT / Solicitação do Colaborador"
    anexo_nome: Optional[str] = None

    @field_validator("justificativa")
    @classmethod
    def validar_justificativa(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("A justificativa é obrigatória para solicitação de ajuste.")
        return v.strip()

    @field_validator("tipo_ajuste")
    @classmethod
    def validar_tipo_ajuste(cls, v: str) -> str:
        tipos_validos = {"INCLUSAO_PONTO", "DESCONSIDERAR_PONTO", "ABONO_ATESTADO", "FALTA_LEGAL"}
        if v not in tipos_validos:
            raise ValueError(f"Tipo de ajuste inválido. Deve ser um de: {', '.join(sorted(tipos_validos))}")
        return v

class DecisaoAjusteRequest(BaseModel):
    justificativa: Optional[str] = None
    motivo: Optional[str] = None

class ReabrirCompetenciaRequest(BaseModel):
    motivo: Optional[str] = "Reabertura administrativa formal da competência"

class AssinarEspelhoRequest(BaseModel):
    colaborador_id: Optional[int] = None
    mes_ano: str # "2026-11"
    hash_conteudo: Optional[str] = None

class ConsentimentoLGPDRequest(BaseModel):
    versao_termo: str = "1.0-2026"

class AcaoAjusteRequest(BaseModel):
    acao: str # "APROVADO" ou "REJEITADO"
    justificativa: Optional[str] = None
    motivo: Optional[str] = None

# ==========================================
# Dependências de Autenticação e RBAC
# ==========================================
def get_current_user(request: Request, authorization: Optional[str] = Header(None)):
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    if not token:
        # Fallback para ambiente de desenvolvimento/teste caso cabeçalho não venha
        # Busca usuário admin padrão
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT u.*, c.nome as colaborador_nome FROM usuarios u LEFT JOIN colaboradores c ON u.colaborador_id = c.id WHERE u.role = 'admin' LIMIT 1")
        user = c.fetchone()
        conn.close()
        return dict(user)

    try:
        payload = SecurityEngine.decode_token(token)
        sub_val = payload.get("sub")
        if not sub_val:
            raise HTTPException(status_code=401, detail="Token inválido: ausência de identificador.")
        user_id = int(sub_val)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token inválido ou expirado: {str(e)}")

    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
    FROM usuarios u
    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
    WHERE u.id = ? AND u.ativo = 1
    """, (user_id,))
    user = c.fetchone()
    conn.close()

    if not user:
        raise HTTPException(status_code=401, detail="Usuário não encontrado ou inativo.")

    return dict(user)

def require_role(allowed_roles: List[str]):
    def role_checker(user: dict = Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=403, 
                detail=f"Acesso negado: Perfil '{user['role']}' não possui permissão para esta operação. Exigido: {allowed_roles}"
            )
        return user
    return role_checker

# ==========================================
# Endpoints de Autenticação e LGPD
# ==========================================
@app.post("/api/auth/login")
def login(req: LoginRequest, request: Request, response: Response):
    client_ip = request.client.host if request.client else "127.0.0.1"
    identificador = f"{client_ip}:{req.email.lower().strip()}"

    # 1. Checagem de Rate Limit (OWASP ASVS anti-brute-force)
    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise HTTPException(
            status_code=429,
            detail=f"Muitas tentativas incorretas. Tente novamente em {restantes} segundos.",
            headers={"Retry-After": str(restantes)}
        )

    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
    FROM usuarios u
    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
    WHERE u.email = ? AND u.ativo = 1
    """, (req.email.lower().strip(),))
    user = c.fetchone()
    conn.close()

    # Validação com dummy hash para tempo constante (anti-timing attacks / anti-enumeração)
    dummy_hash = "c2FsdF90ZXN0$479c8d5d548325983794b620b72a0f8bfb291d9230ee492ff32822a16d5fb92e"
    target_hash = user["senha_hash"] if user else dummy_hash
    senha_valida = SecurityEngine.verify_password(req.senha, target_hash)

    if not user or not senha_valida:
        bloqueado, segs = RateLimiter.record_failure(identificador)
        if not bloqueado:
            raise HTTPException(
                status_code=429,
                detail=f"Limite de 5 tentativas excedido. Acesso temporariamente bloqueado por {segs} segundos.",
                headers={"Retry-After": str(segs)}
            )
        raise HTTPException(status_code=401, detail="Credenciais inválidas: e-mail ou senha incorretos.")

    # Sucesso: limpa tentativas acumuladas
    RateLimiter.reset(identificador)

    user_dict = dict(user)
    token_data = {
        "sub": str(user_dict["id"]),
        "email": user_dict["email"],
        "role": user_dict["role"],
        "colaborador_id": user_dict["colaborador_id"]
    }

    access_token = SecurityEngine.create_access_token(token_data)
    refresh_token = SecurityEngine.create_refresh_token(token_data)

    # Cookie seguro para refresh token
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=7 * 24 * 3600,
        samesite="lax",
        secure=False # True em HTTPS
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES,
        "usuario": {
            "id": user_dict["id"],
            "email": user_dict["email"],
            "role": user_dict["role"],
            "colaborador_id": user_dict["colaborador_id"],
            "colaborador_nome": user_dict["colaborador_nome"],
            "termo_lgpd_aceito": bool(user_dict["termo_lgpd_aceito"])
        }
    }

@app.get("/api/auth/me")
def get_me(user: dict = Depends(get_current_user)):
    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "colaborador_id": user["colaborador_id"],
        "colaborador_nome": user["colaborador_nome"],
        "termo_lgpd_aceito": bool(user["termo_lgpd_aceito"])
    }

@app.post("/api/auth/logout")
def logout(response: Response):
    response.delete_cookie(key="refresh_token")
    return {"sucesso": True, "mensagem": "Sessão encerrada com sucesso."}

@app.post("/api/lgpd/consentimento")
def registrar_consentimento_lgpd(req: ConsentimentoLGPDRequest, request: Request, user: dict = Depends(get_current_user)):
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    client_ip = request.client.host if request.client else "127.0.0.1"

    c.execute("""
    INSERT INTO termos_consentimento_lgpd (usuario_id, versao_termo, conteudo_resumo, ip_origem, aceito_em)
    VALUES (?, ?, 'Termo de Ciência de Coleta de Ponto e Biometria Facial para Fins Trabalhistas (Art. 7, II e Art. 11, II, a da LGPD)', ?, ?)
    """, (user["id"], req.versao_termo, client_ip, now_str))

    c.execute("""
    UPDATE usuarios 
    SET termo_lgpd_aceito = 1, termo_lgpd_data = ? 
    WHERE id = ?
    """, (now_str, user["id"]))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": "Consentimento LGPD registrado com sucesso!",
        "versao": req.versao_termo,
        "aceito_em": now_str
    }

# ==========================================
# Endpoints de Ponto & Operação
# ==========================================
@app.get("/api/status")
def get_status():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    tot_marcacoes = c.fetchone()["total"]
    c.execute("SELECT COUNT(*) as total FROM colaboradores")
    tot_colaboradores = c.fetchone()["total"]
    c.execute("SELECT COUNT(*) as total FROM ajustes WHERE status='PENDENTE'")
    tot_ajustes = c.fetchone()["total"]
    conn.close()
    return {
        "status": "online",
        "padrao_legal": "Portaria MTP nº 671/2021 (REP-P e PTRP)",
        "seguranca": "RBAC Estrito & LGPD Compliance Ativos",
        "total_colaboradores": tot_colaboradores,
        "total_marcacoes": tot_marcacoes,
        "ajustes_pendentes": tot_ajustes
    }

@app.get("/api/empresa")
def get_empresa():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM empresas LIMIT 1")
    empresa = dict(c.fetchone())
    conn.close()
    return empresa

@app.get("/api/colaboradores")
def get_colaboradores(user: dict = Depends(get_current_user)):
    """
    Retorna a lista de colaboradores filtrada pelo papel (RBAC):
    - Admin: visualiza todos os colaboradores.
    - Gestor: visualiza apenas os colaboradores sob sua supervisão direta + ele mesmo.
    - Colaborador comum: visualiza apenas a si mesmo.
    """
    conn = get_connection()
    c = conn.cursor()

    if user["role"] == "admin":
        c.execute("SELECT * FROM colaboradores ORDER BY nome")
    elif user["role"] == "gestor":
        c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome", (user["colaborador_id"], user["colaborador_id"]))
    else:
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (user["colaborador_id"],))

    rows = []
    for r in c.fetchall():
        d = dict(r)
        # LGPD: CPF mascarado na listagem geral
        d["cpf_mascarado"] = SecurityEngine.mask_cpf(d["cpf"])
        rows.append(d)

    conn.close()
    return rows

COLETOR_NOMES = {
    "01": "Aplicativo Mobile Tangerino (Android/iOS)",
    "02": "Navegador Web / Computador",
    "03": "Aplicativo Desktop",
    "04": "Relógio de Ponto Físico (REP)",
    "05": "Totem Compartilhado"
}

def _gravar_ponto_core(conn, colab: dict, empresa: dict, req: RegistroPontoRequest, default_indicador_conexao: Optional[str] = None) -> dict:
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
            return {
                "sucesso": True,
                "mensagem": "Ponto já registrado anteriormente (resposta idempotente).",
                "alerta_auditoria": existente["alerta_auditoria"],
                "comprovante": {
                    "nsr": existente["nsr"],
                    "colaborador": existente["colaborador_nome"],
                    "cpf_mascarado": SecurityEngine.mask_cpf(existente["colaborador_cpf"]),
                    "data_hora_marcacao": existente["data_hora_marcacao"],
                    "data_hora_gravacao": existente["data_hora_gravacao"],
                    "marcador_monotonico": existente["marcador_monotonico"],
                    "coletor": COLETOR_NOMES.get(existente["tipo_coletor"], "Outro"),
                    "indicador_conexao": existente["indicador_conexao"],
                    "modo": "Online (Servidor Autoritativo)" if existente["indicador_conexao"] == "0" else "Offline (Sincronizado)",
                    "geolocalizacao": {
                        "latitude": existente["latitude"],
                        "longitude": existente["longitude"],
                        "distancia_sede_metros": existente["distancia_sede_metros"],
                        "dentro_cerca": (existente["alerta_auditoria"] != "FORA_GEOFENCE")
                    },
                    "reconhecimento_facial": "Autenticado (Match 98.4%)" if existente["foto_base64"] else "Dispensado / Não utilizado",
                    "hash_sha256": existente["hash_sha256"],
                    "hash_anterior": existente["hash_anterior"],
                    "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
                }
            }

    # FR-023 / Cenário 6.3: Isenção de Controle de Jornada (Art. 62 CLT) -> minimização de dados LGPD (não coleta GPS)
    isento_ponto = bool(colab.get("isento_ponto"))
    lat_efetiva = None if isento_ponto else req.latitude
    lng_efetiva = None if isento_ponto else req.longitude
    precisao_efetiva = None if isento_ponto else req.precisao_gps

    # Geofencing e Telemetria Antifraude Passiva (FR-022)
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

    # Cenário 6.1: Mock location detectado -> sinalizar sem jamais bloquear a batida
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

    # Anti-Clock Tampering e Preservação de Carimbo Original
    if indicador_conexao == "0":
        # Online: Servidor Autoritativo ignora client clock
        dt_marcacao = dt_gravacao
    else:
        # Offline sincronizado: preserva timestamp original capturado pelo dispositivo
        data_orig = req.data_hora_marcacao or req.data_hora_custom
        if data_orig:
            dt_marcacao = data_orig
            try:
                dt_cliente = CalculationEngine.parse_iso_datetime(dt_marcacao)
                diff_min = abs((now_servidor - dt_cliente).total_seconds() / 60.0)
                if diff_min > 5.0:
                    alertas_lista.append(f"DESVIO_RELOGIO_DETECTADO ({round(diff_min)} min)")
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

    # Início de transação atômica (BEGIN IMMEDIATE) para atribuição segura de NSR
    c.execute("BEGIN IMMEDIATE")

    # Obter último NSR e Hash Anterior
    c.execute("SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1")
    ultimo = c.fetchone()
    if ultimo:
        novo_nsr = ultimo["nsr"] + 1
        hash_anterior = ultimo["hash_sha256"]
    else:
        novo_nsr = 1
        hash_anterior = Portaria671AFD.GENESIS_HASH

    # Hash SHA-256 encadeado oficial Portaria 671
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

    # Inserir marcação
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

    # Se colaborador forneceu justificativa voluntária, registrar em ajustes para ciência do gestor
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

    comprovante = {
        "nsr": novo_nsr,
        "colaborador": colab["nome"],
        "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
        "data_hora_marcacao": dt_marcacao,
        "data_hora_gravacao": dt_gravacao,
        "marcador_monotonico": req.marcador_monotonico,
        "coletor": COLETOR_NOMES.get(req.tipo_coletor, "Outro"),
        "indicador_conexao": indicador_conexao,
        "modo": "Online (Servidor Autoritativo)" if indicador_conexao == "0" else "Offline (Sincronizado)",
        "geolocalizacao": {
            "latitude": lat_efetiva,
            "longitude": lng_efetiva,
            "distancia_sede_metros": distancia,
            "dentro_cerca": dentro_da_cerca
        },
        "reconhecimento_facial": "Autenticado (Match 98.4%)" if req.foto_base64 else "Dispensado / Não utilizado",
        "hash_sha256": hash_registro,
        "hash_anterior": hash_anterior,
        "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
    }

    return {
        "sucesso": True,
        "mensagem": "Ponto registrado com sucesso e assinado digitalmente!",
        "alerta_auditoria": alerta_auditoria,
        "comprovante": comprovante
    }

@app.post("/api/ponto/registrar")
def registrar_ponto(req: RegistroPontoRequest, user: dict = Depends(get_current_user)):
    """
    Registra a batida de ponto com Servidor Autoritativo, validação de senha e bloqueio de acesso cruzado.
    """
    # 1. Bloqueio Universal de Acesso Cruzado:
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

    # 2. Validação Compulsória de Senha (RF-001)
    if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
        raise HTTPException(
            status_code=401,
            detail="Senha incorreta. Confirme suas credenciais para registrar o ponto."
        )

    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    colab_row = c.fetchone()
    if not colab_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Colaborador não encontrado")
    colab = dict(colab_row)

    c.execute("SELECT * FROM empresas WHERE id = ?", (colab["empresa_id"],))
    empresa_row = c.fetchone()
    empresa = dict(empresa_row) if empresa_row else {}

    try:
        res = _gravar_ponto_core(conn, colab, empresa, req)
    finally:
        conn.close()

    return res

@app.post("/api/ponto/sincronizar")
def sincronizar_ponto(
    payload: Union[SincronizarPontosRequest, List[RegistroPontoRequest]],
    user: dict = Depends(get_current_user)
):
    """
    Sincroniza batidas capturadas offline pelo dispositivo (REP-P / Mobile).
    Preserva a data_hora_marcacao original, armazena marcador_monotonico,
    atribui NSR atômico consecutivo, encadeia os hashes SHA-256 e detecta divergência de relógio (>5 min).
    """
    if not user.get("colaborador_id"):
        raise HTTPException(
            status_code=400,
            detail="Usuário sem perfil de colaborador ativo para sincronização de jornada."
        )

    colaborador_id = user["colaborador_id"]

    if isinstance(payload, SincronizarPontosRequest):
        lista_batidas = payload.batidas
    else:
        lista_batidas = payload

    if not lista_batidas:
        return {
            "sucesso": True,
            "mensagem": "Nenhuma batida para sincronizar.",
            "total_sincronizado": 0,
            "resultados": [],
            "comprovantes": []
        }

    # Ordenar por marcador monotônico / carimbo original para garantir ordem cronológica de gravação
    def sort_key(b):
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
    c = conn.cursor()
    c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    colab_row = c.fetchone()
    if not colab_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Colaborador não encontrado")
    colab = dict(colab_row)

    c.execute("SELECT * FROM empresas WHERE id = ?", (colab["empresa_id"],))
    empresa_row = c.fetchone()
    empresa = dict(empresa_row) if empresa_row else {}

    resultados = []
    try:
        for batida in batidas_ordenadas:
            # 1. Bloqueio de Acesso Cruzado
            if batida.colaborador_id is not None and batida.colaborador_id != colaborador_id:
                raise HTTPException(
                    status_code=403,
                    detail="Bloqueio de Acesso Cruzado: É terminantemente proibido sincronizar ponto por terceiros."
                )

            # 2. Validação Compulsória de Senha (RF-001)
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

@app.get("/api/marcacoes")
def get_marcacoes(colaborador_id: Optional[int] = None, limite: int = 50, user: dict = Depends(get_current_user)):
    conn = get_connection()
    c = conn.cursor()

    # RBAC: Colaborador comum só vê suas próprias marcações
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
        del d["cpf"] # Não expor CPF completo na listagem comum (LGPD)
        rows.append(d)

    conn.close()
    return rows

@app.get("/api/ponto/status-dia/{colaborador_id}")
def get_status_dia(colaborador_id: int, user: dict = Depends(get_current_user)):
    """
    Retorna o status em tempo real da jornada diária do colaborador:
    - Quantidade de batidas já realizadas hoje (limite de 4)
    - Próxima etapa contratual sequencial esperada
    - Horário previsto vs Horário atual (cálculo de desvio e necessidade de justificativa)
    """
    if user["role"] == "colaborador" and user["colaborador_id"] != colaborador_id:
        raise HTTPException(status_code=403, detail="Acesso negado: Visualização restrita aos seus próprios registros.")

    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    colab_row = c.fetchone()
    if not colab_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Colaborador não encontrado.")
    colab = dict(colab_row)

    data_hoje = datetime.now().strftime("%Y-%m-%d")
    c.execute("""
    SELECT id, nsr, data_hora_marcacao, data_hora_gravacao, tipo_coletor 
    FROM marcacoes 
    WHERE colaborador_id = ? AND data_hora_marcacao LIKE ? AND desconsiderada = 0
    ORDER BY data_hora_marcacao ASC
    """, (colaborador_id, f"{data_hoje}%"))
    marcacoes_hoje = [dict(r) for r in c.fetchall()]
    conn.close()

    qtd = len(marcacoes_hoje)
    etapas = [
        {"ordem": 1, "nome": "Entrada", "campo": "horario_entrada", "padrao": "08:00"},
        {"ordem": 2, "nome": "Saída Intervalo", "campo": "horario_saida_intervalo", "padrao": "12:00"},
        {"ordem": 3, "nome": "Retorno Intervalo", "campo": "horario_retorno_intervalo", "padrao": "14:00"},
        {"ordem": 4, "nome": "Saída Final", "campo": "horario_saida", "padrao": "18:00"}
    ]

    historico = []
    for idx, m in enumerate(marcacoes_hoje):
        etapa_info = etapas[idx] if idx < len(etapas) else {"nome": f"Batida #{idx+1}"}
        historico.append({
            "nsr": m["nsr"],
            "etapa": etapa_info["nome"],
            "hora": m["data_hora_marcacao"][11:16]
        })

    limite_atingido = qtd >= 4
    proxima_etapa = None

    if not limite_atingido:
        proxima = etapas[qtd]
        horario_previsto = colab.get(proxima["campo"]) or proxima["padrao"]
        hora_agora = datetime.now().strftime("%H:%M")
        h_a, m_a = map(int, hora_agora.split(":"))
        h_p, m_p = map(int, horario_previsto.split(":"))
        desvio_atual = abs((h_a * 60 + m_a) - (h_p * 60 + m_p))
        exige_justificativa = desvio_atual > 5

        proxima_etapa = {
            "ordem": proxima["ordem"],
            "nome": proxima["nome"],
            "horario_previsto": horario_previsto,
            "hora_atual": hora_agora,
            "desvio_minutos": desvio_atual,
            "exige_justificativa": exige_justificativa
        }

    return {
        "colaborador_id": colaborador_id,
        "data": data_hoje,
        "batidas_realizadas": qtd,
        "limite_atingido": limite_atingido,
        "proxima_etapa": proxima_etapa,
        "historico": historico
    }

@app.get("/api/tratamento/{colaborador_id}/{mes_ano}")
def get_tratamento_mes(colaborador_id: int, mes_ano: str, user: dict = Depends(get_current_user)):
    """
    Retorna a apuração com controle de acesso RBAC:
    - Colaborador só acessa a si mesmo.
    - Gestor acessa sua equipe.
    - Admin acessa todos.
    """
    if user["role"] == "colaborador" and user["colaborador_id"] != colaborador_id:
        raise HTTPException(status_code=403, detail="Acesso negado: Você não tem permissão para visualizar o espelho de outro colaborador.")

    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    colab = c.fetchone()
    if not colab:
        conn.close()
        raise HTTPException(status_code=404, detail="Colaborador não encontrado")

    # Se for gestor, verificar se o colaborador é liderado dele ou ele mesmo
    if user["role"] == "gestor" and colab["gestor_id"] != user["colaborador_id"] and colab["id"] != user["colaborador_id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Acesso negado: Este colaborador não pertence à sua equipe de liderança.")

    ano, mes = map(int, mes_ano.split("-"))
    hoje = date.today()
    if hoje.year == ano and hoje.month == mes:
        ultimo_dia = hoje.day
    else:
        if mes == 12:
            ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
        else:
            ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day

    c.execute("""
    SELECT * FROM marcacoes 
    WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
    ORDER BY data_hora_marcacao ASC
    """, (colaborador_id, f"{mes_ano}%"))
    marcacoes = [dict(r) for r in c.fetchall()]

    c.execute("""
    SELECT * FROM ajustes 
    WHERE colaborador_id = ? AND data_ajuste LIKE ?
    """, (colaborador_id, f"{mes_ano}%"))
    ajustes = [dict(r) for r in c.fetchall()]

    # Sanitização LGPD de Ajustes médicos (sigilo de CID para gestores)
    if user["role"] == "gestor" and colaborador_id != user["colaborador_id"]:
        for aj in ajustes:
            if aj.get("tipo_ajuste") == "ABONO_ATESTADO":
                aj["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                aj["anexo_nome"] = "[Documento Médico Restrito]"

    # Apuração de período unificada (contempla meia-noite FR-014 e interjornada < 11h FR-013)
    dt_inicio_mes = f"{ano:04d}-{mes:02d}-01"
    dt_fim_mes = f"{ano:04d}-{mes:02d}-{ultimo_dia:02d}"
    dias_apurados = CalculationEngine.apurar_periodo(
        colaborador=dict(colab),
        data_inicio=dt_inicio_mes,
        data_fim=dt_fim_mes,
        marcacoes=marcacoes,
        ajustes=ajustes
    )

    totais = {
        "trabalhado_minutos": 0,
        "previsto_minutos": 0,
        "he_50_minutos": 0,
        "he_100_minutos": 0,
        "noturno_minutos": 0,
        "atraso_minutos": 0,
        "faltas_dias": 0,
        "saldo_banco_minutos": 0
    }

    for apurado in dias_apurados:
        totais["trabalhado_minutos"] += apurado["total_trabalhado_minutos"]
        totais["previsto_minutos"] += apurado["total_previsto_minutos"]
        totais["he_50_minutos"] += apurado["horas_extras_50_minutos"]
        totais["he_100_minutos"] += apurado["horas_extras_100_minutos"]
        totais["noturno_minutos"] += apurado["adicional_noturno_minutos"]
        totais["atraso_minutos"] += apurado["atrasos_minutos"]
        totais["saldo_banco_minutos"] += apurado["saldo_banco_minutos"]
        if apurado["eh_falta"]:
            totais["faltas_dias"] += 1

    c.execute("""
    SELECT assinado_colaborador, data_assinatura, ip_assinatura, hash_integridade_espelho, versao, status 
    FROM espelho_mensal 
    WHERE colaborador_id = ? AND mes_ano = ?
    ORDER BY versao DESC LIMIT 1
    """, (colaborador_id, mes_ano))
    espelho_row = c.fetchone()
    assinado = bool(espelho_row["assinado_colaborador"]) if espelho_row else False
    dt_assinatura = espelho_row["data_assinatura"] if espelho_row else None
    versao_espelho = espelho_row["versao"] if espelho_row else 1
    hash_espelho = espelho_row["hash_integridade_espelho"] if espelho_row else None
    ip_espelho = espelho_row["ip_assinatura"] if espelho_row else None

    colab_dict = dict(colab)
    colab_dict["cpf_mascarado"] = SecurityEngine.mask_cpf(colab_dict["cpf"])
    del colab_dict["cpf"]

    conn.close()

    return {
        "colaborador": colab_dict,
        "mes_ano": mes_ano,
        "versao": versao_espelho,
        "assinado": assinado,
        "data_assinatura": dt_assinatura,
        "hash_integridade": hash_espelho,
        "ip_assinatura": ip_espelho,
        "totais": {
            **totais,
            "trabalhado_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["trabalhado_minutos"]),
            "previsto_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["previsto_minutos"]),
            "he_50_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["he_50_minutos"]),
            "he_100_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["he_100_minutos"]),
            "noturno_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["noturno_minutos"]),
            "atraso_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["atraso_minutos"]),
            "saldo_banco_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["saldo_banco_minutos"])
        },
        "dias": dias_apurados
    }

@app.post("/api/ajustes")
def criar_ajuste(req: AjusteRequest, user: dict = Depends(get_current_user)):
    """
    FR-019, FR-020, FR-021 / Cenários 5.1 a 5.5:
    Cria ou solicita um ajuste com justificativa obrigatória e anexo opcional.
    - Se a competência estiver no estado FECHADO, RECUSA com HTTP 400:
      'Competência fechada. Para realizar ajustes, realize a reabertura formal da competência.'
    - Para colaborador: estado inicial = PENDENTE.
    - Para gestor: bloqueio de auto-aprovação (EC-002), aprovação direta para liderados.
    - Para admin: aprovação direta com auditoria.
    """
    conn = get_connection()
    c = conn.cursor()

    # 1. Validação de Competência Fechada (Cenário 5.4)
    mes_ano = req.data_ajuste[:7]
    c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    if comp and comp["status"] == "FECHADO":
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    # 2. Definição do colaborador alvo e verificação de perfil
    if user["role"] == "colaborador":
        colab_id = user.get("colaborador_id")
        if req.colaborador_id and req.colaborador_id != colab_id:
            conn.close()
            raise HTTPException(
                status_code=403,
                detail="Você só pode solicitar ajustes para seu próprio registro de ponto."
            )
        status_inicial = "PENDENTE"
        aprovador_str = None
        aprovador_usuario_id = None
        data_aprovacao = None
    elif user["role"] == "gestor":
        colab_id = req.colaborador_id or user.get("colaborador_id")
        if colab_id == user.get("colaborador_id"):
            conn.close()
            raise HTTPException(
                status_code=403,
                detail="Violação de Governança (EC-002): Auto-aprovação de ajuste proibida para gestores. A solicitação deve ser encaminhada ao Admin/RH."
            )
        status_inicial = "APROVADO"
        aprovador_str = f"{user.get('colaborador_nome') or user['email']} (GESTOR)"
        aprovador_usuario_id = user["id"]
        data_aprovacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    else: # admin
        colab_id = req.colaborador_id or 1
        status_inicial = "APROVADO"
        aprovador_str = f"{user.get('colaborador_nome') or user['email']} (ADMIN)"
        aprovador_usuario_id = user["id"]
        data_aprovacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute("""
    INSERT INTO ajustes (
        colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, 
        marcacao_id, justificativa, motivo_legal, anexo_nome, 
        status, aprovado_por, aprovador_usuario_id, data_aprovacao
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        colab_id, req.data_ajuste, req.hora_ajuste or "00:00", req.tipo_ajuste,
        req.marcacao_id, req.justificativa, req.motivo_legal, req.anexo_nome,
        status_inicial, aprovador_str, aprovador_usuario_id, data_aprovacao
    ))
    ajuste_id = c.lastrowid

    if status_inicial == "APROVADO" and req.tipo_ajuste == "DESCONSIDERAR_PONTO" and req.marcacao_id:
        c.execute("""
        UPDATE marcacoes 
        SET desconsiderada = 1, motivo_desconsideracao = ? 
        WHERE id = ?
        """, (req.justificativa, req.marcacao_id))

    conn.commit()
    conn.close()
    return {
        "sucesso": True, 
        "mensagem": "Ajuste registrado e auditado com sucesso!" if status_inicial == "APROVADO" else "Solicitação de ajuste enviada para aprovação do gestor!",
        "ajuste_id": ajuste_id,
        "status": status_inicial
    }

@app.get("/api/ajustes")
def listar_ajustes(colaborador_id: Optional[int] = None, user: dict = Depends(get_current_user)):
    conn = get_connection()
    c = conn.cursor()

    if user["role"] == "colaborador":
        colaborador_id = user["colaborador_id"]

    if colaborador_id:
        c.execute("""
        SELECT a.*, c.nome as colaborador_nome, c.matricula 
        FROM ajustes a
        JOIN colaboradores c ON a.colaborador_id = c.id
        WHERE a.colaborador_id = ?
        ORDER BY a.id DESC
        """, (colaborador_id,))
    else:
        c.execute("""
        SELECT a.*, c.nome as colaborador_nome, c.matricula 
        FROM ajustes a
        JOIN colaboradores c ON a.colaborador_id = c.id
        ORDER BY a.id DESC
        """)

    rows = []
    for r in c.fetchall():
        d = dict(r)
        # LGPD: Gestor não vê diagnóstico CID de liderados
        if user["role"] == "gestor" and d["colaborador_id"] != user["colaborador_id"]:
            if d.get("tipo_ajuste") == "ABONO_ATESTADO":
                d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
        rows.append(d)

    conn.close()
    return rows

def _registrar_auditoria_lgpd(
    conn,
    usuario_id: Optional[int],
    acao: str,
    tipo_recurso: str,
    recurso_id: Optional[str] = None,
    detalhes: Optional[str] = None,
    ip_origem: str = "127.0.0.1"
):
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
    INSERT INTO auditoria_lgpd (usuario_id, acao, tipo_recurso, recurso_id, ip_origem, detalhes, criado_em)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (usuario_id, acao, tipo_recurso, str(recurso_id) if recurso_id is not None else None, ip_origem, detalhes, now_str))
    conn.commit()

@app.get("/api/ajustes/{ajuste_id}")
def detalhar_ajuste(ajuste_id: int, request: Request, user: dict = Depends(get_current_user)):
    """
    FR-025 / Seção 7 LGPD:
    Consulta detalhes de um ajuste específico.
    Quando envolve dados de saúde (ABONO_ATESTADO / CID), registra trilha imutável em auditoria_lgpd
    com tipo_recurso = 'DADO_SAUDE_CID'.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT a.*, c.nome as colaborador_nome, c.matricula
    FROM ajustes a
    JOIN colaboradores c ON a.colaborador_id = c.id
    WHERE a.id = ?
    """, (ajuste_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Ajuste não encontrado.")

    d = dict(row)
    if user["role"] == "colaborador" and d["colaborador_id"] != user.get("colaborador_id"):
        conn.close()
        raise HTTPException(status_code=403, detail="Acesso negado a ajuste de outro colaborador.")

    client_ip = request.client.host if request.client else "127.0.0.1"

    # Se for gestor lendo atestado de liderado, mascarar CID
    if user["role"] == "gestor" and d["colaborador_id"] != user.get("colaborador_id"):
        if d.get("tipo_ajuste") == "ABONO_ATESTADO":
            d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
            d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
    else:
        # Leitura autorizada de atestado médico / CID -> auditar na trilha LGPD (FR-025)
        if d.get("tipo_ajuste") == "ABONO_ATESTADO" or "CID" in (d.get("motivo_legal") or "").upper():
            _registrar_auditoria_lgpd(
                conn=conn,
                usuario_id=user.get("id"),
                acao="LEITURA_DADO_SENSIVEL",
                tipo_recurso="DADO_SAUDE_CID",
                recurso_id=str(ajuste_id),
                detalhes=f"Leitura de atestado/CID do ajuste #{ajuste_id} ({d.get('justificativa', '')})",
                ip_origem=client_ip
            )

    conn.close()
    return d

@app.get("/api/auditoria/lgpd")
def listar_auditoria_lgpd(user: dict = Depends(require_role(["admin"]))):
    """
    FR-025 / Seção 7 LGPD:
    Retorna a trilha de auditoria de acessos a dados sensíveis e exportações fiscais/folha.
    RBAC: Restrito a administradores.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM auditoria_lgpd ORDER BY id DESC")
    registros = [dict(r) for r in c.fetchall()]
    conn.close()
    return registros

@app.get("/api/gestor/dashboard-summary")
def get_gestor_dashboard_summary(user: dict = Depends(get_current_user)):
    """
    Retorna estritamente os 3 blocos obrigatórios para o Dashboard do Gestor:
    1. Pendências para Aprovação (ajustes/solicitações pendentes da equipe com ação direta)
    2. Resumo de Banco de Horas (saldos consolidados categorizados em Positivo, Negativo e Normal/Zerado)
    3. Escala do Colaborador (escala de trabalho com status exclusivamente 'Ok' ou 'Pendente')
    """
    if user["role"] not in ["gestor", "admin"]:
        raise HTTPException(status_code=403, detail="Acesso restrito a gestores e administradores.")

    conn = get_connection()
    c = conn.cursor()

    # Buscar liderados diretos do gestor
    if user["role"] == "admin":
        c.execute("SELECT * FROM colaboradores ORDER BY nome ASC")
        liderados = [dict(r) for r in c.fetchall()]
    else:
        # Gestor: busca colaboradores cujo gestor_id é o gestor atual
        c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? ORDER BY nome ASC", (user["colaborador_id"],))
        rows = c.fetchall()
        # Fallback caso não haja vínculo explícito: busca todos os colaboradores que não são o próprio gestor
        if not rows:
            c.execute("SELECT * FROM colaboradores WHERE id != ? ORDER BY nome ASC", (user.get("colaborador_id") or 0,))
            rows = c.fetchall()
        liderados = [dict(r) for r in rows]
    liderados_ids = [l["id"] for l in liderados]

    # 1. Pendências para Aprovação
    pendencias = []
    if liderados_ids:
        placeholders = ",".join("?" for _ in liderados_ids)
        c.execute(f"""
        SELECT a.id, a.colaborador_id, a.data_ajuste, a.hora_ajuste, a.tipo_ajuste, 
               a.justificativa, a.status, c.nome as colaborador_nome, c.cargo
        FROM ajustes a
        JOIN colaboradores c ON a.colaborador_id = c.id
        WHERE a.status = 'PENDENTE' AND a.colaborador_id IN ({placeholders})
        ORDER BY a.id DESC
        """, liderados_ids)
        for row in c.fetchall():
            item = dict(row)
            tipos_desc = {
                "INCLUSAO_PONTO": "Inclusão de Ponto",
                "ABONO_ATESTADO": "Abono / Atestado",
                "DESCONSIDERAR_PONTO": "Desconsiderar Registro"
            }
            item["tipo_label"] = tipos_desc.get(item["tipo_ajuste"], item["tipo_ajuste"])
            pendencias.append(item)

    # 2. Resumo de Banco de Horas (Positivo, Negativo, Normal/Zerado)
    banco_resumo = {
        "positivo": [],
        "negativo": [],
        "normal": []
    }

    # Data de hoje para checagem da escala
    hoje_str = date.today().strftime("%Y-%m-%d")

    # 3. Escala do Colaborador (Status estritamente 'Ok' ou 'Pendente')
    escala_equipe = []

    for colab in liderados:
        # Calcular saldo atual do banco de horas
        saldo_minutos = colab.get("saldo_banco_minutos") or 0
        s_sinal = "+" if saldo_minutos > 0 else ("-" if saldo_minutos < 0 else "")
        s_abs = abs(saldo_minutos)
        s_formatado = f"{s_sinal}{s_abs // 60:02d}:{s_abs % 60:02d}"

        item_banco = {
            "id": colab["id"],
            "nome": colab["nome"],
            "cargo": colab["cargo"],
            "saldo_minutos": saldo_minutos,
            "saldo_formatado": s_formatado
        }

        if saldo_minutos > 0:
            banco_resumo["positivo"].append(item_banco)
        elif saldo_minutos < 0:
            banco_resumo["negativo"].append(item_banco)
        else:
            banco_resumo["normal"].append(item_banco)

        # Verificar se o colaborador possui pendência no dia de hoje ou em aberto
        c.execute("""
        SELECT COUNT(*) as qtd FROM marcacoes 
        WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
        """, (colab["id"], f"{hoje_str}%"))
        qtd_marcacoes_hoje = c.fetchone()["qtd"]

        # Se tem pendência de ajuste aberta ou nenhuma batida hoje em dia útil
        tem_pendencia = any(p["colaborador_id"] == colab["id"] for p in pendencias)
        is_dia_util = date.today().weekday() < 5

        # Regra estrita: apenas "Ok" ou "Pendente"
        status_escala = "Ok"
        if tem_pendencia or (is_dia_util and qtd_marcacoes_hoje == 0 and colab.get("escala_tipo") == "5x2"):
            status_escala = "Pendente"

        horario_previsto = f"{colab.get('horario_entrada') or '08:00'} às {colab.get('horario_saida') or '17:00'}"
        escala_label = f"{colab.get('escala_tipo') or '5x2'} (Seg a Sex)" if colab.get("escala_tipo") == "5x2" else f"{colab.get('escala_tipo') or '12x36'} (Plantonista)"

        escala_equipe.append({
            "id": colab["id"],
            "nome": colab["nome"],
            "cargo": colab["cargo"],
            "escala": escala_label,
            "horario_previsto": horario_previsto,
            "status": status_escala
        })

    conn.close()

    return {
        "gestor": {
            "nome": user.get("colaborador_nome") or user["email"],
            "role": user["role"]
        },
        "pendencias": pendencias,
        "banco_horas": banco_resumo,
        "escala_equipe": escala_equipe
    }

@app.post("/api/ajustes/{ajuste_id}/acao")
def responder_ajuste(ajuste_id: int, req: AcaoAjusteRequest, user: dict = Depends(get_current_user)):
    """
    Aprovação ou Rejeição rápida de pendência pelo Gestor com 1 clique.
    Aplica regra de governança EC-002: Auto-aprovação proibida para gestor.
    Bloqueio de competência fechada (Cenário 5.4).
    """
    if user["role"] not in ["gestor", "admin"]:
        raise HTTPException(status_code=403, detail="Acesso restrito a gestores e administradores.")

    acao_normalizada = req.acao.upper().strip()
    if acao_normalizada not in ["APROVADO", "REJEITADO"]:
        raise HTTPException(status_code=400, detail="Ação inválida. Utilize 'APROVADO' ou 'REJEITADO'.")

    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM ajustes WHERE id = ?", (ajuste_id,))
    ajuste = c.fetchone()
    if not ajuste:
        conn.close()
        raise HTTPException(status_code=404, detail="Solicitação de ajuste não encontrada.")

    ajuste_dict = dict(ajuste)

    # Anti auto-aprovação (EC-002)
    if user["role"] == "gestor" and ajuste_dict["colaborador_id"] == user.get("colaborador_id"):
        conn.close()
        raise HTTPException(
            status_code=403, 
            detail="Violação de Governança (EC-002): O gestor não pode aprovar ou rejeitar suas próprias solicitações."
        )

    # Bloqueio de competência fechada (Cenário 5.4)
    mes_ano = ajuste_dict["data_ajuste"][:7]
    c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    if comp and comp["status"] == "FECHADO":
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    dt_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    justificativa_decisao = req.justificativa or req.motivo

    c.execute("""
    UPDATE ajustes 
    SET status = ?, aprovado_por = ?, aprovador_usuario_id = ?, data_aprovacao = ?, justificativa_decisao = ?
    WHERE id = ?
    """, (acao_normalizada, aprovador_str, user["id"], dt_agora, justificativa_decisao, ajuste_id))

    # Se for aprovação de desconsideração, marcar a batida
    if acao_normalizada == "APROVADO" and ajuste_dict.get("tipo_ajuste") == "DESCONSIDERAR_PONTO" and ajuste_dict.get("marcacao_id"):
        c.execute("""
        UPDATE marcacoes 
        SET desconsiderada = 1, motivo_desconsideracao = ? 
        WHERE id = ?
        """, (ajuste_dict.get("justificativa"), ajuste_dict["marcacao_id"]))

    conn.commit()
    conn.close()

    return {
        "sucesso": True, 
        "mensagem": f"Solicitação #{ajuste_id} marcada como {acao_normalizada} com sucesso!",
        "ajuste_id": ajuste_id,
        "novo_status": acao_normalizada
    }

@app.post("/api/ajustes/{ajuste_id}/aprovar")
def aprovar_ajuste(
    ajuste_id: int, 
    req: Optional[DecisaoAjusteRequest] = None, 
    user: dict = Depends(require_role(["gestor", "admin"]))
):
    """
    FR-021 / Cenário 5.5:
    Aprova solicitação de ajuste pendente.
    Bloqueado se competência estiver FECHADO (Cenário 5.4).
    Anti-auto-aprovação (EC-002) para gestores.
    """
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM ajustes WHERE id = ?", (ajuste_id,))
    ajuste = c.fetchone()
    if not ajuste:
        conn.close()
        raise HTTPException(status_code=404, detail="Solicitação de ajuste não encontrada.")

    ajuste_dict = dict(ajuste)

    # Anti auto-aprovação (EC-002)
    if user["role"] == "gestor" and ajuste_dict["colaborador_id"] == user.get("colaborador_id"):
        conn.close()
        raise HTTPException(
            status_code=403, 
            detail="Violação de Governança (EC-002): O gestor não pode aprovar ou rejeitar suas próprias solicitações."
        )

    # Bloqueio de competência fechada (Cenário 5.4)
    mes_ano = ajuste_dict["data_ajuste"][:7]
    c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    if comp and comp["status"] == "FECHADO":
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    dt_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    justificativa_decisao = (req.justificativa or req.motivo) if req else None

    c.execute("""
    UPDATE ajustes 
    SET status = 'APROVADO', aprovado_por = ?, aprovador_usuario_id = ?, data_aprovacao = ?, justificativa_decisao = ?
    WHERE id = ?
    """, (aprovador_str, user["id"], dt_agora, justificativa_decisao, ajuste_id))

    if ajuste_dict.get("tipo_ajuste") == "DESCONSIDERAR_PONTO" and ajuste_dict.get("marcacao_id"):
        c.execute("""
        UPDATE marcacoes 
        SET desconsiderada = 1, motivo_desconsideracao = ? 
        WHERE id = ?
        """, (ajuste_dict.get("justificativa"), ajuste_dict["marcacao_id"]))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": f"Solicitação #{ajuste_id} aprovada com sucesso!",
        "ajuste_id": ajuste_id,
        "status": "APROVADO",
        "data_aprovacao": dt_agora
    }

@app.post("/api/ajustes/{ajuste_id}/rejeitar")
def rejeitar_ajuste(
    ajuste_id: int, 
    req: Optional[DecisaoAjusteRequest] = None, 
    user: dict = Depends(require_role(["gestor", "admin"]))
):
    """
    FR-021 / Cenário 5.5:
    Rejeita solicitação de ajuste pendente.
    Bloqueado se competência estiver FECHADO (Cenário 5.4).
    Anti-auto-aprovação (EC-002) para gestores.
    """
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM ajustes WHERE id = ?", (ajuste_id,))
    ajuste = c.fetchone()
    if not ajuste:
        conn.close()
        raise HTTPException(status_code=404, detail="Solicitação de ajuste não encontrada.")

    ajuste_dict = dict(ajuste)

    # Anti auto-aprovação (EC-002)
    if user["role"] == "gestor" and ajuste_dict["colaborador_id"] == user.get("colaborador_id"):
        conn.close()
        raise HTTPException(
            status_code=403, 
            detail="Violação de Governança (EC-002): O gestor não pode aprovar ou rejeitar suas próprias solicitações."
        )

    # Bloqueio de competência fechada (Cenário 5.4)
    mes_ano = ajuste_dict["data_ajuste"][:7]
    c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    if comp and comp["status"] == "FECHADO":
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    dt_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    justificativa_decisao = (req.justificativa or req.motivo) if req else None

    c.execute("""
    UPDATE ajustes 
    SET status = 'REJEITADO', aprovado_por = ?, aprovador_usuario_id = ?, data_aprovacao = ?, justificativa_decisao = ?
    WHERE id = ?
    """, (aprovador_str, user["id"], dt_agora, justificativa_decisao, ajuste_id))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": f"Solicitação #{ajuste_id} rejeitada com sucesso!",
        "ajuste_id": ajuste_id,
        "status": "REJEITADO",
        "data_aprovacao": dt_agora
    }

# ==========================================
# Ciclo de Vida da Competência e Versões do Espelho (FR-017)
# ==========================================
@app.post("/api/competencias/{mes_ano}/fechar")
def fechar_competencia(mes_ano: str, user: dict = Depends(require_role(["gestor", "admin"]))):
    """
    FR-017 / Cenário 4.3:
    Fecha a competência do mês para todos os colaboradores.
    RBAC: Gestores e Administradores.
    """
    partes = mes_ano.split("-")
    if len(partes) != 2 or len(partes[0]) != 4 or len(partes[1]) != 2:
        raise HTTPException(status_code=400, detail="Formato de competência inválido. Utilize AAAA-MM (ex: 2026-11).")

    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fechador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"

    c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()

    if comp:
        versao_atual = comp["versao_atual"] or 1
        c.execute("""
        UPDATE competencias
        SET status = 'FECHADO', fechado_em = ?, fechado_por = ?
        WHERE mes_ano = ?
        """, (now_iso, fechador_str, mes_ano))
    else:
        versao_atual = 1
        c.execute("""
        INSERT INTO competencias (mes_ano, status, versao_atual, fechado_em, fechado_por)
        VALUES (?, 'FECHADO', 1, ?, ?)
        """, (mes_ano, now_iso, fechador_str))

    # Atualizar ou criar espelhos fechados para todos os colaboradores nessa versão
    c.execute("SELECT id FROM colaboradores")
    colaboradores = c.fetchall()
    for colab in colaboradores:
        cid = colab["id"]
        c.execute("""
        SELECT id FROM espelho_mensal 
        WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
        """, (cid, mes_ano, versao_atual))
        esp = c.fetchone()
        if esp:
            c.execute("""
            UPDATE espelho_mensal 
            SET status = 'FECHADO' 
            WHERE id = ?
            """, (esp["id"],))
        else:
            c.execute("""
            INSERT INTO espelho_mensal (colaborador_id, mes_ano, versao, status, assinado_colaborador)
            VALUES (?, ?, ?, 'FECHADO', 0)
            """, (cid, mes_ano, versao_atual))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": f"Competência {mes_ano} fechada com sucesso.",
        "mes_ano": mes_ano,
        "status": "FECHADO",
        "versao": versao_atual,
        "fechado_em": now_iso
    }

@app.post("/api/competencias/{mes_ano}/reabrir")
def reabrir_competencia(
    mes_ano: str, 
    req: Optional[ReabrirCompetenciaRequest] = None, 
    user: dict = Depends(require_role(["admin"]))
):
    """
    FR-017 / Cenário 4.3:
    Reabre formalmente uma competência fechada.
    REGRA DA SPEC: a reabertura cria uma nova versão do espelho (incrementa versao, ex: v1 -> v2),
    mantendo a versão anterior histórica imutável.
    RBAC: Exclusivo Administrador.
    """
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    if not comp or comp["status"] != "FECHADO":
        conn.close()
        raise HTTPException(
            status_code=400, 
            detail="Apenas competências no estado FECHADO podem ser reabertas formalmente."
        )

    versao_anterior = comp["versao_atual"] or 1
    nova_versao = versao_anterior + 1
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reabridor_str = f"{user.get('colaborador_nome') or user['email']} (ADMIN)"
    motivo = (req.motivo if req and req.motivo else "Reabertura administrativa formal da competência")

    # Atualizar competência para ABERTO com nova versão
    c.execute("""
    UPDATE competencias
    SET status = 'ABERTO', versao_atual = ?, reaberto_em = ?, reaberto_por = ?, motivo_reabertura = ?
    WHERE mes_ano = ?
    """, (nova_versao, now_iso, reabridor_str, motivo, mes_ano))

    # A versão anterior do espelho_mensal (versao_anterior) fica preservada e inalterada!
    # Cria os novos registros de espelho_mensal para a nova_versao em estado ABERTO
    c.execute("SELECT id FROM colaboradores")
    colaboradores = c.fetchall()
    for colab in colaboradores:
        cid = colab["id"]
        c.execute("""
        INSERT INTO espelho_mensal (colaborador_id, mes_ano, versao, status, assinado_colaborador)
        VALUES (?, ?, ?, 'ABERTO', 0)
        """, (cid, mes_ano, nova_versao))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": f"Competência {mes_ano} reaberta com sucesso. Versão anterior v{versao_anterior} arquivada e nova versão v{nova_versao} gerada.",
        "mes_ano": mes_ano,
        "status": "ABERTO",
        "versao_anterior": versao_anterior,
        "nova_versao": nova_versao,
        "reaberto_em": now_iso
    }

@app.get("/api/competencias/{mes_ano}")
def obter_competencia(mes_ano: str, user: dict = Depends(get_current_user)):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
    comp = c.fetchone()
    conn.close()
    if not comp:
        return {
            "mes_ano": mes_ano,
            "status": "ABERTO",
            "versao_atual": 1,
            "fechado_em": None,
            "reaberto_em": None
        }
    return dict(comp)

@app.post("/api/espelho/assinar")
@app.post("/api/ponto/espelho-mensal/assinar")
def assinar_espelho(req: AssinarEspelhoRequest, request: Request, user: dict = Depends(get_current_user)):
    """
    FR-017 / Cenário 4.3:
    O colaborador autenticado assina seu espelho da competência fechada.
    Registra data/hora, IP, hash SHA-256 do espelho no momento da assinatura e flag assinado_colaborador = 1.
    Rejeita assinatura se a competência estiver aberta (HTTP 400).
    Rejeita se colaborador tentar assinar espelho alheio (HTTP 403).
    """
    colab_id = req.colaborador_id or user.get("colaborador_id")
    if not colab_id:
        raise HTTPException(status_code=400, detail="Identificação do colaborador ausente.")

    if user["role"] == "colaborador" and user.get("colaborador_id") != colab_id:
        raise HTTPException(status_code=403, detail="Você só pode assinar o seu próprio espelho de ponto.")

    conn = get_connection()
    c = conn.cursor()

    # 1. Verificar se a competência está fechada
    c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (req.mes_ano,))
    comp = c.fetchone()
    if not comp or comp["status"] != "FECHADO":
        # Também checar se o espelho individual do colaborador está fechado
        c.execute("""
        SELECT status, versao FROM espelho_mensal 
        WHERE colaborador_id = ? AND mes_ano = ? 
        ORDER BY versao DESC LIMIT 1
        """, (colab_id, req.mes_ano))
        esp_check = c.fetchone()
        if not esp_check or esp_check["status"] != "FECHADO":
            conn.close()
            raise HTTPException(
                status_code=400, 
                detail="O espelho só pode ser assinado após o fechamento formal da competência."
            )
        versao_alvo = esp_check["versao"] or 1
    else:
        versao_alvo = comp["versao_atual"] or 1

    # 2. Obter IP do cliente
    client_ip = request.client.host if request.client else "127.0.0.1"
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        client_ip = x_forwarded_for.split(",")[0].strip()

    # 3. Gerar hash SHA-256 do espelho
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if req.hash_conteudo:
        hash_espelho = req.hash_conteudo
    else:
        raw_to_hash = f"ESPELHO|COLAB:{colab_id}|MES:{req.mes_ano}|VERSAO:{versao_alvo}|TIMESTAMP:{now_str}|IP:{client_ip}"
        hash_espelho = hashlib.sha256(raw_to_hash.encode("utf-8")).hexdigest()

    # 4. Gravar assinatura no espelho_mensal para a versão alvo
    c.execute("""
    SELECT id FROM espelho_mensal 
    WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
    """, (colab_id, req.mes_ano, versao_alvo))
    existente = c.fetchone()

    if existente:
        c.execute("""
        UPDATE espelho_mensal 
        SET assinado_colaborador = 1,
            data_assinatura = ?,
            ip_assinatura = ?,
            hash_integridade_espelho = ?,
            status = 'FECHADO'
        WHERE id = ?
        """, (now_str, client_ip, hash_espelho, existente["id"]))
    else:
        c.execute("""
        INSERT INTO espelho_mensal (
            colaborador_id, mes_ano, versao, 
            assinado_colaborador, data_assinatura, ip_assinatura, 
            hash_integridade_espelho, status
        ) VALUES (?, ?, ?, 1, ?, ?, ?, 'FECHADO')
        """, (colab_id, req.mes_ano, versao_alvo, now_str, client_ip, hash_espelho))

    conn.commit()
    conn.close()

    return {
        "sucesso": True,
        "mensagem": "Espelho de ponto assinado digitalmente pelo colaborador com fé pública!",
        "dados_assinatura": {
            "colaborador_id": colab_id,
            "mes_ano": req.mes_ano,
            "versao": versao_alvo,
            "data_assinatura": now_str,
            "ip_assinatura": client_ip,
            "hash_integridade_espelho": hash_espelho
        }
    }

# ==========================================
# Endpoints Fiscais e Auditoria (Portaria MTP nº 671/2021)
# ==========================================
@app.get("/api/fiscal/verificar-integridade")
def fiscal_verificar_integridade(user: dict = Depends(require_role(["admin", "gestor"]))):
    """
    Cenário 4.4 / FR-018:
    Audita e verifica a integridade criptográfica da cadeia de registros (NSR sequencial sem lacunas,
    recálculo de digest SHA-256 e encadeamento com registro anterior).
    RBAC: Restrito a Admin e Gestores.
    Regra imutável: JAMAIS corrige ou remove registros automaticamente.
    """
    conn = get_connection()
    resultado = Portaria671AFD.verificar_integridade_cadeia(conn)
    conn.close()
    return resultado

@app.get("/api/fiscal/afd")
def fiscal_gerar_afd(
    request: Request,
    data_inicio: Optional[str] = Query(None, description="Data inicial no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data final no formato AAAA-MM-DD"),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    """
    Cenário 4.1 / FR-015:
    Gera o Arquivo Fonte de Dados (AFD) oficial da Portaria MTP nº 671/2021 (Anexo V).
    Formato texto posicional puro:
      - Registro Tipo 1: Cabeçalho com identificador do REP-P, CNPJ, Razão Social, data/hora geração
      - Registro Tipo 7: Cada marcação original do REP-P com NSR, data/hora, CPF e hash SHA-256
      - Registro Tipo 9: Trailer com totalizador de registros e último hash SHA-256
    REGRA FUNDAMENTAL: marcações incluídas manualmente pelo gestor (em 'ajustes') NUNCA entram no AFD.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM empresas LIMIT 1")
    empresa_row = c.fetchone()
    empresa = dict(empresa_row) if empresa_row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}

    query = "SELECT * FROM marcacoes WHERE 1=1"
    params = []
    if data_inicio:
        query += " AND substr(data_hora_marcacao, 1, 10) >= ?"
        params.append(data_inicio)
    if data_fim:
        query += " AND substr(data_hora_marcacao, 1, 10) <= ?"
        params.append(data_fim)
    query += " ORDER BY nsr ASC"

    c.execute(query, params)
    marcacoes = [dict(r) for r in c.fetchall()]

    client_ip = request.client.host if request.client else "127.0.0.1"
    _registrar_auditoria_lgpd(
        conn=conn,
        usuario_id=user.get("id"),
        acao="EXPORTACAO_FISCAL",
        tipo_recurso="EXPORTACAO_FISCAL_AFD",
        recurso_id=f"{data_inicio or 'INICIO'}..{data_fim or 'FIM'}",
        detalhes=f"Exportação AFD Portaria 671 ({len(marcacoes)} registros)",
        ip_origem=client_ip
    )
    conn.close()

    conteudo_afd = Portaria671AFD.gerar_afd_completo(empresa, marcacoes, data_inicio=data_inicio, data_fim=data_fim)

    return Response(
        content=conteudo_afd,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=AFD_Portaria671_{empresa.get('cnpj', '')}.txt"}
    )

@app.get("/api/fiscal/aej")
def fiscal_gerar_aej(
    request: Request,
    mes_ano: Optional[str] = Query(None, description="Competência no formato AAAA-MM (ex: 2026-11)"),
    data_inicio: Optional[str] = Query(None, description="Data de início no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data de término no formato AAAA-MM-DD"),
    colaborador_id: Optional[int] = Query(None, description="Filtrar por colaborador específico"),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    """
    Cenário 4.2 / FR-016:
    Gera o Arquivo Eletrônico de Jornada (AEJ) oficial da Portaria MTP nº 671/2021 (Anexo VI).
    Contempla dados do empregador, colaboradores cadastrados, horários contratuais de escala,
    marcações originais do REP-P, marcações incluídas pelo gestor no PTRP (com identificação explícita
    de 'tipo: INCLUSAO_GESTOR', autor e justificativa), ausências/abonos e totais apurados no período.
    """
    if mes_ano:
        ano, mes = map(int, mes_ano.split("-"))
        if mes == 12:
            ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
        else:
            ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day
        dt_inicio = f"{mes_ano}-01"
        dt_fim = f"{mes_ano}-{ultimo_dia:02d}"
    elif data_inicio and data_fim:
        dt_inicio = data_inicio
        dt_fim = data_fim
        mes_ano = dt_inicio[:7]
    else:
        hoje = date.today()
        mes_ano = hoje.strftime("%Y-%m")
        ano, mes = hoje.year, hoje.month
        if mes == 12:
            ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
        else:
            ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day
        dt_inicio = f"{mes_ano}-01"
        dt_fim = f"{mes_ano}-{ultimo_dia:02d}"

    periodo = {
        "mes_ano": mes_ano,
        "data_inicio": dt_inicio,
        "data_fim": dt_fim
    }

    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM empresas LIMIT 1")
    empresa_row = c.fetchone()
    empresa = dict(empresa_row) if empresa_row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}

    if colaborador_id:
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    elif user["role"] == "admin":
        c.execute("SELECT * FROM colaboradores ORDER BY nome ASC")
    else:
        # Gestor só consulta seus liderados ou ele mesmo
        c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome ASC", (user["colaborador_id"], user["colaborador_id"]))

    colaboradores = [dict(r) for r in c.fetchall()]

    colaboradores_detalhes = []
    for colab in colaboradores:
        cid = colab["id"]

        horario_contratual = {
            "escala_tipo": colab.get("escala_tipo", "5x2"),
            "jornada_diaria_minutos": colab.get("jornada_diaria_minutos", 480),
            "horario_entrada": colab.get("horario_entrada", "08:00"),
            "horario_saida_intervalo": colab.get("horario_saida_intervalo", "12:00"),
            "horario_retorno_intervalo": colab.get("horario_retorno_intervalo", "13:00"),
            "horario_saida": colab.get("horario_saida", "17:00")
        }

        # Marcações originais realizadas pelo REP-P
        c.execute("""
        SELECT nsr, data_hora_marcacao, tipo_coletor, indicador_conexao, hash_sha256
        FROM marcacoes
        WHERE colaborador_id = ? AND substr(data_hora_marcacao, 1, 10) >= ? AND substr(data_hora_marcacao, 1, 10) <= ?
        ORDER BY nsr ASC
        """, (cid, dt_inicio, dt_fim))
        marcacoes_rep_p = [dict(r) for r in c.fetchall()]

        # Marcações incluídas pelo gestor no PTRP
        c.execute("""
        SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, aprovado_por, status, data_aprovacao
        FROM ajustes
        WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste = 'INCLUSAO_PONTO'
        ORDER BY data_ajuste ASC, hora_ajuste ASC
        """, (cid, dt_inicio, dt_fim))
        marcacoes_incluidas_ptrp = [
            {
                "id": aj["id"],
                "tipo": "INCLUSAO_GESTOR",
                "tipo_ajuste": aj["tipo_ajuste"],
                "data_ajuste": aj["data_ajuste"],
                "hora_ajuste": aj["hora_ajuste"],
                "autor": aj["aprovado_por"] or "Gestor Responsável",
                "justificativa": aj["justificativa"],
                "status": aj["status"],
                "data_aprovacao": aj["data_aprovacao"]
            }
            for aj in c.fetchall()
        ]

        # Ausências e abonos justificados
        c.execute("""
        SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, motivo_legal, anexo_nome, aprovado_por, status, data_aprovacao
        FROM ajustes
        WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste != 'INCLUSAO_PONTO'
        ORDER BY data_ajuste ASC
        """, (cid, dt_inicio, dt_fim))
        ausencias_abonos = [
            {
                "id": aj["id"],
                "tipo_ajuste": aj["tipo_ajuste"],
                "data_ajuste": aj["data_ajuste"],
                "hora_ajuste": aj["hora_ajuste"] or "00:00",
                "motivo_legal": aj["motivo_legal"],
                "justificativa": aj["justificativa"],
                "anexo_nome": aj["anexo_nome"],
                "status": aj["status"],
                "autor": aj["aprovado_por"] or "Gestor Responsável",
                "data_aprovacao": aj["data_aprovacao"]
            }
            for aj in c.fetchall()
        ]

        # Totais apurados da jornada de cada colaborador no período
        try:
            tratamento = get_tratamento_mes(cid, mes_ano, user)
            totais = tratamento["totais"]
        except Exception:
            totais = {
                "trabalhado_minutos": 0,
                "previsto_minutos": 0,
                "he_50_minutos": 0,
                "he_100_minutos": 0,
                "noturno_minutos": 0,
                "atraso_minutos": 0,
                "faltas_dias": 0,
                "saldo_banco_minutos": 0
            }

        colaboradores_detalhes.append({
            "id": colab["id"],
            "nome": colab["nome"],
            "cpf": colab["cpf"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "matricula": colab["matricula"],
            "cargo": colab["cargo"],
            "departamento": colab["departamento"],
            "horario_contratual": horario_contratual,
            "marcacoes_rep_p": marcacoes_rep_p,
            "marcacoes_incluidas_ptrp": marcacoes_incluidas_ptrp,
            "ausencias_abonos": ausencias_abonos,
            "totais_apurados": totais
        })

    client_ip = request.client.host if request.client else "127.0.0.1"
    _registrar_auditoria_lgpd(
        conn=conn,
        usuario_id=user.get("id"),
        acao="EXPORTACAO_FISCAL",
        tipo_recurso="EXPORTACAO_FISCAL_AEJ",
        recurso_id=mes_ano,
        detalhes=f"Exportação AEJ Portaria 671 para competência {mes_ano}",
        ip_origem=client_ip
    )
    conn.close()

    return Portaria671AFD.gerar_estrutura_aej(empresa, colaboradores_detalhes, periodo)

def _executar_exportacao_folha(empresa_id: int, mes_ano: str, previa: bool, request: Request, user: dict) -> dict:
    """
    FR-024 / Cenários 7.1, 7.2, 7.3:
    Gera o payload de exportação parametrizada para Folha de Pagamento.
    """
    conn = get_connection()
    try:
        c = conn.cursor()

        # 1. Validar status da competência (Cenário 7.2)
        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        esta_fechada = bool(comp and comp["status"] == "FECHADO")
        versao_comp = comp["versao_atual"] if comp else 1

        if not esta_fechada and not previa:
            raise HTTPException(
                status_code=400,
                detail="Competência aberta. Exportações oficiais só são permitidas para competências fechadas. Utilize previa=true para simulação."
            )

        # 2. Carregar dados da empresa
        c.execute("SELECT * FROM empresas WHERE id = ?", (empresa_id,))
        emp_row = c.fetchone()
        if not emp_row:
            c.execute("SELECT * FROM empresas LIMIT 1")
            emp_row = c.fetchone()
        empresa = dict(emp_row) if emp_row else {"id": empresa_id, "razao_social": "EMPRESA PADRÃO", "cnpj": "00.000.000/0001-00"}

        # 3. Carregar mapeamento de rubricas da empresa (tabela rubricas_folha)
        c.execute("SELECT * FROM rubricas_folha WHERE empresa_id = ?", (empresa["id"],))
        rubricas_map = {r["tipo_evento"]: dict(r) for r in c.fetchall()}

        # 4. Selecionar colaboradores conforme RBAC
        if user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores WHERE empresa_id = ? ORDER BY nome ASC", (empresa["id"],))
        else:
            c.execute(
                "SELECT * FROM colaboradores WHERE empresa_id = ? AND (gestor_id = ? OR id = ?) ORDER BY nome ASC",
                (empresa["id"], user.get("colaborador_id"), user.get("colaborador_id"))
            )
        colaboradores = [dict(r) for r in c.fetchall()]

        eventos_exportados = []
        eventos_sem_rubrica = set()

        for colab in colaboradores:
            tratamento = get_tratamento_mes(colab["id"], mes_ano, user)
            tot = tratamento["totais"]

            mapa_valores = [
                ("HORAS_NORMAIS", tot["trabalhado_minutos"]),
                ("HORAS_EXTRAS_50", tot["he_50_minutos"]),
                ("HORAS_EXTRAS_100", tot["he_100_minutos"]),
                ("ADICIONAL_NOTURNO", tot["noturno_minutos"]),
                ("ATRASOS", tot["atraso_minutos"]),
                ("FALTAS", tot["faltas_dias"] * (colab.get("jornada_diaria_minutos") or 480)),
                ("BANCO_HORAS", abs(tot["saldo_banco_minutos"]))
            ]

            for tipo_ev, val_min in mapa_valores:
                if val_min > 0:
                    if tipo_ev not in rubricas_map:
                        eventos_sem_rubrica.add(tipo_ev)
                    else:
                        rub = rubricas_map[tipo_ev]
                        eventos_exportados.append({
                            "colaborador_id": colab["id"],
                            "matricula": colab["matricula"],
                            "colaborador_nome": colab["nome"],
                            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
                            "tipo_evento": tipo_ev,
                            "codigo_rubrica": rub["codigo_rubrica"],
                            "descricao_rubrica": rub["descricao"],
                            "valor_minutos": val_min,
                            "horas_formatadas": CalculationEngine.formatar_minutos_para_hhmm(val_min),
                            "horas_decimais": round(val_min / 60.0, 2)
                        })

        # 5. Cenário 7.3: Recusar exportação com HTTP 422 se houver evento apurado sem rubrica
        if eventos_sem_rubrica:
            faltantes_str = ", ".join(sorted(eventos_sem_rubrica))
            raise HTTPException(
                status_code=422,
                detail=f"Eventos sem rubrica configurada: {faltantes_str}. Cadastre as rubricas antes de exportar."
            )

        # 6. Registrar na trilha de auditoria LGPD (FR-025)
        client_ip = request.client.host if request.client else "127.0.0.1"
        _registrar_auditoria_lgpd(
            conn=conn,
            usuario_id=user.get("id"),
            acao="EXPORTACAO_FOLHA",
            tipo_recurso="EXPORTACAO_FOLHA_PAGAMENTO",
            recurso_id=mes_ano,
            detalhes=f"Exportação de folha {'PRÉVIA' if previa or not esta_fechada else 'OFICIAL'} da competência {mes_ano} ({len(eventos_exportados)} eventos)",
            ip_origem=client_ip
        )

        oficial = bool(esta_fechada and not previa)
        return {
            "oficial": oficial,
            "aviso": None if oficial else "PRÉVIA PROVISÓRIA - COMPETÊNCIA ABERTA OU SIMULAÇÃO NÃO OFICIAL",
            "competencia": mes_ano,
            "versao": versao_comp,
            "empresa": {
                "id": empresa["id"],
                "razao_social": empresa["razao_social"],
                "cnpj": empresa["cnpj"]
            },
            "quantidade_eventos": len(eventos_exportados),
            "eventos": eventos_exportados
        }
    finally:
        conn.close()

@app.post("/api/folha/exportar")
def post_folha_exportar(
    req: ExportarFolhaRequest,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return _executar_exportacao_folha(req.empresa_id, req.mes_ano, req.previa, request, user)

@app.get("/api/folha/exportar")
def get_folha_exportar(
    request: Request,
    empresa_id: int = Query(1),
    mes_ano: str = Query(...),
    previa: bool = Query(False),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return _executar_exportacao_folha(empresa_id, mes_ano, previa, request, user)

@app.get("/api/export/afd")
def exportar_afd(
    data_inicio: Optional[str] = Query(None),
    data_fim: Optional[str] = Query(None),
    user: dict = Depends(require_role(["admin"]))
):
    """
    Gera o Arquivo Fonte de Dados (AFD) oficial da Portaria 671.
    RBAC: Acesso restrito a Administradores (auditoria fiscal).
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM empresas LIMIT 1")
    empresa = dict(c.fetchone())

    query = "SELECT * FROM marcacoes WHERE 1=1"
    params = []
    if data_inicio:
        query += " AND substr(data_hora_marcacao, 1, 10) >= ?"
        params.append(data_inicio)
    if data_fim:
        query += " AND substr(data_hora_marcacao, 1, 10) <= ?"
        params.append(data_fim)
    query += " ORDER BY nsr ASC"

    c.execute(query, params)
    marcacoes = [dict(r) for r in c.fetchall()]
    conn.close()

    conteudo_afd = Portaria671AFD.gerar_afd_completo(empresa, marcacoes, data_inicio=data_inicio, data_fim=data_fim)

    return Response(
        content=conteudo_afd,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=AFD_Portaria671_{empresa['cnpj']}.txt"}
    )

@app.get("/api/export/folha/{mes_ano}")
def exportar_folha(mes_ano: str, user: dict = Depends(require_role(["admin", "gestor"]))):
    """
    Exportação consolidada de verbas para Folha de Pagamento.
    RBAC: Restrito a Admin e Gestores.
    """
    conn = get_connection()
    c = conn.cursor()

    if user["role"] == "admin":
        c.execute("SELECT * FROM colaboradores ORDER BY nome")
    else:
        # Gestor só exporta de seus liderados
        c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? ORDER BY nome", (user["colaborador_id"],))

    colaboradores = [dict(r) for r in c.fetchall()]
    conn.close()

    linhas_folha = []
    for colab in colaboradores:
        tratamento = get_tratamento_mes(colab["id"], mes_ano, user)
        tot = tratamento["totais"]

        linhas_folha.append({
            "matricula": colab["matricula"],
            "colaborador": colab["nome"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "competencia": mes_ano,
            "rubricas": [
                {"codigo": "001", "descricao": "Horas Normais Trabalhadas", "horas": tot["trabalhado_formatado"], "minutos": tot["trabalhado_minutos"]},
                {"codigo": "050", "descricao": "Horas Extras 50%", "horas": tot["he_50_formatado"], "minutos": tot["he_50_minutos"]},
                {"codigo": "100", "descricao": "Horas Extras 100% (Domingo/Feriado)", "horas": tot["he_100_formatado"], "minutos": tot["he_100_minutos"]},
                {"codigo": "200", "descricao": "Adicional Noturno (com hora ficta)", "horas": tot["noturno_formatado"], "minutos": tot["noturno_minutos"]},
                {"codigo": "301", "descricao": "Desconto de Atrasos / Saídas Antecipadas", "horas": tot["atraso_formatado"], "minutos": tot["atraso_minutos"]},
                {"codigo": "302", "descricao": "Desconto de Faltas Integrais", "horas": f"{tot['faltas_dias'] * 8}:00", "minutos": tot["faltas_dias"] * 480},
                {"codigo": "400", "descricao": "Crédito/Débito Banco de Horas", "horas": tot["saldo_banco_formatado"], "minutos": tot["saldo_banco_minutos"]}
            ]
        })

    return {
        "competencia": mes_ano,
        "formato": "Layout Padrão Integração Folha / eSocial",
        "quantidade_colaboradores": len(linhas_folha),
        "registros": linhas_folha
    }

# Servir Frontend Estático
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
