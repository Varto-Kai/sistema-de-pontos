"""Testes de Integração para Gerenciamento de Pastas e Operações de Documentos no GED (TASK-101)."""
import io
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.security import SecurityEngine


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_gerenciamento_pastas_e_documentos_ged(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    client = TestClient(app)

    admin_token = _login(client, 'admin@tangerino.com.br', 'admin123')['access_token']
    colab_token = _login(client, 'colaborador@tangerino.com.br', 'colab123')['access_token']
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    colab_headers = {"Authorization": f"Bearer {colab_token}"}

    # 1. Listar pastas padrão provisionadas pelo seed
    res = client.get("/api/documentos/pastas", headers=admin_headers)
    assert res.status_code == 200
    pastas = res.json()
    assert len(pastas) >= 6
    slugs = [p["slug"] for p in pastas]
    assert "disciplinar" in slugs
    assert "contratos" in slugs

    # 2. Criar nova pasta personalizada
    nova_pasta = {
        "slug": "feedbacks_2026",
        "nome": "Feedbacks 2026",
        "descricao": "Avaliações de desempenho trimestrais",
        "sigilo_nivel": "RESTRITO_GESTOR",
        "retencao_anos": 3,
    }
    res = client.post("/api/documentos/pastas", json=nova_pasta, headers=admin_headers)
    assert res.status_code == 201
    pasta_criada = res.json()
    pasta_id = pasta_criada["id"]
    assert pasta_criada["slug"] == "feedbacks_2026"

    # Tentativa de duplicar slug deve falhar
    res_dup = client.post("/api/documentos/pastas", json=nova_pasta, headers=admin_headers)
    assert res_dup.status_code == 400

    # 3. Colaborador tenta criar pasta -> 403
    res_colab = client.post("/api/documentos/pastas", json={"slug": "teste", "nome": "Teste"}, headers=colab_headers)
    assert res_colab.status_code == 403

    # 4. Upload de documento na nova pasta criada
    fake_pdf = io.BytesIO(b"%PDF-1.4 Fake document content for GED test")
    upload_res = client.post(
        "/api/documentos/upload",
        data={
            "colaborador_id": 1,
            "categoria": "FEEDBACKS_2026",
            "titulo": "Avaliação Q1 2026",
            "visivel_colaborador": "true",
        },
        files={"arquivo": ("avaliacao_q1.pdf", fake_pdf, "application/pdf")},
        headers=admin_headers,
    )
    assert upload_res.status_code == 201
    doc = upload_res.json()
    doc_id = doc["id"]
    assert doc["categoria"] == "FEEDBACKS_2026"
    assert doc["titulo"] == "Avaliação Q1 2026"

    # 5. Mover documento para outra pasta (ex: DISCIPLINAR) e alterar título
    patch_res = client.patch(
        f"/api/documentos/{doc_id}",
        json={
            "categoria": "DISCIPLINAR",
            "titulo": "Avaliação Q1 (Reclassificada)",
            "visivel_colaborador": False,
        },
        headers=admin_headers,
    )
    assert patch_res.status_code == 200
    doc_atualizado = patch_res.json()
    assert doc_atualizado["categoria"] == "DISCIPLINAR"
    assert doc_atualizado["titulo"] == "Avaliação Q1 (Reclassificada)"
    assert doc_atualizado["visivel_colaborador"] == 0

    # 6. Excluir pasta vazia criada anteriormente (agora que o documento foi movido)
    del_pasta_res = client.delete(f"/api/documentos/pastas/{pasta_id}", headers=admin_headers)
    assert del_pasta_res.status_code == 200
    assert del_pasta_res.json()["sucesso"] is True

    # 7. Excluir o documento
    del_doc_res = client.delete(f"/api/documentos/{doc_id}", headers=admin_headers)
    assert del_doc_res.status_code == 200
    assert del_doc_res.json()["sucesso"] is True

    # Verificar que documento foi removido da listagem
    res_list = client.get(f"/api/documentos?busca=Reclassificada", headers=admin_headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) == 0
