"""Testes de Integração — TASK-118: Preview de Fotos e Anexos com Sigilo LGPD na Esteira de Aprovação."""
import io
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_preview_midias_metadados_e_sigilo_lgpd(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    colab_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@tangerino.com.br', 'colab123')}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@tangerino.com.br', 'gestor123')}"}
    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@tangerino.com.br', 'admin123')}"}

    conn = get_connection()
    c = conn.cursor()

    # 1. Cria uma marcação com foto facial para o colaborador 1
    fake_foto = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP"
    c.execute(
        """
        INSERT INTO marcacoes (
            nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
            tipo_coletor, indicador_conexao, foto_base64, reconhecimento_facial_score,
            hash_sha256, hash_anterior
        ) VALUES (
            99901, 1, '11122233344', '2026-05-10 08:00:00', '2026-05-10 08:00:01',
            '05', 'ONLINE', ?, 0.98, 'hash_99901', 'hash_0'
        )
        """,
        (fake_foto,),
    )
    marcacao_id = int(c.lastrowid)

    # 2. Cria um ajuste vinculado a essa marcação (ex: desconsideração ou ajuste de batida)
    c.execute(
        """
        INSERT INTO ajustes (
            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, marcacao_id,
            justificativa, status
        ) VALUES (
            1, '2026-05-10', '08:00', 'DESCONSIDERAR_PONTO', ?,
            'Batida duplicada ao passar na frente do totem', 'PENDENTE'
        )
        """,
        (marcacao_id,),
    )
    ajuste_com_foto_id = int(c.lastrowid)
    conn.commit()
    conn.close()

    # 3. Colaborador submete um atestado médico com arquivo anexo
    file_content = b"%PDF-1.4 Fake PDF Atestado Medico"
    r_at = client.post(
        "/api/atestados",
        headers=colab_hdrs,
        data={
            "data_inicio": "2026-05-15",
            "data_fim": "2026-05-15",
            "horas_abono": "8",
            "justificativa": "Consulta com cardiologista",
            "cid": "I10",
        },
        files={"arquivo": ("atestado_cardio.pdf", io.BytesIO(file_content), "application/pdf")},
    )
    assert r_at.status_code == 201, r_at.text
    atestado_id = r_at.json()["id"]

    # 4. Inspeciona a listagem de pendências como GESTOR
    resp_g = client.get("/api/pendencias", headers=gestor_hdrs)
    assert resp_g.status_code == 200, resp_g.text
    itens_g = resp_g.json()["itens"]

    # Verifica item de ajuste com foto facial
    item_ajuste = next(i for i in itens_g if i["tipo"] == "AJUSTE" and i["id"] == ajuste_com_foto_id)
    assert item_ajuste["tem_anexo"] is True
    assert item_ajuste["tipo_anexo"] == "FOTO_FACIAL"
    assert f"/api/marcacoes/{marcacao_id}" in item_ajuste["miniatura_url"]

    # Verifica atestado sob a ótica do GESTOR (Sigilo Médico LGPD Art. 11: sem link de anexo e sem CID)
    item_atestado_g = next(i for i in itens_g if i["tipo"] == "ATESTADO" and i["id"] == atestado_id)
    assert item_atestado_g["sigilo_medico"] is True
    assert item_atestado_g["cid"] is None
    assert item_atestado_g["tem_anexo"] is False
    assert item_atestado_g["miniatura_url"] is None

    # 5. Inspeciona a listagem de pendências como ADMIN (Acesso total para auditoria/RH)
    resp_adm = client.get("/api/pendencias", headers=admin_hdrs)
    assert resp_adm.status_code == 200, resp_adm.text
    itens_adm = resp_adm.json()["itens"]

    item_atestado_adm = next(i for i in itens_adm if i["tipo"] == "ATESTADO" and i["id"] == atestado_id)
    assert item_atestado_adm["sigilo_medico"] is False
    assert item_atestado_adm["cid"] == "I10"
    assert item_atestado_adm["tem_anexo"] is True
    assert item_atestado_adm["tipo_anexo"] == "COMPROVANTE"
    assert f"/api/atestados/{atestado_id}/anexo" in item_atestado_adm["miniatura_url"]
