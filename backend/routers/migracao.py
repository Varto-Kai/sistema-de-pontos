"""
Controlador REST — Motor de Migração e Carga Cadastral (Solides Ponto ETL).
"""
from fastapi import APIRouter, Depends, File, Request, UploadFile

from ..core.ports import IdentidadeRepositoryPort, MigracaoRepositoryPort
from ..domains.migracao import processar_arquivo_solides
from .dependencies import (
    extract_client_ip,
    get_identidade_repo,
    get_migracao_repo,
    require_role,
)

router = APIRouter()


@router.post("/api/admin/migracao/solides")
async def importar_planilha_solides(
    request: Request,
    arquivo: UploadFile = File(...),
    admin_user: dict = Depends(require_role(["admin"])),
    migracao_repo: MigracaoRepositoryPort = Depends(get_migracao_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
):
    file_bytes = await arquivo.read()
    nome_arquivo = arquivo.filename or "solides_export.csv"
    return processar_arquivo_solides(
        file_bytes=file_bytes,
        nome_arquivo=nome_arquivo,
        migracao_repo=migracao_repo,
        identidade_repo=identidade_repo,
        admin_user_id=admin_user["id"],
        client_ip=extract_client_ip(request),
    )
