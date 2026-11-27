"""
Testes de Integração — Ciclo Completo de Sessão e Recuperação de Senha:
1. Cookie `refresh_token` com atributo `Secure` em `ENVIRONMENT=production`.
2. Rota `/api/auth/refresh` com validação de cookie, tipo de token e `token_version`.
3. Rota `/api/auth/logout` incrementando `token_version` no servidor (revogação real).
4. Fluxo completo de recuperação e redefinição de senha via token de uso único.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import logging
from urllib.parse import urlparse, parse_qs
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import init_db
from backend.routers.dependencies import _default_console_sender
from backend.security import RateLimiter, SecurityEngine


@pytest.fixture(autouse=True)
def clean_state():
    init_db()
    RateLimiter._attempts.clear()
    RateLimiter._lockouts.clear()
    _default_console_sender.sent_emails.clear()
    yield
    RateLimiter._attempts.clear()
    RateLimiter._lockouts.clear()
    _default_console_sender.sent_emails.clear()


@pytest.fixture
def client():
    return TestClient(app)


def _extract_reset_token_from_emails() -> str:
    assert _default_console_sender.sent_emails, "Nenhum e-mail de recuperação enviado."
    last_email = _default_console_sender.sent_emails[-1]
    link = last_email.get("dados_adicionais", {}).get("link_redefinicao")
    assert link, "Link de redefinição ausente no e-mail."
    parsed = urlparse(link)
    token_vals = parse_qs(parsed.query).get("token")
    assert token_vals and token_vals[0], "Token ausente na query string do link."
    return token_vals[0]


def _get_set_cookie_headers(response) -> list[str]:
    if hasattr(response.headers, "get_list"):
        return response.headers.get_list("set-cookie")
    val = response.headers.get("set-cookie")
    return [val] if val else []


def test_refresh_cookie_secure_flag_by_environment(client, monkeypatch):
    # Em desenvolvimento/teste, Secure não deve estar presente
    monkeypatch.setenv("ENVIRONMENT", "development")
    res_dev = client.post(
        "/api/auth/login",
        json={"email": "gestor@tangerino.com.br", "senha": "gestor123"},
    )
    assert res_dev.status_code == 200
    cookies_dev = _get_set_cookie_headers(res_dev)
    assert any("refresh_token=" in c for c in cookies_dev)
    refresh_cookie_dev = next(c for c in cookies_dev if "refresh_token=" in c)
    assert "HttpOnly" in refresh_cookie_dev
    assert "SameSite=lax" in refresh_cookie_dev
    assert "Path=/api/auth" in refresh_cookie_dev
    assert "; Secure" not in refresh_cookie_dev

    # Em produção, Secure deve estar ativo no login e no refresh (requer HTTPS para reenvio do cookie)
    monkeypatch.setenv("ENVIRONMENT", "production")
    https_client = TestClient(app, base_url="https://testserver")
    res_prod = https_client.post(
        "/api/auth/login",
        json={"email": "gestor@tangerino.com.br", "senha": "gestor123"},
    )
    assert res_prod.status_code == 200
    cookies_prod = _get_set_cookie_headers(res_prod)
    refresh_cookie_prod = next(c for c in cookies_prod if "refresh_token=" in c)
    assert "Secure" in refresh_cookie_prod

    res_refresh = https_client.post("/api/auth/refresh")
    assert res_refresh.status_code == 200
    cookies_refresh = _get_set_cookie_headers(res_refresh)
    refresh_cookie_rot = next(c for c in cookies_refresh if "refresh_token=" in c)
    assert "Secure" in refresh_cookie_rot


def test_refresh_token_lifecycle_and_token_type_enforcement(client):
    # Sem cookie -> 401
    res_no_cookie = client.post("/api/auth/refresh")
    assert res_no_cookie.status_code == 401

    # Login válido
    res_login = client.post(
        "/api/auth/login",
        json={"email": "gestor@tangerino.com.br", "senha": "gestor123"},
    )
    assert res_login.status_code == 200
    access_token = res_login.json()["access_token"]

    # Refresh válido retorna novo access_token funcional no /api/auth/me
    res_refresh = client.post("/api/auth/refresh")
    assert res_refresh.status_code == 200
    body_refresh = res_refresh.json()
    assert "access_token" in body_refresh
    assert body_refresh["usuario"]["email"] == "gestor@tangerino.com.br"
    new_access = body_refresh["access_token"]

    res_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert res_me.status_code == 200

    # Refresh token NÃO pode ser usado como Bearer token em /api/auth/me
    refresh_cookie_val = client.cookies.get("refresh_token")
    assert refresh_cookie_val
    res_refresh_as_bearer = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {refresh_cookie_val}"},
    )
    assert res_refresh_as_bearer.status_code == 401

    # Access token NÃO pode ser usado no cookie de refresh
    other_client = TestClient(app)
    other_client.cookies.set("refresh_token", access_token, path="/api/auth")
    res_access_as_refresh = other_client.post("/api/auth/refresh")
    assert res_access_as_refresh.status_code == 401

    # Refresh token expirado -> 401
    expired_refresh = SecurityEngine.create_refresh_token(
        {"sub": "2", "email": "gestor@tangerino.com.br", "role": "gestor", "tv": 1},
        expires_delta=timedelta(seconds=-5),
    )
    expired_client = TestClient(app)
    expired_client.cookies.set("refresh_token", expired_refresh, path="/api/auth")
    res_exp = expired_client.post("/api/auth/refresh")
    assert res_exp.status_code == 401


def test_logout_revokes_server_session_via_token_version(client):
    # Login -> token ativo
    res_login = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"},
    )
    assert res_login.status_code == 200
    old_access = res_login.json()["access_token"]
    old_refresh = client.cookies.get("refresh_token")
    assert old_refresh

    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 200
    )

    # Logout usando Authorization Bearer revoga o acesso atual no servidor
    res_logout = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {old_access}"},
    )
    assert res_logout.status_code == 200
    assert res_logout.json()["sucesso"] is True

    # Token antigo é rejeitado em /api/auth/me (401)
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )

    # Refresh antigo também é rejeitado (401)
    replay_client = TestClient(app)
    replay_client.cookies.set("refresh_token", old_refresh, path="/api/auth")
    assert replay_client.post("/api/auth/refresh").status_code == 401

    # Novo login gera nova sessão válida (token_version incrementada)
    res_relogin = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"},
    )
    assert res_relogin.status_code == 200
    new_access = res_relogin.json()["access_token"]

    # Replay de logout com o token antigo já revogado NÃO derruba a nova sessão válida
    stale_client = TestClient(app)
    res_stale_logout = stale_client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {old_access}"},
    )
    assert res_stale_logout.status_code == 200
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code
        == 200
    )

    # Logout apenas com cookie refresh_token (sem Bearer) também revoga a nova sessão
    res_cookie_logout = client.post("/api/auth/logout")
    assert res_cookie_logout.status_code == 200
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code
        == 401
    )

    # Logout sem credenciais continua idempotente (200)
    assert client.post("/api/auth/logout").status_code == 200


def test_password_recovery_and_reset_flow(client):
    email_alvo = "gestor@tangerino.com.br"

    # Anti-enumeração: respostas idênticas para e-mail existente e inexistente
    res_missing = client.post(
        "/api/auth/forgot-password",
        json={"email": "nao_existe_kairos@empresa.local"},
    )
    res_existing = client.post(
        "/api/auth/forgot-password",
        json={"email": email_alvo},
    )
    assert res_missing.status_code == 200
    assert res_existing.status_code == 200
    assert res_missing.json() == res_existing.json()
    assert "token" not in res_existing.json()

    token_1 = _extract_reset_token_from_emails()

    # Nova solicitação revoga o token anterior
    res_existing_2 = client.post(
        "/api/auth/forgot-password",
        json={"email": email_alvo},
    )
    assert res_existing_2.status_code == 200
    token_2 = _extract_reset_token_from_emails()
    assert token_2 != token_1

    res_val_old = client.get(f"/api/auth/reset-password/validate?token={token_1}")
    assert res_val_old.status_code == 400

    res_val_new = client.get(f"/api/auth/reset-password/validate?token={token_2}")
    assert res_val_new.status_code == 200
    assert res_val_new.json()["valido"] is True
    assert res_val_new.json()["email"] == email_alvo

    # Cria uma sessão ativa antes de redefinir a senha
    res_login_before = client.post(
        "/api/auth/login",
        json={"email": email_alvo, "senha": "gestor123"},
    )
    assert res_login_before.status_code == 200
    active_token_before = res_login_before.json()["access_token"]

    # Senha fraca é rejeitada (400)
    res_weak = client.post(
        "/api/auth/reset-password",
        json={"token": token_2, "senha": "fraca", "confirmacao_senha": "fraca"},
    )
    assert res_weak.status_code == 400

    # Senha forte redefine e revoga sessões anteriores
    nova_senha = "NovaSenhaSegura2026"
    res_reset = client.post(
        "/api/auth/reset-password",
        json={"token": token_2, "senha": nova_senha, "confirmacao_senha": nova_senha},
    )
    assert res_reset.status_code == 200
    assert res_reset.json()["sucesso"] is True

    # Sessão anterior foi revogada (401)
    assert (
        client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {active_token_before}"},
        ).status_code
        == 401
    )

    # Token de redefinição não pode ser reutilizado (400)
    assert client.get(f"/api/auth/reset-password/validate?token={token_2}").status_code == 400
    assert (
        client.post(
            "/api/auth/reset-password",
            json={"token": token_2, "senha": nova_senha, "confirmacao_senha": nova_senha},
        ).status_code
        == 400
    )

    # Login com senha antiga falha (401) e com senha nova funciona (200)
    assert (
        client.post(
            "/api/auth/login",
            json={"email": email_alvo, "senha": "gestor123"},
        ).status_code
        == 401
    )
    res_login_after = client.post(
        "/api/auth/login",
        json={"email": email_alvo, "senha": nova_senha},
    )
    assert res_login_after.status_code == 200

    # Restaura senha original para não afetar outros testes no mesmo processo
    from backend.repositories.sql_repositories import SqlIdentidadeRepository

    repo = SqlIdentidadeRepository()
    user = repo.buscar_usuario_por_email(email_alvo)
    repo.atualizar_senha_e_revogar_sessoes(user["id"], SecurityEngine.hash_password("gestor123"))


def test_expired_password_reset_token_returns_410(client):
    from backend.domains.identidade import gerar_par_token_convite
    from backend.repositories.sql_repositories import SqlIdentidadeRepository

    repo = SqlIdentidadeRepository()
    user = repo.buscar_usuario_por_email("gestor@tangerino.com.br")
    raw_token, token_hash = gerar_par_token_convite()
    past = (datetime.now(timezone.utc) - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    repo.criar_token_recuperacao_senha({
        "usuario_id": user["id"],
        "email": user["email"],
        "token_hash": token_hash,
        "criado_em": past,
        "expira_em": past,
        "revogado": 0,
        "ip_solicitacao": "127.0.0.1",
    })

    res_val = client.get(f"/api/auth/reset-password/validate?token={raw_token}")
    assert res_val.status_code == 410

    res_reset = client.post(
        "/api/auth/reset-password",
        json={
            "token": raw_token,
            "senha": "NovaSenhaSegura2026",
            "confirmacao_senha": "NovaSenhaSegura2026",
        },
    )
    assert res_reset.status_code == 410


def test_password_reset_token_atomic_single_use_under_concurrency(client):
    from backend.repositories.sql_repositories import SqlIdentidadeRepository

    email_alvo = "gestor@tangerino.com.br"
    res_forgot = client.post("/api/auth/forgot-password", json={"email": email_alvo})
    assert res_forgot.status_code == 200
    token = _extract_reset_token_from_emails()

    payload = {
        "token": token,
        "senha": "NovaSenhaConcorrente2026",
        "confirmacao_senha": "NovaSenhaConcorrente2026",
    }

    def _call_reset():
        local_client = TestClient(app)
        return local_client.post("/api/auth/reset-password", json=payload).status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_call_reset)
            f2 = pool.submit(_call_reset)
            statuses = sorted([f1.result(), f2.result()])
        assert statuses == [200, 400]
    finally:
        repo = SqlIdentidadeRepository()
        user = repo.buscar_usuario_por_email(email_alvo)
        if user:
            repo.atualizar_senha_e_revogar_sessoes(
                user["id"], SecurityEngine.hash_password("gestor123")
            )


def test_logout_logs_database_error_instead_of_swallowing(caplog):
    from backend.domains.identidade import encerrar_sessao_usuario

    class FailingLogoutRepo:
        def buscar_usuario_por_id(self, user_id: int):
            return {"id": user_id, "ativo": 1, "token_version": 1}

        def incrementar_token_version(self, user_id: int) -> int:
            raise RuntimeError("db down")

    access_token = SecurityEngine.create_access_token(
        {"sub": "2", "email": "gestor@tangerino.com.br", "role": "gestor", "tv": 1}
    )

    with caplog.at_level(logging.ERROR, logger="kairos.identidade"):
        res = encerrar_sessao_usuario(
            access_token=access_token,
            refresh_token=None,
            repo=FailingLogoutRepo(),  # type: ignore[arg-type]
        )

    assert res["sucesso"] is True
    assert any("db down" in rec.message for rec in caplog.records)


def test_inactive_user_blocked_on_refresh_and_password_reset(client):
    from backend.database import get_connection
    from backend.repositories.sql_repositories import SqlIdentidadeRepository

    email_alvo = "colaborador@tangerino.com.br"
    res_login = client.post(
        "/api/auth/login",
        json={"email": email_alvo, "senha": "colab123"},
    )
    assert res_login.status_code == 200
    refresh_cookie = client.cookies.get("refresh_token")
    assert refresh_cookie

    assert client.post("/api/auth/forgot-password", json={"email": email_alvo}).status_code == 200
    pending_token = _extract_reset_token_from_emails()
    _default_console_sender.sent_emails.clear()

    repo = SqlIdentidadeRepository()
    user = repo.buscar_usuario_por_email(email_alvo)
    assert user is not None

    try:
        repo.inativar_usuario(user["id"])

        # Refresh deve falhar com 401
        refresh_client = TestClient(app)
        refresh_client.cookies.set("refresh_token", refresh_cookie, path="/api/auth")
        assert refresh_client.post("/api/auth/refresh").status_code == 401

        # Token de recuperação pendente deve ser rejeitado na validação e na redefinição
        assert (
            client.get(f"/api/auth/reset-password/validate?token={pending_token}").status_code
            == 400
        )
        assert (
            client.post(
                "/api/auth/reset-password",
                json={
                    "token": pending_token,
                    "senha": "NovaSenhaInativa2026",
                    "confirmacao_senha": "NovaSenhaInativa2026",
                },
            ).status_code
            == 400
        )

        # Solicitação de recuperação para conta inativa mantém blind response 200 e não envia e-mail
        res_forgot_inactive = client.post(
            "/api/auth/forgot-password",
            json={"email": email_alvo},
        )
        assert res_forgot_inactive.status_code == 200
        assert len(_default_console_sender.sent_emails) == 0
    finally:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("UPDATE usuarios SET ativo = 1 WHERE id = ?", (user["id"],))
            conn.commit()
        finally:
            conn.close()
