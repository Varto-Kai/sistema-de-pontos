"""Domínio do Prontuário Digital GED & Custódia Documental (Sprint 3 — TASK-090)."""
import json
from datetime import datetime
from typing import List, Optional

from ..core.exceptions import BusinessRuleError, ForbiddenError, ResourceNotFoundError
from ..core.ports import DocumentosRepositoryPort
from ..core.storage import resolve_storage_path, save_file

VALID_DOCUMENT_CATEGORIES = {
    "CONTRATO",
    "ADMISSAO",
    "ATESTADO",
    "ESPELHO",
    "ADVERTENCIA",
    "ASO",
    "TERMO_LGPD",
    "OUTROS",
}


def listar_documentos_dominio(
    user: dict,
    repo: DocumentosRepositoryPort,
    colaborador_id: Optional[int] = None,
    categoria: Optional[str] = None,
    busca: Optional[str] = None,
) -> List[dict]:
    role = user.get("role")
    cat_filter = categoria.strip().upper() if categoria and categoria.strip() and categoria.strip().upper() != "TODOS" else None
    if cat_filter and cat_filter not in VALID_DOCUMENT_CATEGORIES:
        raise BusinessRuleError(
            f"Categoria inválida '{categoria}'. Permitidas: {sorted(VALID_DOCUMENT_CATEGORIES)}."
        )

    if role == "colaborador":
        meu_cid = int(user.get("colaborador_id") or -1)
        if colaborador_id is not None and int(colaborador_id) != meu_cid:
            raise ForbiddenError("Você só pode consultar documentos do seu próprio prontuário.")
        return repo.listar_documentos(
            colaborador_id=meu_cid,
            categoria=cat_filter,
            busca=busca,
            visivel_colaborador_only=True,
        )

    if role == "gestor":
        meu_cid = int(user.get("colaborador_id") or -1)
        liderados = repo.listar_liderados_gestor("gestor", meu_cid)
        equipe_ids = [int(c["id"]) for c in liderados]
        if colaborador_id is not None and int(colaborador_id) not in equipe_ids:
            raise ForbiddenError("Colaborador fora da sua equipe.")
        return repo.listar_documentos(
            colaborador_id=colaborador_id,
            colaborador_ids_escopo=equipe_ids,
            categoria=cat_filter,
            busca=busca,
            excluir_atestados_terceiros_cid=meu_cid,
        )

    return repo.listar_documentos(
        colaborador_id=colaborador_id,
        categoria=cat_filter,
        busca=busca,
    )


def preparar_download_documento_dominio(
    doc_id: int,
    user: dict,
    repo: DocumentosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    doc = repo.buscar_documento_por_id(doc_id)
    if not doc:
        raise ResourceNotFoundError("Documento não encontrado no prontuário.")

    role = user.get("role")
    meu_cid = user.get("colaborador_id")
    doc_cid = doc.get("colaborador_id")

    if role == "colaborador":
        if int(doc_cid or -1) != int(meu_cid or -2) or not bool(doc.get("visivel_colaborador")):
            raise ForbiddenError("Você não tem permissão para baixar este documento.")
    elif role == "gestor":
        if int(doc_cid or -1) != int(meu_cid or -2):
            if doc.get("colaborador_gestor_id") != meu_cid:
                raise ForbiddenError("Documento pertence a colaborador fora da sua equipe.")
            if doc.get("categoria") == "ATESTADO":
                raise ForbiddenError("Sigilo Médico LGPD Art. 11: atestados médicos são restritos ao RH/Admin.")

    safe_path = resolve_storage_path(doc["arquivo_caminho"])
    acao_audit = (
        "LEITURA_DADO_SENSIVEL"
        if doc.get("categoria") == "ATESTADO" and role == "admin"
        else "DOWNLOAD_DOCUMENTO_PRONTUARIO"
    )
    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao=acao_audit,
        tipo_recurso="documentos_prontuario",
        recurso_id=str(doc_id),
        detalhes=json.dumps({"categoria": doc.get("categoria"), "colaborador_id": doc_cid}),
        ip_origem=client_ip,
    )

    return {
        "path": safe_path,
        "arquivo_nome": doc["arquivo_nome"],
        "arquivo_mime": doc["arquivo_mime"],
    }


def upload_documento_prontuario_dominio(
    colaborador_id: int,
    categoria: str,
    titulo: str,
    visivel_colaborador: bool,
    file_bytes: bytes,
    filename: Optional[str],
    content_type: Optional[str],
    user: dict,
    repo: DocumentosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") != "admin":
        raise ForbiddenError("Upload manual no Prontuário Digital restrito ao Administrador / RH.")

    cat_norm = (categoria or "").strip().upper()
    if cat_norm not in VALID_DOCUMENT_CATEGORIES:
        raise BusinessRuleError(
            f"Categoria inválida '{categoria}'. Permitidas: {sorted(VALID_DOCUMENT_CATEGORIES)}."
        )

    titulo_clean = (titulo or "").strip()
    if len(titulo_clean) < 2:
        raise BusinessRuleError("Informe um título descritivo para o documento.")

    colab = repo.buscar_colaborador_por_id(int(colaborador_id))
    if not colab:
        raise ResourceNotFoundError(f"Colaborador ID {colaborador_id} não encontrado.")

    stored = save_file(
        content=file_bytes,
        original_filename=filename or "documento.pdf",
        content_type=content_type,
        subdir=f"colab_{colaborador_id}",
    )

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    doc = repo.criar_documento({
        "empresa_id": colab.get("empresa_id", 1),
        "colaborador_id": int(colaborador_id),
        "categoria": cat_norm,
        "titulo": titulo_clean,
        "arquivo_caminho": stored.arquivo_caminho,
        "arquivo_nome": stored.arquivo_nome,
        "arquivo_mime": stored.arquivo_mime,
        "arquivo_bytes": stored.arquivo_bytes,
        "hash_sha256": stored.hash_sha256,
        "visivel_colaborador": 1 if visivel_colaborador else 0,
        "criado_por_usuario_id": user.get("id"),
        "criado_em": now_iso,
    })

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="UPLOAD_DOCUMENTO_PRONTUARIO",
        tipo_recurso="documentos_prontuario",
        recurso_id=str(doc.get("id")),
        detalhes=json.dumps({
            "colaborador_id": int(colaborador_id),
            "categoria": cat_norm,
            "hash_sha256": stored.hash_sha256,
        }),
        ip_origem=client_ip,
    )
    return doc
