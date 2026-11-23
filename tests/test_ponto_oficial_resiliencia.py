import json
import os
import threading

import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.domains.identidade import MultiAdminViolationError, inativar_conta_usuario
from backend.main import app
from backend.repositories.sql_event_store import SqlEventStoreRepository
from backend.repositories.sql_repositories import SqlIdentidadeRepository, SqlRepPRepository
from backend.services.error_reporter import MENSAGEM_ERRO_OFICIAL_PONTO


@pytest.fixture(autouse=True)
def _setup_db():
    init_db()


def _login_colab(client: TestClient) -> str:
    res = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_batida_normal_grava_evento_oficial_projecao_e_watermark():
    client = TestClient(app)
    token = _login_colab(client)

    res = client.post(
        "/api/ponto/registrar",
        json={
            "colaborador_id": 1,
            "senha": "colab123",
            "tipo_coletor": "02",
            "idempotency_key": "resiliencia-normal-001",
            "justificativa": "Entrada normal com observação",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    nsr = data["comprovante"]["nsr"]
    assert nsr >= 1

    # Evento oficial gravado
    es = SqlEventStoreRepository()
    eventos, _ = es.load_stream("rep_p-global")
    assert any(e.event_type == "MarcacaoRegistrada" and e.payload["registro"]["nsr"] == nsr for e in eventos)

    # Projeção e watermark atualizados
    conn = get_connection()
    try:
        c = conn.cursor()
        row = c.execute("SELECT nsr FROM marcacoes WHERE nsr = ?", (nsr,)).fetchone()
        assert row is not None
        wm = c.execute(
            "SELECT last_event_id, last_nsr FROM projection_watermarks WHERE projection_name = 'marcacoes'"
        ).fetchone()
        assert wm is not None
        assert wm["last_nsr"] >= nsr
    finally:
        conn.close()


def test_falha_na_projecao_nao_cancela_batida_e_retomada_sincroniza(monkeypatch):
    client = TestClient(app)
    token = _login_colab(client)

    def _quebrar_projecao(self, registro, justificativa_voluntaria=None, event_id=None):
        # Simula falha isolada na projeção (não propaga)
        return False

    monkeypatch.setattr(SqlRepPRepository, "projetar_marcacao_isolada", _quebrar_projecao)

    res = client.post(
        "/api/ponto/registrar",
        json={
            "colaborador_id": 1,
            "senha": "colab123",
            "tipo_coletor": "02",
            "idempotency_key": "resiliencia-proj-fail-001",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    # Coleta livre: HTTP 200 com comprovante oficial mesmo com falha na projeção
    assert res.status_code == 200, res.text
    nsr = res.json()["comprovante"]["nsr"]
    assert nsr >= 1

    conn = get_connection()
    try:
        row = conn.cursor().execute("SELECT nsr FROM marcacoes WHERE nsr = ?", (nsr,)).fetchone()
        assert row is None
    finally:
        conn.close()

    # Restaura método real e executa sincronização de retomada
    monkeypatch.undo()
    sincronizados = SqlRepPRepository().sincronizar_projecoes_pendentes()
    assert sincronizados >= 1

    conn = get_connection()
    try:
        row = conn.cursor().execute("SELECT nsr FROM marcacoes WHERE nsr = ?", (nsr,)).fetchone()
        assert row is not None
    finally:
        conn.close()


def test_falha_gravacao_oficial_exibe_mensagem_padrao_e_salva_log_lgpd(monkeypatch, tmp_path):
    log_file = tmp_path / "ponto_errors.log"
    monkeypatch.setattr("backend.services.error_reporter._DEFAULT_LOG_PATH", str(log_file))

    def _quebrar_oficial(self, registro, justificativa_voluntaria=None):
        raise RuntimeError("Banco indisponível simulado")

    monkeypatch.setattr(SqlRepPRepository, "inserir_marcacao_oficial", _quebrar_oficial)

    client = TestClient(app)
    token = _login_colab(client)

    res = client.post(
        "/api/ponto/registrar",
        json={
            "colaborador_id": 1,
            "senha": "colab123",
            "tipo_coletor": "02",
            "foto_base64": "data:image/png;base64,SEGREDO_BIOMETRICO",
            "idempotency_key": "resiliencia-oficial-fail-001",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 500
    body = res.json()
    assert body["detail"] == MENSAGEM_ERRO_OFICIAL_PONTO
    assert body["codigo_erro"].startswith("ERR-")

    assert log_file.exists()
    conteudo = log_file.read_text(encoding="utf-8")
    ultimo_log = json.loads(conteudo.strip().splitlines()[-1])
    assert ultimo_log["codigo_erro"] == body["codigo_erro"]
    assert "SEGREDO_BIOMETRICO" not in conteudo
    assert "colab123" not in conteudo
    # CPF mascarado (nunca 11 dígitos seguidos expostos)
    assert "***." in json.dumps(ultimo_log["contexto"])


def test_concorrencia_nsr_sequencial_e_protecao_ultimo_admin():
    # 1. Concorrência de gravação oficial com trava NSR
    repo = SqlRepPRepository()
    nsrs_gerados = []
    lock_lista = threading.Lock()

    def _worker_nsr(idx: int):
        def _op(repo_tx: SqlRepPRepository):
            ult = repo_tx.obter_ultimo_registro_cadeia()
            prox = (ult["nsr"] + 1) if ult else 1
            reg = {
                "nsr": prox,
                "colaborador_id": 1,
                "cpf": "11122233344",
                "data_hora_marcacao": "2026-11-23T08:00:00",
                "data_hora_gravacao": "2026-11-23T08:00:00",
                "tipo_coletor": "02",
                "indicador_conexao": "0",
                "latitude": None,
                "longitude": None,
                "precisao_gps": None,
                "distancia_sede_metros": None,
                "foto_base64": None,
                "reconhecimento_facial_score": None,
                "hash_sha256": f"hash-{prox}",
                "hash_anterior": "0" * 64,
                "idempotency_key": f"conc-nsr-{idx}",
                "alerta_auditoria": None,
                "marcador_monotonico": None,
                "device_id": None,
            }
            repo_tx.inserir_marcacao_oficial(reg)
            return prox

        nsr = repo.executar_com_trava_nsr(_op)
        with lock_lista:
            nsrs_gerados.append(nsr)

    threads = [threading.Thread(target=_worker_nsr, args=(i,)) for i in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(nsrs_gerados) == list(range(min(nsrs_gerados), min(nsrs_gerados) + 5))

    # 2. Proteção do último administrador sob concorrência
    id_repo = SqlIdentidadeRepository()
    admins = [u for u in id_repo.listar_usuarios() if u["role"] == "admin" and u.get("ativo", 1) == 1]
    assert len(admins) >= 1
    alvo_id = admins[0]["id"]
    admin_ator = {"id": alvo_id, "role": "admin"}

    erros = []
    sucessos = []

    def _worker_admin():
        try:
            inativar_conta_usuario(alvo_id, admin_ator, SqlIdentidadeRepository())
            sucessos.append(True)
        except MultiAdminViolationError:
            erros.append(True)

    t_admins = [threading.Thread(target=_worker_admin) for _ in range(3)]
    for t in t_admins:
        t.start()
    for t in t_admins:
        t.join()

    # Se havia <= 2 admins ativos, todos devem ter sido bloqueados pelo quórum mínimo de 2 admins
    if len(admins) <= 2:
        assert len(sucessos) == 0
        assert len(erros) == 3
    else:
        assert SqlIdentidadeRepository().contar_admins_ativos() >= 2
