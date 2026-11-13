"""Controlador REST — Admissão Digital Tokenizada (Sprint 3 — TASK-090)."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from starlette.datastructures import UploadFile as StarletteUploadFile

from ..core.exceptions import BusinessRuleError
from ..core.ports import AdmissoesRepositoryPort, EmailSenderPort, IdentidadeRepositoryPort
from ..domains.admissoes import (
    CriarAdmissaoRequest,
    EfetivarAdmissaoRequest,
    consultar_admissao_publica_dominio,
    criar_admissao_dominio,
    efetivar_admissao_dominio,
    listar_admissoes_dominio,
    submeter_admissao_publica_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_admissoes_repo,
    get_email_sender,
    get_identidade_repo,
    require_role,
)

router = APIRouter(prefix="/api/admissoes", tags=["Admissão Digital"])


@router.get("")
def listar_admissoes(
    status: Optional[str] = Query(None),
    user: dict = Depends(require_role(["admin"])),
    repo: AdmissoesRepositoryPort = Depends(get_admissoes_repo),
):
    return listar_admissoes_dominio(user=user, repo=repo, status=status)


@router.post("", status_code=201)
def criar_admissao(
    req: CriarAdmissaoRequest,
    request: Request,
    user: dict = Depends(require_role(["admin"])),
    repo: AdmissoesRepositoryPort = Depends(get_admissoes_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return criar_admissao_dominio(
        req=req,
        user=user,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request),
    )


@router.get("/publico/{token}")
def consultar_admissao_publica(
    token: str,
    request: Request,
    repo: AdmissoesRepositoryPort = Depends(get_admissoes_repo),
):
    return consultar_admissao_publica_dominio(
        raw_token=token,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/publico/{token}/submeter")
async def submeter_admissao_publica(
    token: str,
    request: Request,
    repo: AdmissoesRepositoryPort = Depends(get_admissoes_repo),
):
    content_type = (request.headers.get("content-type") or "").lower()
    arquivos: List[dict] = []

    if "application/json" in content_type:
        body = await request.json()
        if not isinstance(body, dict) or not body.get("cpf"):
            raise BusinessRuleError("Informe o CPF para concluir o envio pré-admissional.")
        cpf = str(body.get("cpf", ""))
        data_nascimento = body.get("data_nascimento")
        telefone = body.get("telefone")
        pis = body.get("pis")
        endereco = body.get("endereco")
        dados_bancarios = body.get("dados_bancarios")
    else:
        form = await request.form()
        cpf = str(form.get("cpf") or "")
        if not cpf:
            raise BusinessRuleError("Informe o CPF para concluir o envio pré-admissional.")
        data_nascimento = str(form.get("data_nascimento") or "") or None
        telefone = str(form.get("telefone") or "") or None
        pis = str(form.get("pis") or "") or None
        endereco = str(form.get("endereco") or "") or None
        dados_bancarios = str(form.get("dados_bancarios") or "") or None

        label_map = {
            "documento_identidade": "Documento de Identificação (RG/CNH)",
            "comprovante_residencia": "Comprovante de Residência",
            "carteira_trabalho": "Carteira de Trabalho / PIS",
        }
        for field_name, value in form.multi_items():
            if isinstance(value, StarletteUploadFile) or (hasattr(value, "read") and hasattr(value, "filename")):
                raw_bytes = await value.read()
                if raw_bytes:
                    arquivos.append({
                        "titulo": label_map.get(field_name, field_name.replace("_", " ").title()),
                        "filename": getattr(value, "filename", "documento.pdf"),
                        "content_type": getattr(value, "content_type", None),
                        "content": raw_bytes,
                    })

    return submeter_admissao_publica_dominio(
        raw_token=token,
        cpf=cpf,
        data_nascimento=data_nascimento,
        telefone=telefone,
        pis=pis,
        endereco=endereco,
        dados_bancarios=dados_bancarios,
        arquivos=arquivos,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/{processo_id}/efetivar")
def efetivar_admissao(
    processo_id: int,
    request: Request,
    req: Optional[EfetivarAdmissaoRequest] = None,
    user: dict = Depends(require_role(["admin"])),
    repo: AdmissoesRepositoryPort = Depends(get_admissoes_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return efetivar_admissao_dominio(
        processo_id=processo_id,
        req=req or EfetivarAdmissaoRequest(),
        user=user,
        repo=repo,
        identidade_repo=identidade_repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request),
    )
