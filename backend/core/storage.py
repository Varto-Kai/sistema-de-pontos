import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from typing import Optional

from .exceptions import BusinessRuleError, ForbiddenError, ResourceNotFoundError

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "application/octet-stream",
}

_EXT_TO_DEFAULT_MIME = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}


@dataclass(frozen=True)
class StoredFileResult:
    arquivo_caminho: str
    arquivo_nome: str
    arquivo_mime: str
    arquivo_bytes: int
    hash_sha256: str


def get_storage_root() -> str:
    """Resolve dinamicamente a raiz de armazenamento do prontuário digital."""
    raw = os.getenv("STORAGE_PATH", "./storage/prontuario")
    return os.path.abspath(raw)


def sanitize_filename(filename: Optional[str]) -> str:
    """Normaliza o nome do arquivo removendo componentes de diretório e caracteres inseguros."""
    base = os.path.basename((filename or "documento.pdf").replace("\\", "/"))
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    if not cleaned:
        return "documento.pdf"
    return cleaned[:120]


def validate_upload(
    content: bytes,
    filename: Optional[str],
    content_type: Optional[str] = None,
) -> tuple[str, str]:
    """Valida tamanho, extensão e MIME type permitidos antes de persistir no disco."""
    if not content:
        raise BusinessRuleError("Arquivo enviado está vazio.")
    if len(content) > MAX_FILE_BYTES:
        raise BusinessRuleError("Arquivo excede o limite máximo de 10 MB.")

    safe_name = sanitize_filename(filename)
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise BusinessRuleError(
            "Formato de arquivo não permitido. Utilize apenas PDF, PNG, JPG ou JPEG."
        )

    mime_clean = (content_type or "").split(";", 1)[0].strip().lower()
    if mime_clean and mime_clean not in ALLOWED_MIME_TYPES:
        raise BusinessRuleError(
            f"Tipo MIME não suportado ({mime_clean}). Envie PDF, PNG ou JPEG."
        )

    effective_mime = (
        mime_clean
        if mime_clean and mime_clean != "application/octet-stream"
        else _EXT_TO_DEFAULT_MIME[ext]
    )
    return safe_name, effective_mime


def resolve_storage_path(relative_path: str) -> str:
    """Resolve caminho relativo com proteção estrita contra path traversal."""
    if not relative_path or not isinstance(relative_path, str):
        raise ForbiddenError("Caminho de arquivo inválido.")

    normalized = relative_path.replace("\\", "/").lstrip("/")
    if ".." in normalized.split("/"):
        raise ForbiddenError("Tentativa de acesso fora do diretório autorizado bloqueada.")

    base_abs = get_storage_root()
    target_abs = os.path.abspath(os.path.join(base_abs, normalized))
    if os.path.commonpath([base_abs, target_abs]) != base_abs or target_abs == base_abs:
        raise ForbiddenError("Caminho fora do escopo do prontuário digital.")
    return target_abs


def save_file(
    content: bytes,
    original_filename: Optional[str],
    content_type: Optional[str] = None,
    subdir: str = "geral",
) -> StoredFileResult:
    """Grava arquivo validado no filesystem e retorna metadados com SHA-256."""
    safe_name, effective_mime = validate_upload(content, original_filename, content_type)
    clean_subdir = "/".join(
        re.sub(r"[^A-Za-z0-9._-]", "_", seg)
        for seg in subdir.replace("\\", "/").split("/")
        if seg and seg not in {".", ".."}
    ) or "geral"

    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    relative_path = f"{clean_subdir}/{unique_name}"
    target_abs = resolve_storage_path(relative_path)
    os.makedirs(os.path.dirname(target_abs), exist_ok=True)

    with open(target_abs, "wb") as f:
        f.write(content)

    digest = hashlib.sha256(content).hexdigest()
    return StoredFileResult(
        arquivo_caminho=relative_path,
        arquivo_nome=safe_name,
        arquivo_mime=effective_mime,
        arquivo_bytes=len(content),
        hash_sha256=digest,
    )


def read_file_bytes(relative_path: str) -> bytes:
    """Lê bytes de um arquivo do prontuário validando existência e confinamento."""
    target_abs = resolve_storage_path(relative_path)
    if not os.path.isfile(target_abs):
        raise ResourceNotFoundError("Arquivo físico não encontrado no armazenamento.")
    with open(target_abs, "rb") as f:
        return f.read()


def delete_file(relative_path: str) -> bool:
    """Remove arquivo físico do armazenamento quando aplicável."""
    target_abs = resolve_storage_path(relative_path)
    if os.path.isfile(target_abs):
        os.remove(target_abs)
        return True
    return False
