from datetime import datetime
from typing import Optional, List
from fastapi import HTTPException, Depends, Request, Response, Header
from pydantic import BaseModel

from ..database import get_connection
from ..security import SecurityEngine, RateLimiter, ACCESS_TOKEN_EXPIRE_MINUTES


# ==========================================
# Contratos de Entrada — Domínio 5 (Identidade & LGPD)
# ==========================================
class LoginRequest(BaseModel):
    email: str
    senha: str


class ConsentimentoLGPDRequest(BaseModel):
    versao_termo: str = "1.0-2026"


# ==========================================
# Dependências de Autenticação e RBAC Estrito (H1 Cenário 1.5)
# ==========================================
def get_current_user(request: Request, authorization: Optional[str] = Header(None)) -> dict:
    """
    H1 Cenário 1.5 (.specify/spec.md):
    Valida estritamente o token JWT de sessão.
    Recusa imediatamente com HTTP 401 se o token estiver ausente, inválido ou expirado.
    """
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Sessão ausente ou expirada. Realize login novamente para continuar."
        )

    try:
        payload = SecurityEngine.decode_token(token)
        sub_val = payload.get("sub")
        if not sub_val:
            raise HTTPException(status_code=401, detail="Token inválido: ausência de identificador.")
        user_id = int(sub_val)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token inválido ou expirado: {str(e)}")

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("""
        SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
        FROM usuarios u
        LEFT JOIN colaboradores c ON u.colaborador_id = c.id
        WHERE u.id = ? AND u.ativo = 1
        """, (user_id,))
        user = c.fetchone()
    finally:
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
# Serviços do Domínio 5 (Identidade, RBAC & Auditoria LGPD)
# ==========================================
def registrar_auditoria_lgpd(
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
    """, (
        usuario_id,
        acao,
        tipo_recurso,
        str(recurso_id) if recurso_id is not None else None,
        ip_origem,
        detalhes,
        now_str
    ))
    conn.commit()


def autenticar_usuario(req: LoginRequest, request: Request, response: Response) -> dict:
    client_ip = request.client.host if request.client else "127.0.0.1"
    identificador = f"{client_ip}:{req.email.lower().strip()}"

    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise HTTPException(
            status_code=429,
            detail=f"Muitas tentativas incorretas. Tente novamente em {restantes} segundos.",
            headers={"Retry-After": str(restantes)}
        )

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("""
        SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
        FROM usuarios u
        LEFT JOIN colaboradores c ON u.colaborador_id = c.id
        WHERE u.email = ? AND u.ativo = 1
        """, (req.email.lower().strip(),))
        user = c.fetchone()
    finally:
        conn.close()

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

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=7 * 24 * 3600,
        samesite="lax",
        secure=False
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


def salvar_consentimento_lgpd(req: ConsentimentoLGPDRequest, request: Request, user: dict) -> dict:
    conn = get_connection()
    try:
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
    finally:
        conn.close()

    return {
        "sucesso": True,
        "mensagem": "Consentimento LGPD registrado com sucesso!",
        "versao": req.versao_termo,
        "aceito_em": now_str
    }


def consultar_trilha_auditoria_lgpd() -> List[dict]:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM auditoria_lgpd ORDER BY id DESC")
        return [dict(r) for r in c.fetchall()]
    finally:
        conn.close()


def obter_status_sistema() -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) as total FROM marcacoes")
        tot_marcacoes = c.fetchone()["total"]
        c.execute("SELECT COUNT(*) as total FROM colaboradores")
        tot_colaboradores = c.fetchone()["total"]
        c.execute("SELECT COUNT(*) as total FROM ajustes WHERE status='PENDENTE'")
        tot_ajustes = c.fetchone()["total"]
    finally:
        conn.close()

    return {
        "status": "online",
        "padrao_legal": "Portaria MTP nº 671/2021 (REP-P e PTRP)",
        "seguranca": "RBAC Estrito & LGPD Compliance Ativos",
        "total_colaboradores": tot_colaboradores,
        "total_marcacoes": tot_marcacoes,
        "ajustes_pendentes": tot_ajustes
    }


def obter_empresa_padrao() -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM empresas LIMIT 1")
        row = c.fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def listar_colaboradores_por_rbac(user: dict) -> List[dict]:
    conn = get_connection()
    try:
        c = conn.cursor()
        if user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores ORDER BY nome")
        elif user["role"] == "gestor":
            c.execute(
                "SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome",
                (user["colaborador_id"], user["colaborador_id"])
            )
        else:
            c.execute("SELECT * FROM colaboradores WHERE id = ?", (user["colaborador_id"],))

        rows = []
        for r in c.fetchall():
            d = dict(r)
            d["cpf_mascarado"] = SecurityEngine.mask_cpf(d["cpf"])
            rows.append(d)
        return rows
    finally:
        conn.close()

