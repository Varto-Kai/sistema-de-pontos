#!/usr/bin/env python3
"""
Utilitário de Recuperação de Emergência (Break-Glass CLI) — Kairós IAM.

Executável exclusivamente no terminal do servidor com acesso local ao banco de dados
para injetar, reativar ou redefinir credenciais de um administrador corporativo
caso ambos os administradores percam acesso simultaneamente.
Grava registro compulsório e imutável em `auditoria_lgpd`.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.security import SecurityEngine
from backend.database import get_db_connection, init_db
from backend.domains.identidade import validar_forca_senha


def executar_break_glass(
    email: str,
    senha: str,
    motivo: str = "Recuperação de Emergência Break-Glass CLI",
) -> dict:
    email_norm = (email or "").strip().lower()
    if not email_norm or "@" not in email_norm:
        raise ValueError("E-mail corporativo inválido para recuperação Break-Glass.")

    validar_forca_senha(senha, senha)

    senha_hash = SecurityEngine.hash_password(senha)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, role, ativo FROM usuarios WHERE LOWER(email) = ?", (email_norm,))
        existing = cur.fetchone()

        if existing:
            user_id = existing["id"]
            cur.execute(
                """
                UPDATE usuarios
                SET senha_hash = ?, role = 'admin', ativo = 1, termo_lgpd_aceito = 1
                WHERE id = ?
                """,
                (senha_hash, user_id),
            )
            operacao = "REATIVACAO_REDEFINICAO_ADMIN"
        else:
            cur.execute("SELECT id FROM colaboradores WHERE LOWER(email) = ?", (email_norm,))
            colab = cur.fetchone()
            colab_id = colab["id"] if colab else None
            cur.execute(
                """
                INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, ativo, criado_em)
                VALUES (?, ?, ?, 'admin', 1, 1, ?)
                """,
                (colab_id, email_norm, senha_hash, now_str),
            )
            user_id = int(cur.lastrowid)
            operacao = "CRIACAO_EMERGENCIAL_ADMIN"

        detalhes = json.dumps(
            {
                "email": email_norm,
                "operacao": operacao,
                "motivo": motivo,
                "origem": "CLI_BREAK_GLASS",
            }
        )
        cur.execute(
            """
            INSERT INTO auditoria_lgpd (usuario_id, acao, tipo_recurso, recurso_id, detalhes, ip_origem, criado_em)
            VALUES (?, 'BREAK_GLASS_EMERGENCY_ADMIN', 'usuarios', ?, ?, '127.0.0.1', ?)
            """,
            (user_id, str(user_id), detalhes, now_str),
        )
        conn.commit()
        return {
            "sucesso": True,
            "usuario_id": user_id,
            "email": email_norm,
            "role": "admin",
            "operacao": operacao,
            "timestamp": now_str,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kairós IAM — Utilitário de Recuperação de Emergência (Break-Glass Admin)"
    )
    parser.add_argument("--email", required=True, help="E-mail do administrador a restaurar/provisionar")
    parser.add_argument("--senha", required=True, help="Nova senha forte (mín. 8 chars, maiúscula, minúscula e número)")
    parser.add_argument(
        "--motivo",
        default="Recuperação de Emergência Break-Glass CLI",
        help="Justificativa auditável para trilha LGPD",
    )
    args = parser.parse_args()

    try:
        init_db()
        res = executar_break_glass(email=args.email, senha=args.senha, motivo=args.motivo)
        print("=" * 72)
        print("[KAIRÓS BREAK-GLASS] Credencial Administrativa Restaurada com Sucesso")
        print(f"  ID Usuário : {res['usuario_id']}")
        print(f"  E-mail     : {res['email']}")
        print(f"  Operação   : {res['operacao']}")
        print(f"  Auditoria  : BREAK_GLASS_EMERGENCY_ADMIN gravada em {res['timestamp']}")
        print("=" * 72)
        return 0
    except Exception as exc:
        print(f"[ERRO BREAK-GLASS] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
