"""
Suíte de Testes de Integração End-to-End — Ciclo de Vida de Provisionamento,
Onboarding, Cadastro de Colaboradores, Concorrência Anti-TOCTOU & Descomissionamento Seguro.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from fastapi.testclient import TestClient
import pytest

from backend.adapters import ConsoleEmailSenderAdapter
from backend.database import get_db_connection, init_db
from backend.domains.identidade import alterar_role_usuario, provisionar_admin_day_zero
from backend.main import app
from backend.repositories import SqlIdentidadeRepository
from reset_ambiente import reset_ambiente
from tools.break_glass_admin import executar_break_glass


@pytest.fixture(autouse=True)
def _restaurar_banco_apos_teste():
    yield
    reset_ambiente()


def _limpar_usuarios_para_zero_state():
    """Remove os usuários demo para simular ambiente limpo de produção (Zero-State)."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM convites_usuario")
    cur.execute("DELETE FROM lotes_convite")
    cur.execute("DELETE FROM configuracoes_sistema")
    cur.execute("DELETE FROM usuarios")
    conn.commit()
    conn.close()


def test_day_zero_bootstrap_idempotencia_sem_usuario_prematuro():
    reset_ambiente()
    init_db()
    _limpar_usuarios_para_zero_state()

    repo = SqlIdentidadeRepository()
    sender = ConsoleEmailSenderAdapter()

    # 1ª Execução do lifespan Day-0: deve criar APENAS o convite, 0 linhas em `usuarios`
    res1 = provisionar_admin_day_zero(
        initial_email="victor.setup@kairos.com.br",
        repo=repo,
        email_sender=sender,
    )
    assert res1 is not None
    assert res1["email"] == "victor.setup@kairos.com.br"
    assert res1["role"] == "admin"
    assert repo.contar_usuarios_ativos() == 0
    assert repo.contar_convites_por_email("victor.setup@kairos.com.br") == 1
    assert repo.obter_configuracao("initial_admin_seeded") == "1"
    assert len(sender.sent_emails) == 1

    # 2ª Execução (restart do servidor): deve ser 100% idempotente (no-op)
    res2 = provisionar_admin_day_zero(
        initial_email="victor.setup@kairos.com.br",
        repo=repo,
        email_sender=sender,
    )
    assert res2 is None
    assert repo.contar_convites_por_email("victor.setup@kairos.com.br") == 1
    assert len(sender.sent_emails) == 1


def test_jornada_completa_day0_cadastro_multiadmin_e_descomissionamento():
    reset_ambiente()
    init_db()
    _limpar_usuarios_para_zero_state()

    repo = SqlIdentidadeRepository()
    sender = ConsoleEmailSenderAdapter()
    client = TestClient(app)

    # Passo 1: Bootstrap Day-0 para conta temporária do Desenvolvedor
    boot = provisionar_admin_day_zero(
        initial_email="dev.temporario@kairos.com.br",
        repo=repo,
        email_sender=sender,
    )
    assert boot is not None
    dev_invite_token = boot["token"]

    # Passo 2: Valida token via API pública GET /api/auth/invites/validate
    val_resp = client.get(f"/api/auth/invites/validate?token={dev_invite_token}")
    assert val_resp.status_code == 200
    val_data = val_resp.json()
    assert val_data["valido"] is True
    assert val_data["email"] == "dev.temporario@kairos.com.br"
    assert val_data["role"] == "admin"
    assert val_data["colaborador_id"] is None

    # Passo 3: Conclui onboarding via POST /api/auth/invites/complete (auto-login + LGPD)
    comp_resp = client.post(
        "/api/auth/invites/complete",
        json={
            "token": dev_invite_token,
            "senha": "DevSetup2026Strong",
            "confirmacao_senha": "DevSetup2026Strong",
            "termo_lgpd_versao": "1.0-2026",
        },
    )
    assert comp_resp.status_code == 200
    comp_data = comp_resp.json()
    assert comp_data["sucesso"] is True
    dev_jwt = comp_data["access_token"]
    dev_user_id = comp_data["usuario"]["id"]
    assert "refresh_token" in comp_resp.cookies
    dev_headers = {"Authorization": f"Bearer {dev_jwt}"}

    # Reutilizar o mesmo token deve falhar com HTTP 400
    reuso_resp = client.get(f"/api/auth/invites/validate?token={dev_invite_token}")
    assert reuso_resp.status_code == 400

    # Passo 4: Tentar descomissionar a conta Dev sendo o único admin (1 admin ativo) -> HTTP 403
    del_solo = client.delete(f"/api/auth/users/{dev_user_id}", headers=dev_headers)
    assert del_solo.status_code == 403

    # Passo 5: Cadastra 3 colaboradores diretamente via POST /api/colaboradores
    novos_colabs = [
        {
            "nome": "Helena Martins RH",
            "cpf": "52998224725",
            "pis": "12011112222",
            "email": "helena.rh@empresa.com.br",
            "cargo": "Diretora de RH",
            "departamento": "Recursos Humanos",
            "matricula": "RH-100",
            "escala_tipo": "5x2",
        },
        {
            "nome": "Roberto Alencar DP",
            "cpf": "11144477735",
            "pis": "12033334444",
            "email": "roberto.dp@empresa.com.br",
            "cargo": "Gerente de DP",
            "departamento": "Departamento Pessoal",
            "matricula": "RH-101",
            "escala_tipo": "5x2",
        },
        {
            "nome": "Lucas Operacional",
            "cpf": "12345678909",
            "pis": "12055556666",
            "email": "lucas.op@empresa.com.br",
            "cargo": "Técnico",
            "departamento": "Operações",
            "matricula": "OP-200",
            "escala_tipo": "12x36",
        },
    ]
    colab_ids = []
    for payload in novos_colabs:
        c_resp = client.post("/api/colaboradores", headers=dev_headers, json=payload)
        assert c_resp.status_code == 201, c_resp.text
        colab_ids.append(c_resp.json()["id"])
    assert len(colab_ids) == 3

    # Passo 6: Dev convida o 1º Admin do RH (Helena) e ela conclui o onboarding
    inv_rh1 = client.post(
        "/api/auth/invites",
        headers=dev_headers,
        json={
            "email": "helena.rh@empresa.com.br",
            "role": "admin",
            "colaborador_id": colab_ids[0],
        },
    )
    assert inv_rh1.status_code == 201
    token_rh1 = inv_rh1.json()["token"]

    onb_rh1 = client.post(
        "/api/auth/invites/complete",
        json={
            "token": token_rh1,
            "senha": "HelenaRH2026",
            "confirmacao_senha": "HelenaRH2026",
            "termo_lgpd_versao": "1.0-2026",
        },
    )
    assert onb_rh1.status_code == 200
    rh1_jwt = onb_rh1.json()["access_token"]
    rh1_headers = {"Authorization": f"Bearer {rh1_jwt}"}

    # Agora existem 2 admins ativos (Dev + Helena).
    # Tentar descomissionar o Dev ainda deve falhar pois (2 - 1) = 1 < 2!
    del_com_2 = client.delete(f"/api/auth/users/{dev_user_id}", headers=rh1_headers)
    assert del_com_2.status_code == 403

    # Passo 7: Dev convida o 2º Admin do RH (Roberto) e ele conclui o onboarding
    inv_rh2 = client.post(
        "/api/auth/invites",
        headers=dev_headers,
        json={
            "email": "roberto.dp@empresa.com.br",
            "role": "admin",
            "colaborador_id": colab_ids[1],
        },
    )
    assert inv_rh2.status_code == 201
    token_rh2 = inv_rh2.json()["token"]

    onb_rh2 = client.post(
        "/api/auth/invites/complete",
        json={
            "token": token_rh2,
            "senha": "RobertoDP2026",
            "confirmacao_senha": "RobertoDP2026",
            "termo_lgpd_versao": "1.0-2026",
        },
    )
    assert onb_rh2.status_code == 200
    rh2_user_id = onb_rh2.json()["usuario"]["id"]

    # Passo 8: Com 3 admins ativos (Dev + Helena + Roberto), descomissionamos a conta temporária Dev!
    del_dev_ok = client.delete(f"/api/auth/users/{dev_user_id}", headers=rh1_headers)
    assert del_dev_ok.status_code == 200
    assert del_dev_ok.json()["sucesso"] is True

    # Sessão antiga da conta Dev descomissionada deve ser negada imediatamente com HTTP 401
    me_dev = client.get("/api/auth/me", headers=dev_headers)
    assert me_dev.status_code == 401

    # Estado de governança agora deve ser DECOMMISSIONED com 2 admins ativos do RH
    gov_resp = client.get("/api/auth/governance", headers=rh1_headers)
    assert gov_resp.status_code == 200
    gov_data = gov_resp.json()
    assert gov_data["estado_governanca"] == "DECOMMISSIONED"
    assert gov_data["total_admins_ativos"] == 2
    assert gov_data["quorum_minimo_atingido"] is True

    # Passo 9: Os 2 admins do RH remanescentes estão protegidos contra exclusão mútua
    del_rh2 = client.delete(f"/api/auth/users/{rh2_user_id}", headers=rh1_headers)
    assert del_rh2.status_code == 403

    # Passo 10: Disparo de convites em lote assíncrono (202 Accepted) para colaboradores restantes
    bulk_resp = client.post(
        "/api/auth/invites/bulk",
        headers=rh1_headers,
        json={"colaborador_ids": colab_ids},
    )
    assert bulk_resp.status_code == 202
    batch_id = bulk_resp.json()["batch_id"]
    # Apenas Lucas (colab_ids[2]) ainda não possui usuário ativo
    assert bulk_resp.json()["total"] == 1

    status_lote = client.get(f"/api/auth/invites/bulk/{batch_id}", headers=rh1_headers)
    assert status_lote.status_code == 200
    assert status_lote.json()["status"] == "concluido"
    assert status_lote.json()["enviados"] == 1


def test_concorrencia_anti_toctou_rebaixamento_simultaneo_admins():
    """
    Prova que sob concorrência simultânea (2 threads tentando rebaixar 2 admins diferentes
    quando há exatamente 3 admins ativos), o lock transacional serializa as operações:
    exatamente 1 operação tem sucesso e a 2ª é bloqueada com MultiAdminViolationError (403),
    preservando o quórum mínimo de 2 admins ativos.
    """
    reset_ambiente()
    init_db()
    _limpar_usuarios_para_zero_state()

    # Cria 3 administradores ativos via break-glass
    u1 = executar_break_glass("admin1@kairos.com", "Admin1Strong2026")
    u2 = executar_break_glass("admin2@kairos.com", "Admin2Strong2026")
    u3 = executar_break_glass("admin3@kairos.com", "Admin3Strong2026")

    actor = {"id": u1["usuario_id"], "email": "admin1@kairos.com", "role": "admin"}

    def tentar_rebaixar(target_id: int) -> str:
        repo_thread = SqlIdentidadeRepository()
        try:
            alterar_role_usuario(
                user_id_alvo=target_id,
                nova_role="colaborador",
                admin_user=actor,
                repo=repo_thread,
            )
            return "SUCCESS"
        except Exception as exc:
            return type(exc).__name__

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(tentar_rebaixar, u2["usuario_id"]),
            pool.submit(tentar_rebaixar, u3["usuario_id"]),
        ]
        resultados = [f.result() for f in futures]

    assert resultados.count("SUCCESS") == 1
    assert resultados.count("MultiAdminViolationError") == 1
    assert SqlIdentidadeRepository().contar_admins_ativos() == 2


def test_break_glass_cli_recuperacao_emergencia():
    reset_ambiente()
    init_db()
    _limpar_usuarios_para_zero_state()

    res = executar_break_glass(
        email="emergencia.cto@empresa.com.br",
        senha="EmergencyAdmin2026",
        motivo="Teste automatizado de recuperação Break-Glass",
    )
    assert res["sucesso"] is True
    assert res["role"] == "admin"

    repo = SqlIdentidadeRepository()
    assert repo.contar_admins_ativos() == 1

    auditorias = repo.listar_auditoria_lgpd()
    assert any(a["acao"] == "BREAK_GLASS_EMERGENCY_ADMIN" for a in auditorias)
