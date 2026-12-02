"""
Testes automatizados para o utilitário de auto-geração defensiva de KAIROS_SECRET_KEY (TASK-141).
Garante que a inicialização do Docker nunca falhe por esquecimento de preenchimento de chave.
"""
from pathlib import Path
from scripts.ensure_secret_key import ensure_kairos_secret_key


def test_ensure_secret_key_creates_env_if_missing(tmp_path):
    temp_env = tmp_path / ".env"
    temp_example = tmp_path / ".env.example"
    temp_example.write_text("ENVIRONMENT=production\nKAIROS_SECRET_KEY=\n", encoding="utf-8")

    key = ensure_kairos_secret_key(target_env=temp_env, example_env=temp_example)
    assert len(key) == 64
    assert temp_env.exists()
    content = temp_env.read_text(encoding="utf-8")
    assert f"KAIROS_SECRET_KEY={key}" in content


def test_ensure_secret_key_preserves_existing_valid_key(tmp_path):
    temp_env = tmp_path / ".env"
    existing_key = "minha-chave-customizada-com-mais-de-32-caracteres-de-seguranca"
    temp_env.write_text(f"ENVIRONMENT=production\nKAIROS_SECRET_KEY={existing_key}\n", encoding="utf-8")

    key = ensure_kairos_secret_key(target_env=temp_env)
    assert key == existing_key
    content = temp_env.read_text(encoding="utf-8")
    assert f"KAIROS_SECRET_KEY={existing_key}" in content


def test_ensure_secret_key_fills_empty_key(tmp_path):
    temp_env = tmp_path / ".env"
    temp_env.write_text("ENVIRONMENT=production\nKAIROS_SECRET_KEY=\nPOSTGRES_USER=postgres\n", encoding="utf-8")

    key = ensure_kairos_secret_key(target_env=temp_env)
    assert len(key) == 64
    content = temp_env.read_text(encoding="utf-8")
    assert f"KAIROS_SECRET_KEY={key}" in content
    assert "POSTGRES_USER=postgres" in content
