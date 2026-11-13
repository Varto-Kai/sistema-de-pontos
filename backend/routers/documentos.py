"""Controlador REST — Prontuário Digital GED & Custódia Documental (Sprint 3 — TASK-090)."""
import os
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse

from ..core.exceptions import ResourceNotFoundError
from ..core.ports import DocumentosRepositoryPort
from ..domains.documentos import (
    listar_documentos_dominio,
    preparar_download_documento_dominio,
    upload_documento_prontuario_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_current_user,
    get_documentos_repo,
    require_role,
)

router = APIRouter(prefix="/api/documentos", tags=["Prontuário Digital GED"])


@router.get("")
def listar_documentos(
    colaborador_id: Optional[int] = Query(None),
    categoria: Optional[str] = Query(None),
    busca: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return listar_documentos_dominio(
        user=user,
        repo=repo,
        colaborador_id=colaborador_id,
        categoria=categoria,
        busca=busca,
    )


@router.get("/{doc_id}/download")
def download_documento(
    doc_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    info = preparar_download_documento_dominio(
        doc_id=doc_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
    if not os.path.isfile(info["path"]):
        raise ResourceNotFoundError("Arquivo físico não encontrado no prontuário.")
    return FileResponse(
        path=info["path"],
        media_type=info["arquivo_mime"],
        filename=info["arquivo_nome"],
    )


@router.post("/upload", status_code=201)
async def upload_documento(
    request: Request,
    colaborador_id: int = Form(...),
    categoria: str = Form(...),
    titulo: str = Form(...),
    visivel_colaborador: bool = Form(True),
    arquivo: UploadFile = File(...),
    user: dict = Depends(require_role(["admin"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    content = await arquivo.read()
    return upload_documento_prontuario_dominio(
        colaborador_id=colaborador_id,
        categoria=categoria,
        titulo=titulo,
        visivel_colaborador=visivel_colaborador,
        file_bytes=content,
        filename=arquivo.filename,
        content_type=arquivo.content_type,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
