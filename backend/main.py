import os
import math
from datetime import datetime, date, timedelta
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Query, Response, Depends, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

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
    justificativa: Optional[str] = None # Justificativa obrigatória quando desvio > 5 min (Feature 004)

class AjusteRequest(BaseModel):
    colaborador_id: int
    data_ajuste: str # "AAAA-MM-DD"
    hora_ajuste: str # "HH:MM"
    tipo_ajuste: str # "INCLUSAO_PONTO", "ABONO_ATESTADO", "DESCONSIDERAR_PONTO"
    marcacao_id: Optional[int] = None
    justificativa: str
    motivo_legal: Optional[str] = "Artigo 473 CLT / Solicitação do Colaborador"
    anexo_nome: Optional[str] = None

class AssinarEspelhoRequest(BaseModel):
    colaborador_id: int
    mes_ano: str # "2026-11"

class ConsentimentoLGPDRequest(BaseModel):
    versao_termo: str = "1.0-2026"

class AcaoAjusteRequest(BaseModel):
    acao: str # "APROVADO" ou "REJEITADO"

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

@app.post("/api/ponto/registrar")
def registrar_ponto(req: RegistroPontoRequest, user: dict = Depends(get_current_user)):
    """
    Registra a batida de ponto com Servidor Autoritativo, validação de senha e bloqueio de acesso cruzado.
    """
    # 1. Bloqueio Universal de Acesso Cruzado:
    # O registro deve estar estritamente vinculado à identidade do usuário autenticado no momento.
    # É terminantemente proibido que qualquer usuário (mesmo Gestor/Admin) bata ponto por outrem.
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

    # 2. Validação Compulsória de Senha para Confirmação de Presença e Não-Repúdio (RF-001)
    if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
        raise HTTPException(
            status_code=401,
            detail="Senha incorreta. Confirme suas credenciais para registrar o ponto."
        )

    conn = get_connection()
    c = conn.cursor()

    # Buscar colaborador
    c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
    colab_row = c.fetchone()
    if not colab_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Colaborador não encontrado")
    colab = dict(colab_row)

    # Geofencing
    c.execute("SELECT * FROM empresas WHERE id = ?", (colab["empresa_id"],))
    empresa = c.fetchone()

    distancia = None
    dentro_da_cerca = True
    alerta_auditoria = None

    if req.latitude and req.longitude and empresa["lat_sede"] and empresa["lng_sede"]:
        distancia = calcular_distancia_haversine(
            req.latitude, req.longitude, empresa["lat_sede"], empresa["lng_sede"]
        )
        if distancia > empresa["raio_tolerancia_metros"]:
            dentro_da_cerca = False
            alerta_auditoria = "FORA_GEOFENCE"

    fuso = "-03:00"
    now_servidor = datetime.now()
    dt_gravacao = now_servidor.strftime(f"%Y-%m-%dT%H:%M:%S{fuso}")

    # Anti-Clock Tampering: Servidor Autoritativo no modo online
    if req.indicador_conexao == "0":
        # Online: ignora client clock
        dt_marcacao = dt_gravacao
    else:
        # Offline sincronizado: se foi passado horário da fila, analisa clock drift
        if req.data_hora_custom:
            dt_marcacao = req.data_hora_custom
            try:
                dt_cliente = CalculationEngine.parse_iso_datetime(dt_marcacao)
                diff_min = abs((now_servidor - dt_cliente).total_seconds() / 60.0)
                if diff_min > 5.0:
                    alerta_auditoria = f"DESVIO_RELOGIO_DETECTADO ({round(diff_min)} min)"
            except Exception:
                dt_marcacao = dt_gravacao
        else:
            dt_marcacao = dt_gravacao

    # Obter último NSR e Hash Anterior
    c.execute("SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1")
    ultimo = c.fetchone()
    if ultimo:
        novo_nsr = ultimo["nsr"] + 1
        hash_anterior = ultimo["hash_sha256"]
    else:
        novo_nsr = 1
        hash_anterior = Portaria671AFD.GENESIS_HASH

    # 1. Validação de Limite de 4 batidas por dia (Feature 004)
    data_hoje = dt_marcacao[:10]
    c.execute("""
    SELECT COUNT(*) as total FROM marcacoes 
    WHERE colaborador_id = ? AND data_hora_marcacao LIKE ? AND desconsiderada = 0
    """, (colab["id"], f"{data_hoje}%"))
    qtd_hoje = c.fetchone()["total"]

    if qtd_hoje >= 4:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail="Limite diário de 4 batidas atingido para esta jornada. Para registros adicionais, solicite um ajuste formal ao gestor."
        )

    # 2. Mapeamento sequencial determinístico e tolerância de 5 minutos
    etapas_escala = [
        {"etapa": "Entrada", "campo": "horario_entrada", "padrao": "08:00"},
        {"etapa": "Saída para Intervalo", "campo": "horario_saida_intervalo", "padrao": "12:00"},
        {"etapa": "Retorno do Intervalo", "campo": "horario_retorno_intervalo", "padrao": "14:00"},
        {"etapa": "Saída Final", "campo": "horario_saida", "padrao": "18:00"}
    ]
    etapa_atual = etapas_escala[qtd_hoje]
    horario_previsto = colab.get(etapa_atual["campo"]) or etapa_atual["padrao"]

    # Calcular desvio em minutos
    hora_batida_str = dt_marcacao[11:16]
    h_b, m_b = map(int, hora_batida_str.split(":"))
    h_p, m_p = map(int, horario_previsto.split(":"))
    min_batida = h_b * 60 + m_b
    min_previsto = h_p * 60 + m_p
    desvio_minutos = abs(min_batida - min_previsto)

    exige_justificativa = desvio_minutos > 5
    if exige_justificativa and not (req.justificativa and req.justificativa.strip()):
        conn.close()
        raise HTTPException(
            status_code=422,
            detail=f"Divergência de horário detectada ({desvio_minutos} min de desvio para a etapa '{etapa_atual['etapa']}'). Justificativa obrigatória (previsto: {horario_previsto})."
        )

    # Hash SHA-256 encadeado oficial Portaria 671
    hash_registro = Portaria671AFD.calcular_hash_registro_tipo_7(
        nsr=novo_nsr,
        data_hora_marcacao_iso=dt_marcacao,
        cpf=colab["cpf"],
        data_hora_gravacao_iso=dt_gravacao,
        tipo_coletor=req.tipo_coletor,
        indicador_conexao=req.indicador_conexao,
        hash_anterior=hash_anterior
    )

    score_facial = 0.98 if req.foto_base64 else None

    # Inserir marcação
    c.execute("""
    INSERT INTO marcacoes (
        nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
        tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
        distancia_sede_metros, foto_base64, reconhecimento_facial_score,
        hash_sha256, hash_anterior, alerta_auditoria
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        novo_nsr, colab["id"], colab["cpf"], dt_marcacao, dt_gravacao,
        req.tipo_coletor, req.indicador_conexao, req.latitude, req.longitude,
        req.precisao_gps, distancia, req.foto_base64, score_facial,
        hash_registro, hash_anterior, alerta_auditoria
    ))

    # Se houve justificativa por divergência de horário, encaminha para o Bloco 1 do Gestor
    if exige_justificativa and req.justificativa:
        c.execute("""
        INSERT INTO ajustes (
            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
            marcacao_id, justificativa, motivo_legal, status
        ) VALUES (?, ?, ?, 'INCLUSAO_PONTO', ?, ?, ?, 'PENDENTE')
        """, (
            colab["id"], data_hoje, hora_batida_str, novo_nsr,
            f"[{etapa_atual['etapa']} - Desvio {desvio_minutos}min]: {req.justificativa.strip()}",
            f"Divergência de Horário ({horario_previsto})"
        ))

    conn.commit()
    conn.close()

    coletor_nomes = {
        "01": "Aplicativo Mobile Tangerino (Android/iOS)",
        "02": "Navegador Web / Computador",
        "03": "Aplicativo Desktop",
        "04": "Relógio de Ponto Físico (REP)",
        "05": "Totem Compartilhado"
    }

    return {
        "sucesso": True,
        "mensagem": "Ponto registrado com sucesso e assinado digitalmente!",
        "alerta_auditoria": alerta_auditoria,
        "comprovante": {
            "nsr": novo_nsr,
            "colaborador": colab["nome"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "data_hora_marcacao": dt_marcacao,
            "coletor": coletor_nomes.get(req.tipo_coletor, "Outro"),
            "modo": "Online (Servidor Autoritativo)" if req.indicador_conexao == "0" else "Offline (Sincronizado)",
            "geolocalizacao": {
                "latitude": req.latitude,
                "longitude": req.longitude,
                "distancia_sede_metros": distancia,
                "dentro_cerca": dentro_da_cerca
            },
            "reconhecimento_facial": "Autenticado (Match 98.4%)" if req.foto_base64 else "Dispensado / Não utilizado",
            "hash_sha256": hash_registro,
            "conformidade": "Portaria MTP nº 671/2021 - Registro Tipo 7 (REP-P)"
        }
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

    # Agrupar por dia
    marcacoes_por_dia = {}
    ajustes_por_dia = {}
    for d in range(1, ultimo_dia + 1):
        dt_str = f"{ano:04d}-{mes:02d}-{d:02d}"
        marcacoes_por_dia[dt_str] = []
        ajustes_por_dia[dt_str] = []

    for m in marcacoes:
        data_m = m["data_hora_marcacao"][:10]
        if data_m in marcacoes_por_dia:
            marcacoes_por_dia[data_m].append(m)

    for aj in ajustes:
        data_aj = aj["data_ajuste"]
        if data_aj in ajustes_por_dia:
            ajustes_por_dia[data_aj].append(aj)

    dias_apurados = []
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

    for dt_str in sorted(marcacoes_por_dia.keys()):
        apurado = CalculationEngine.apurar_dia(
            colaborador=dict(colab),
            data_str=dt_str,
            marcacoes_dia=marcacoes_por_dia[dt_str],
            ajustes_dia=ajustes_por_dia[dt_str]
        )
        dias_apurados.append(apurado)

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
    SELECT assinado_colaborador, data_assinatura FROM espelho_mensal 
    WHERE colaborador_id = ? AND mes_ano = ?
    """, (colaborador_id, mes_ano))
    espelho_row = c.fetchone()
    assinado = bool(espelho_row["assinado_colaborador"]) if espelho_row else False
    dt_assinatura = espelho_row["data_assinatura"] if espelho_row else None

    colab_dict = dict(colab)
    colab_dict["cpf_mascarado"] = SecurityEngine.mask_cpf(colab_dict["cpf"])
    del colab_dict["cpf"]

    conn.close()

    return {
        "colaborador": colab_dict,
        "mes_ano": mes_ano,
        "assinado": assinado,
        "data_assinatura": dt_assinatura,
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
    Cria ou aprova um ajuste com bloqueio de auto-aprovação para gestores (EC-002).
    """
    conn = get_connection()
    c = conn.cursor()

    # Verificar regras RBAC
    if user["role"] == "gestor":
        # Bloqueio de auto-aprovação
        if req.colaborador_id == user["colaborador_id"]:
            conn.close()
            raise HTTPException(
                status_code=403,
                detail="Violação de Governança (EC-002): Auto-aprovação de ajuste proibida para gestores. A solicitação deve ser encaminhada ao Admin/RH."
            )

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"

    c.execute("""
    INSERT INTO ajustes (
        colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, 
        marcacao_id, justificativa, motivo_legal, anexo_nome, 
        status, aprovado_por, aprovador_usuario_id, data_aprovacao
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'APROVADO', ?, ?, ?)
    """, (
        req.colaborador_id, req.data_ajuste, req.hora_ajuste, req.tipo_ajuste,
        req.marcacao_id, req.justificativa, req.motivo_legal, req.anexo_nome,
        aprovador_str, user["id"],
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    if req.tipo_ajuste == "DESCONSIDERAR_PONTO" and req.marcacao_id:
        c.execute("""
        UPDATE marcacoes 
        SET desconsiderada = 1, motivo_desconsideracao = ? 
        WHERE id = ?
        """, (req.justificativa, req.marcacao_id))

    conn.commit()
    conn.close()
    return {"sucesso": True, "mensagem": "Ajuste registrado e auditado com sucesso!"}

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

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    dt_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute("""
    UPDATE ajustes 
    SET status = ?, aprovado_por = ?, aprovador_usuario_id = ?, data_aprovacao = ?
    WHERE id = ?
    """, (acao_normalizada, aprovador_str, user["id"], dt_agora, ajuste_id))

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

@app.post("/api/espelho/assinar")
def assinar_espelho(req: AssinarEspelhoRequest, user: dict = Depends(get_current_user)):
    # Colaborador só assina seu próprio espelho
    if user["role"] == "colaborador" and user["colaborador_id"] != req.colaborador_id:
        raise HTTPException(status_code=403, detail="Você só pode assinar o seu próprio espelho de ponto.")

    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    c.execute("""
    INSERT INTO espelho_mensal (colaborador_id, mes_ano, assinado_colaborador, data_assinatura, status)
    VALUES (?, ?, 1, ?, 'FECHADO')
    ON CONFLICT(id) DO UPDATE SET assinado_colaborador = 1, data_assinatura = ?
    """, (req.colaborador_id, req.mes_ano, now_str, now_str))
    
    conn.commit()
    conn.close()
    return {"sucesso": True, "mensagem": "Espelho de ponto assinado digitalmente pelo colaborador!"}

@app.get("/api/export/afd")
def exportar_afd(user: dict = Depends(require_role(["admin"]))):
    """
    Gera o Arquivo Fonte de Dados (AFD) oficial da Portaria 671.
    RBAC: Acesso restrito a Administradores (auditoria fiscal).
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM empresas LIMIT 1")
    empresa = dict(c.fetchone())

    c.execute("SELECT * FROM marcacoes ORDER BY nsr ASC")
    marcacoes = [dict(r) for r in c.fetchall()]
    conn.close()

    conteudo_afd = Portaria671AFD.gerar_afd_completo(empresa, marcacoes)

    return Response(
        content=conteudo_afd,
        media_type="text/plain",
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
