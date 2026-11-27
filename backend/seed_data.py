import os
from datetime import datetime, timedelta
from sqlalchemy import text
from .database import maybe_auto_migrate
from .portaria671 import Portaria671AFD
from .repositories.unit_of_work import SqlUnitOfWork
from .seeds.seed_base import seed_dados_dev_test

def seed_sample_data():
    maybe_auto_migrate()
    with SqlUnitOfWork() as uow:
        conn = uow.conn
        seed_dados_dev_test(conn)
        _seed_sample_data_na_conexao(conn)


def _seed_sample_data_na_conexao(conn):
    # Verificar se já existem marcações
    cnt = conn.execute(text("SELECT COUNT(*) FROM marcacoes")).scalar_one()
    if cnt > 0:
        print("Marcações já existem no banco.")
        return

    print("Gerando marcações de demonstração com conformidade Portaria 671...")

    # Colaboradores:
    # 1: Victor Lacerda (8h normais + horas extras no dia 02)
    # 2: Mariana Costa (atraso no dia 02 e batida ímpar no dia 03 precisando de ajuste)
    # 3: Carlos Eduardo Rocha (Turno Noturno 19h às 07h para demonstrar Adicional Noturno e hora ficta)

    marcacoes_para_criar = [
        # Victor Lacerda (Dia 2026-11-01 - 5x2 Domingo - dia de folga)
        # Victor Lacerda (Dia 2026-11-02 - Segunda-feira: trabalhou 08:02, 12:01, 13:00, 18:35 -> Horas extras)
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-02T08:02:00-03:00", "coletor": "01", "online": "0", "lat": -23.561410, "lng": -46.655880},
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-02T12:01:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-02T13:00:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-02T18:35:00-03:00", "coletor": "01", "online": "0", "lat": -23.561412, "lng": -46.655883},

        # Victor Lacerda (Dia 2026-11-03 - Terça-feira: 07:58, 12:00, 13:02)
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-03T07:58:00-03:00", "coletor": "01", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-03T12:00:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 1, "cpf": "12345678901", "dh": "2026-11-03T13:02:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},

        # Mariana Costa (Dia 2026-11-02 - Segunda-feira: Chegou 09:35 - atraso significativo de 35 min)
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-02T09:35:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-02T12:30:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-02T13:30:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-02T18:00:00-03:00", "coletor": "01", "online": "0", "lat": -23.561414, "lng": -46.655881},

        # Mariana Costa (Dia 2026-11-03: Entrada 09:00, Almoço 12:30, esqueceu o retorno - Marcação Ímpar para teste de Ajuste do Gestor!)
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-03T09:00:00-03:00", "coletor": "01", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-03T12:30:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 2, "cpf": "23456789012", "dh": "2026-11-03T18:00:00-03:00", "coletor": "02", "online": "0", "lat": -23.561414, "lng": -46.655881},

        # Carlos Eduardo Rocha (Plantonista Noturno - 19:00 às 07:00 da manhã seguinte)
        {"colab_id": 3, "cpf": "34567890123", "dh": "2026-11-02T19:00:00-03:00", "coletor": "04", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 3, "cpf": "34567890123", "dh": "2026-11-03T00:00:00-03:00", "coletor": "04", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 3, "cpf": "34567890123", "dh": "2026-11-03T01:00:00-03:00", "coletor": "04", "online": "0", "lat": -23.561414, "lng": -46.655881},
        {"colab_id": 3, "cpf": "34567890123", "dh": "2026-11-03T07:00:00-03:00", "coletor": "04", "online": "0", "lat": -23.561414, "lng": -46.655881},
    ]

    ultimo_hash = Portaria671AFD.GENESIS_HASH
    nsr = 1

    for item in marcacoes_para_criar:
        dh_grav = item["dh"]
        hash_calc = Portaria671AFD.calcular_hash_registro_tipo_7(
            nsr=nsr,
            data_hora_marcacao_iso=item["dh"],
            cpf=item["cpf"],
            data_hora_gravacao_iso=dh_grav,
            tipo_coletor=item["coletor"],
            indicador_conexao=item["online"],
            hash_anterior=ultimo_hash
        )

        conn.execute(
            text("""
                INSERT INTO marcacoes (
                    nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
                    tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
                    distancia_sede_metros, foto_base64, reconhecimento_facial_score,
                    hash_sha256, hash_anterior
                ) VALUES (
                    :nsr, :colab_id, :cpf, :dh_marcacao, :dh_gravacao,
                    :coletor, :online, :lat, :lng, :precisao,
                    :dist, NULL, :score, :hash_sha256, :hash_anterior
                )
            """),
            {
                "nsr": nsr,
                "colab_id": item["colab_id"],
                "cpf": item["cpf"],
                "dh_marcacao": item["dh"],
                "dh_gravacao": dh_grav,
                "coletor": item["coletor"],
                "online": item["online"],
                "lat": item["lat"],
                "lng": item["lng"],
                "precisao": 5.0,
                "dist": 12.0,
                "score": 0.99,
                "hash_sha256": hash_calc,
                "hash_anterior": ultimo_hash,
            },
        )

        ultimo_hash = hash_calc
        nsr += 1

    # Inserir um ajuste de demonstração
    conn.execute(
        text("""
            INSERT INTO ajustes (
                colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                justificativa, motivo_legal, status, aprovado_por, data_aprovacao
            ) VALUES (
                2, '2026-11-02', '09:35', 'ABONO_ATESTADO',
                'Consulta odontológica de emergência (Atestado anexo nº 491)',
                'Art. 473 CLT - Consulta médica/odontológica',
                'APROVADO', 'Dra. Luiza - Gestão RH', '2026-11-02 14:00:00'
            )
        """)
    )

    conn.commit()
    print("Dados de demonstração populados com sucesso!")

if __name__ == "__main__":
    seed_sample_data()
