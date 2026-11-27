#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utilitário de Reset para Estado Limpo de Fábrica (Pristine Test State)
Kairós Core — Conformidade Portaria MTP nº 671/2021 & LGPD (PostgreSQL + SQLAlchemy Core)
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine.url import make_url

load_dotenv()

from backend.database import DATABASE_URL, maybe_auto_migrate
from backend.repositories.unit_of_work import SqlUnitOfWork
from backend.seeds.seed_base import seed_dados_dev_test


def reset_ambiente():
    current_env = os.getenv("ENVIRONMENT", "development").strip().lower()
    if current_env == "production":
        raise RuntimeError("OPERAÇÃO BLOQUEADA: reset_ambiente() não pode ser executado em ENVIRONMENT=production.")

    maybe_auto_migrate()

    tabelas_transacionais = [
        "projection_watermarks",
        "ged_auditoria_envio",
        "ged_signatarios_read_model",
        "ged_envelopes_read_model",
        "ged_templates",
        "ged_configuracoes_pastas",
        "colaboradores_biometria_facial",
        "totens",
        "solicitacoes_ferias",
        "periodos_aquisitivos",
        "processos_admissao",
        "detalhes_atestado",
        "inconsistencias_coleta",
        "documentos_prontuario",
        "marcacoes",
        "ajustes",
        "espelho_mensal",
        "competencias",
        "auditoria_lgpd",
        "termos_consentimento_lgpd",
        "credenciais_offline",
        "tokens_recuperacao_senha",
        "convites_usuario",
        "configuracoes_sistema",
        "lotes_convite",
        "event_store",
        "aggregate_snapshots",
        "solicitacoes_escala",
        "escalas_planejadas",
    ]
    tabelas_base = ["rubricas_folha", "usuarios", "colaboradores", "empresas", "turnos_trabalho"]
    todas_tabelas = tabelas_transacionais + tabelas_base

    with SqlUnitOfWork() as uow:
        todas = ", ".join(todas_tabelas)
        uow.conn.execute(text(f"TRUNCATE TABLE {todas} RESTART IDENTITY CASCADE;"))
        seed_dados_dev_test(uow.conn)

        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        uow.conn.execute(text("UPDATE colaboradores SET saldo_banco_minutos = 0, isento_ponto = 0;"))
        uow.conn.execute(
            text("""
                UPDATE usuarios
                SET termo_lgpd_aceito = 1, termo_lgpd_data = :now_iso
                WHERE email IN ('admin@kairos.com.br', 'gestor@kairos.com.br', 'colaborador@kairos.com.br', 'lucas.silva@vanguardalog.com.br');
            """),
            {"now_iso": now_iso},
        )
        uow.conn.execute(
            text("""
                UPDATE usuarios
                SET termo_lgpd_aceito = 0, termo_lgpd_data = NULL
                WHERE email = 'carlos@kairos.com.br';
            """)
        )
        uow.commit()

        contagens = {}
        for t in todas_tabelas:
            contagens[t] = uow.conn.execute(text(f"SELECT COUNT(*) FROM {t};")).scalar_one()

    db_name = make_url(DATABASE_URL).database
    alvo_str = f"PostgreSQL ({db_name} via SQLAlchemy Core)"

    print("=" * 68)
    print("  KAIROS - AMBIENTE RESETADO PARA ESTADO LIMPO DE FABRICA (PRISTINE)")
    print("=" * 68)
    print(f"  Banco de Dados   : {alvo_str}")
    print("  Proximo NSR      : #000000001 (Sequencia zerada)")
    print("-" * 68)
    print("  [TABELAS TRANSACIONAIS (ZERADAS)]")
    for t in tabelas_transacionais:
        print(f"    - {t:<26}: {contagens[t]}")
    print("-" * 68)
    print("  [CADASTROS BASE (ATIVOS)]")
    for t in tabelas_base:
        print(f"    - {t:<26}: {contagens[t]}")
    print("=" * 68)


if __name__ == "__main__":
    reset_ambiente()
