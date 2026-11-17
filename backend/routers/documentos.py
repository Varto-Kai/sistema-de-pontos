"""Controlador REST — Prontuário Digital GED & Custódia Documental (Sprint 3 — TASK-090)."""
import os
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse

from ..core.exceptions import ResourceNotFoundError
from ..core.ports import DocumentosRepositoryPort
from ..core.events import EventStorePort
from ..domains.documentos import (
    criar_envelope_para_documento_dominio,
    criar_pasta_dominio,
    excluir_documento_dominio,
    excluir_pasta_dominio,
    listar_documentos_dominio,
    listar_envelopes_dominio,
    listar_pastas_dominio,
    mover_ou_editar_documento_dominio,
    obter_arvore_canonica_ged_dominio,
    preparar_download_documento_dominio,
    upload_documento_prontuario_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_current_user,
    get_documentos_repo,
    get_event_store_repo,
    require_role,
)

router = APIRouter(prefix="/api/documentos", tags=["Prontuário Digital GED"])


@router.get("/arvore")
def obter_arvore_ged(
    user: dict = Depends(get_current_user),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return obter_arvore_canonica_ged_dominio(user=user, repo=repo)



@router.get("/pastas")
def listar_pastas(
    user: dict = Depends(get_current_user),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return listar_pastas_dominio(user=user, repo=repo)


@router.post("/pastas", status_code=201)
def criar_pasta(
    dados: dict,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return criar_pasta_dominio(
        dados=dados,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.delete("/pastas/{pasta_id}")
def excluir_pasta(
    pasta_id: int,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return excluir_pasta_dominio(
        pasta_id=pasta_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/{doc_id}/enviar-assinatura", status_code=201)
def enviar_documento_para_assinatura(
    doc_id: int,
    dados: dict,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return criar_envelope_para_documento_dominio(
        doc_id=doc_id,
        titulo=dados.get("titulo", ""),
        signatarios=dados.get("signatarios", []),
        prazo_limite=dados.get("prazo_limite"),
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.get("/envelopes")
def listar_envelopes_ged(
    status: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return listar_envelopes_dominio(user=user, repo=repo, status=status)


@router.patch("/{doc_id}")
def editar_ou_mover_documento(
    doc_id: int,
    dados: dict,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return mover_ou_editar_documento_dominio(
        doc_id=doc_id,
        user=user,
        repo=repo,
        nova_categoria=dados.get("categoria"),
        novo_titulo=dados.get("titulo"),
        visivel_colaborador=dados.get("visivel_colaborador"),
        client_ip=extract_client_ip(request),
    )


@router.delete("/{doc_id}")
def excluir_documento(
    doc_id: int,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: DocumentosRepositoryPort = Depends(get_documentos_repo),
):
    return excluir_documento_dominio(
        doc_id=doc_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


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
    user: dict = Depends(require_role(["admin", "gestor"])),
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
