"""
Serviço de registro externo de erros críticos da batida de ponto (LGPD-safe).

Grava relatórios estruturados em arquivo no disco (`logs/ponto_errors.log`)
fora do banco de dados, garantindo rastreabilidade mesmo quando o banco
estiver indisponível, sem jamais registrar dados sensíveis (CPF completo,
foto facial, senhas ou tokens).
"""
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from typing import Any, Optional

MENSAGEM_ERRO_OFICIAL_PONTO = "Algo deu errado. Tente novamente."

_SENSITIVE_KEYS = {
    "foto_base64",
    "foto_referencia_base64",
    "senha",
    "password",
    "token",
    "token_hash",
    "authorization",
}

_DEFAULT_LOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "logs",
    "ponto_errors.log",
)


class ErroGravacaoOficialPonto(Exception):
    """Erro levantado quando a gravação do registro oficial do ponto falha."""

    def __init__(self, codigo_erro: str, mensagem_usuario: str = MENSAGEM_ERRO_OFICIAL_PONTO):
        self.codigo_erro = codigo_erro
        self.mensagem_usuario = mensagem_usuario
        super().__init__(f"{mensagem_usuario} (Código: {codigo_erro})")


def _mascarar_cpf(valor: Any) -> str:
    digits = "".join(ch for ch in str(valor or "") if ch.isdigit())
    if len(digits) == 11:
        return f"***.{digits[3:6]}.{digits[6:9]}-**"
    return "***"


def _sanitizar_contexto(obj: Any) -> Any:
    if isinstance(obj, dict):
        limpo = {}
        for k, v in obj.items():
            key_lower = str(k).lower()
            if key_lower in _SENSITIVE_KEYS:
                continue
            if "cpf" in key_lower:
                limpo[k] = _mascarar_cpf(v)
            else:
                limpo[k] = _sanitizar_contexto(v)
        return limpo
    if isinstance(obj, list):
        return [_sanitizar_contexto(item) for item in obj]
    return obj


def _obter_logger_arquivo(log_path: str) -> logging.Logger:
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    logger_name = f"kairos.ponto_errors.{os.path.abspath(log_path)}"
    file_logger = logging.getLogger(logger_name)
    file_logger.setLevel(logging.ERROR)
    file_logger.propagate = False

    if not file_logger.handlers:
        handler = RotatingFileHandler(
            log_path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        file_logger.addHandler(handler)
    return file_logger


def registrar_erro_ponto(
    erro: Exception,
    colaborador_id: Optional[int] = None,
    contexto: Optional[dict] = None,
    log_path: Optional[str] = None,
) -> str:
    """
    Grava o relatório interno de erro fora do banco e retorna um código curto
    de referência (`ERR-XXXXXX`) para suporte/RH.
    """
    codigo_erro = f"ERR-{uuid.uuid4().hex[:6].upper()}"
    target_path = log_path or _DEFAULT_LOG_PATH
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "codigo_erro": codigo_erro,
        "colaborador_id": colaborador_id,
        "tipo_erro": type(erro).__name__,
        "mensagem_tecnica": str(erro),
        "contexto": _sanitizar_contexto(contexto or {}),
    }
    try:
        file_logger = _obter_logger_arquivo(target_path)
        file_logger.error(json.dumps(payload, ensure_ascii=False))
    except Exception:
        logging.getLogger(__name__).exception(
            "Falha ao escrever relatório externo de erro (%s)", codigo_erro
        )
    return codigo_erro
