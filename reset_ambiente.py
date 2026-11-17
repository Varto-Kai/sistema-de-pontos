#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utilitário de Reset para Estado Limpo de Fábrica (Pristine Test State)
Kairós / Tangerino Core — Conformidade Portaria MTP nº 671/2021 & LGPD (PostgreSQL 16 + SQLAlchemy / SQLite)
"""

from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from backend.database import get_connection, init_db, DB_PATH, IS_POSTGRES, DATABASE_URL


def reset_ambiente():
    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    tabelas_transacionais = [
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
        "convites_usuario",
        "configuracoes_sistema",
        "lotes_convite",
        "event_store",
        "aggregate_snapshots",
        "solicitacoes_escala",
        "escalas_planejadas",
    ]
    tabelas_base = ["rubricas_folha", "usuarios", "colaboradores", "empresas", "turnos_trabalho"]

    if IS_POSTGRES:
        todas = ", ".join(tabelas_transacionais + tabelas_base)
        cursor.execute(f"TRUNCATE TABLE {todas} RESTART IDENTITY CASCADE;")
    else:
        for tabela in tabelas_transacionais + tabelas_base:
            cursor.execute(f"DELETE FROM {tabela};")
        try:
            cursor.execute("DELETE FROM sqlite_sequence;")
        except Exception:
            pass

    conn.commit()
    conn.close()

    # Re-executa init_db() para recriar os cadastros base limpos com IDs 1..N exatos
    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("UPDATE colaboradores SET saldo_banco_minutos = 0, isento_ponto = 0;")
    cursor.execute(
        """
        UPDATE usuarios
        SET termo_lgpd_aceito = 1, termo_lgpd_data = ?
        WHERE email IN ('admin@tangerino.com.br', 'gestor@tangerino.com.br', 'colaborador@tangerino.com.br', 'lucas.silva@vanguardalog.com.br');
        """,
        (now_iso,),
    )
    cursor.execute(
        """
        UPDATE usuarios
        SET termo_lgpd_aceito = 0, termo_lgpd_data = NULL
        WHERE email = 'carlos@tangerino.com.br';
        """
    )
    conn.commit()

    todas_tabelas = tabelas_transacionais + tabelas_base
    contagens = {}
    for t in todas_tabelas:
        cursor.execute(f"SELECT COUNT(*) as total FROM {t};")
        contagens[t] = cursor.fetchone()["total"]

    conn.close()

    alvo_str = "PostgreSQL 16 (kairos_ponto via SQLAlchemy)" if IS_POSTGRES else DB_PATH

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
