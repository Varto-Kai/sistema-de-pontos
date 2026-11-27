#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script utilitário para auto-geração defensiva de KAIROS_SECRET_KEY no .env
Garante que antes de subir os contêineres Docker em produção exista uma chave
criptográfica forte (64 caracteres hexadecimais), sem quebrar as regras de segurança.
"""
import os
import secrets
from pathlib import Path

ENV_PATH = Path(".env")
EXAMPLE_PATH = Path(".env.example")


def ensure_kairos_secret_key(target_env: Path = ENV_PATH, example_env: Path = EXAMPLE_PATH) -> str:
    """
    Verifica se KAIROS_SECRET_KEY existe e é segura no arquivo .env.
    Se o .env não existir, cria a partir de .env.example.
    Se a chave estiver vazia ou ausente, gera um token seguro de 32 bytes (64 hex).
    Retorna a chave garantida.
    """
    if not target_env.exists():
        if example_env.exists():
            content = example_env.read_text(encoding="utf-8")
        else:
            content = "ENVIRONMENT=production\n"
        target_env.write_text(content, encoding="utf-8")

    lines = target_env.read_text(encoding="utf-8").splitlines()
    key_found = False
    generated_key = None
    new_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("KAIROS_SECRET_KEY="):
            key_found = True
            current_val = stripped.split("=", 1)[1].strip().strip('"').strip("'")
            if not current_val:
                generated_key = secrets.token_hex(32)
                new_lines.append(f"KAIROS_SECRET_KEY={generated_key}")
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)

    if not key_found:
        generated_key = secrets.token_hex(32)
        new_lines.append(f"KAIROS_SECRET_KEY={generated_key}")

    if generated_key:
        target_env.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        return generated_key

    # Se já existia valor válido, retorna ele
    for line in new_lines:
        if line.strip().startswith("KAIROS_SECRET_KEY="):
            return line.strip().split("=", 1)[1].strip().strip('"').strip("'")

    return ""


if __name__ == "__main__":
    key = ensure_kairos_secret_key()
    print("KAIROS_SECRET_KEY verificada e pronta no arquivo .env.")
