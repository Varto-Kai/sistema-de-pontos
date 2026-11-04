#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Utilitário de Reset para Estado Limpo de Fábrica (Pristine Test State)
Kairós / Tangerino Core — Conformidade Portaria MTP nº 671/2021 & LGPD

Remove todas as marcações, ajustes, espelhos, competências e logs de auditoria,
resetando o sequenciador NSR para #1 e mantendo apenas os cadastros base.
"""

from datetime import datetime
from backend.database import get_connection, init_db, DB_PATH
from backend.security import SecurityEngine


def reset_ambiente():
    # 1. Garante schema e cadastros iniciais
    init_db()

    conn = get_connection()
    cursor = conn.cursor()

    # 2. Apaga todos os registros transacionais gerados em testes
    tabelas_transacionais = [
        "marcacoes",
        "ajustes",
        "espelho_mensal",
        "competencias",
        "auditoria_lgpd",
        "termos_consentimento_lgpd",
    ]

    for tabela in tabelas_transacionais:
        cursor.execute(f"DELETE FROM {tabela};")

    # 3. Reseta contadores de autoincremento (sqlite_sequence) para que o próximo registro/NSR inicie em #1
    placeholders = ",".join("?" for _ in tabelas_transacionais)
    cursor.execute(
        f"DELETE FROM sqlite_sequence WHERE name IN ({placeholders});",
        tabelas_transacionais,
    )

    # 4. Garante que existam exatamente os cadastros base limpos (1 Empresa, 3 Colaboradores, 4 Usuários, 7 Rubricas)
    cursor.execute("DELETE FROM rubricas_folha;")
    cursor.execute("DELETE FROM usuarios;")
    cursor.execute("DELETE FROM colaboradores;")
    cursor.execute("DELETE FROM empresas;")
    cursor.execute(
        "DELETE FROM sqlite_sequence WHERE name IN ('empresas', 'colaboradores', 'usuarios', 'rubricas_folha');"
    )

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
        WHERE email IN ('admin@tangerino.com.br', 'gestor@tangerino.com.br', 'colaborador@tangerino.com.br');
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

    # 5. Compacta o banco de dados SQLite (VACUUM precisa rodar fora de transação ativa)
    conn.isolation_level = None
    conn.execute("VACUUM;")

    # 6. Coleta contagens finais para confirmação
    todas_tabelas = [
        "empresas",
        "colaboradores",
        "usuarios",
        "rubricas_folha",
        "marcacoes",
        "ajustes",
        "espelho_mensal",
        "competencias",
        "auditoria_lgpd",
        "termos_consentimento_lgpd",
    ]
    contagens = {}
    for t in todas_tabelas:
        cursor.execute(f"SELECT COUNT(*) as total FROM {t};")
        contagens[t] = cursor.fetchone()["total"]

    conn.close()

    print("=" * 68)
    print("  KAIROS - AMBIENTE RESETADO PARA ESTADO LIMPO DE FABRICA (PRISTINE)")
    print("=" * 68)
    print(f"  Arquivo do Banco : {DB_PATH}")
    print("  Proximo NSR      : #000000001 (Sequencia zerada)")
    print("-" * 68)
    print("  [TABELAS TRANSACIONAIS (ZERADAS)]")
    for t in tabelas_transacionais:
        print(f"    - {t:<26}: {contagens[t]}")
    print("-" * 68)
    print("  [CADASTROS BASE (ATIVOS)]")
    for t in ["empresas", "colaboradores", "usuarios", "rubricas_folha"]:
        print(f"    - {t:<26}: {contagens[t]}")
    print("-" * 68)
    print("  [CREDENCIAIS PRONTAS PARA USO]")
    print("    * Colaborador (5x2)   : colaborador@tangerino.com.br / colab123  (Victor Lacerda)")
    print("    * Colaborador (12x36) : carlos@tangerino.com.br      / carlos123 (Carlos Rocha)")
    print("    * Gestor RH / DP      : gestor@tangerino.com.br      / gestor123 (Mariana Costa)")
    print("    * Admin / Auditoria   : admin@tangerino.com.br       / admin123  (Super Admin)")
    print("=" * 68)


if __name__ == "__main__":
    reset_ambiente()
