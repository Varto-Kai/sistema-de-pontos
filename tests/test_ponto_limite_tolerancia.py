import urllib.request
import json
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

BASE_URL = "http://127.0.0.1:8000"

def do_request(endpoint, method="GET", data=None, token=None):
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err_body = json.loads(e.read().decode())
        except Exception:
            err_body = str(e)
        return e.code, err_body

def run_tests():
    print("=== TESTES DE LIMITE DE 4 BATIDAS & TOLERÂNCIA DE 5 MINUTOS (FEATURE 004) ===")

    # 1. Login como Colaborador 1 para registrar sua própria jornada
    status, res = do_request("/api/auth/login", method="POST", data={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert status == 200, f"Falha login colaborador: {res}"
    colab_token = res["access_token"]

    # Usaremos uma data de teste específica no passado para não poluir o dia de hoje
    data_teste = "2026-10-15"
    colab_id = 1 # Victor Lacerda (horários: 08:00, 12:00, 14:00, 18:00)

    # Limpar marcações dessa data de teste se houverem
    from sqlalchemy import text
    from backend.database import get_connection
    with get_connection() as conn:
        conn.execute(
            text("DELETE FROM marcacoes WHERE colaborador_id = :cid AND data_hora_marcacao LIKE :dt_like"),
            {"cid": colab_id, "dt_like": f"{data_teste}%"},
        )
        conn.execute(
            text("DELETE FROM ajustes WHERE colaborador_id = :cid AND data_ajuste = :dt"),
            {"cid": colab_id, "dt": data_teste},
        )
        conn.commit()

    # Teste 1: 1ª Batida (Entrada) pontual às 08:02 (desvio = 2 min <= 5 min) -> Sucesso sem justificativa
    payload_1 = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T08:02:00-03:00"
    }
    s1, r1 = do_request("/api/ponto/registrar", method="POST", data=payload_1, token=colab_token)
    assert s1 == 200, f"Falha na 1ª batida pontual: {r1}"
    print("[PASS] Teste 1: 1ª Batida dentro da tolerância (08:02 vs 08:00) aceita sem justificativa.")

    # Teste 2: 2ª Batida (Saída Almoço prevista 12:00) batida às 12:20 (desvio = 20 min > 5 min) SEM justificativa -> Rejeita 422
    payload_2_sem_just = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T12:20:00-03:00"
    }
    s2_err, r2_err = do_request("/api/ponto/registrar", method="POST", data=payload_2_sem_just, token=colab_token)
    assert s2_err == 422, f"Deveria ter rejeitado por falta de justificativa: {s2_err} {r2_err}"
    print(f"[PASS] Teste 2: Batida com desvio > 5 min sem justificativa bloqueada (HTTP 422: '{r2_err['detail']}').")

    # Teste 3: 2ª Batida com justificativa informada -> Aceita 200 e cria pendência na tabela ajustes
    payload_2_com_just = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T12:20:00-03:00",
        "justificativa": "Atendimento emergencial a cliente estendido"
    }
    s2, r2 = do_request("/api/ponto/registrar", method="POST", data=payload_2_com_just, token=colab_token)
    assert s2 == 200, f"Falha na 2ª batida com justificativa: {r2}"

    # Validar se a pendência foi criada para o gestor
    with get_connection() as conn:
        ajuste_pendente = conn.execute(
            text("SELECT * FROM ajustes WHERE colaborador_id = :cid AND data_ajuste = :dt AND status = 'PENDENTE'"),
            {"cid": colab_id, "dt": data_teste},
        ).mappings().first()
    assert ajuste_pendente is not None, "Ajuste pendente não foi gravado no banco!"
    print(f"[PASS] Teste 3: Batida divergente gravada e pendência criada no Bloco 1 do Gestor (#{ajuste_pendente['id']}: {ajuste_pendente['justificativa']}).")

    # Registrar 3ª Batida (Retorno Almoço previsto 13:00) às 13:02 (dentro da tolerância)
    payload_3 = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T13:02:00-03:00"
    }
    s3, r3 = do_request("/api/ponto/registrar", method="POST", data=payload_3, token=colab_token)
    assert s3 == 200, f"Falha na 3ª batida: {r3}"
    print("[PASS] Teste 4: 3ª Batida (Retorno Intervalo às 13:02 vs 13:00) registrada com sucesso (3/4 concluídas).")

    # Registrar 4ª Batida (Saída Final prevista 17:00) às 17:01 (dentro da tolerância)
    payload_4 = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T17:01:00-03:00"
    }
    s4, r4 = do_request("/api/ponto/registrar", method="POST", data=payload_4, token=colab_token)
    assert s4 == 200, f"Falha na 4ª batida: {r4}"
    print("[PASS] Teste 5: 4ª Batida (Saída Final às 17:01 vs 17:00) registrada com sucesso (4/4 concluídas).")

    # Teste 5: 5ª Batida no mesmo dia -> Deve ser REJEITADA com HTTP 400
    payload_5 = {
        "colaborador_id": colab_id,
        "senha": "colab123",
        "indicador_conexao": "1",
        "data_hora_custom": f"{data_teste}T19:00:00-03:00"
    }
    s5, r5 = do_request("/api/ponto/registrar", method="POST", data=payload_5, token=colab_token)
    assert s5 == 400, f"Deveria ter bloqueado a 5ª batida: status={s5}, resp={r5}"
    print(f"[PASS] Teste 6: 5ª Batida bloqueada com sucesso pelo backend (HTTP 400: '{r5['detail']}').")

    # Teste 6: Endpoint /api/ponto/status-dia/1
    status_st, res_st = do_request(f"/api/ponto/status-dia/{colab_id}", method="GET", token=colab_token)
    assert status_st == 200, f"Falha no status-dia: {res_st}"
    assert "batidas_realizadas" in res_st
    print(f"[PASS] Teste 7: Endpoint de status-dia retornou metadados da jornada ({res_st['batidas_realizadas']} batidas hoje).")

    print("\nTODOS OS 7 TESTES DA FEATURE 004 PASSARAM COM 100% DE SUCESSO!")

if __name__ == "__main__":
    run_tests()
