"""Domínio do Prontuário Digital GED & Custódia Documental (Sprint 3 — TASK-090)."""
import json
from datetime import datetime
from typing import List, Optional

from ..core.exceptions import BusinessRuleError, ForbiddenError, ResourceNotFoundError
from ..core.ports import DocumentosRepositoryPort
from ..core.events import EventStorePort
from ..core.storage import resolve_storage_path, save_file
from .ged import EnvelopeAssinaturaAggregate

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


def obter_categorias_permitidas(repo: DocumentosRepositoryPort) -> set[str]:
    """Retorna conjunto dinâmico de slugs de pastas configuradas somado às categorias legadas."""
    try:
        pastas = repo.listar_pastas()
        if pastas:
            slugs = {p["slug"].upper() for p in pastas}
            return VALID_DOCUMENT_CATEGORIES.union(slugs)
    except Exception:
        pass
    return VALID_DOCUMENT_CATEGORIES


def listar_documentos_dominio(
    user: dict,
    repo: DocumentosRepositoryPort,
    colaborador_id: Optional[int] = None,
    categoria: Optional[str] = None,
    busca: Optional[str] = None,
) -> List[dict]:
    role = user.get("role")
    cat_filter = categoria.strip().upper() if categoria and categoria.strip() and categoria.strip().upper() != "TODOS" else None
    categorias_validas = obter_categorias_permitidas(repo)
    if cat_filter and cat_filter not in categorias_validas:
        raise BusinessRuleError(
            f"Categoria/Pasta inválida '{categoria}'. Permitidas: {sorted(categorias_validas)}."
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
    role = user.get("role")
    colab_id_user = user.get("colaborador_id")
    if role not in ("admin", "gestor"):
        if role == "colaborador" and colab_id_user is not None and int(colaborador_id) == int(colab_id_user):
            pass
        else:
            raise ForbiddenError("Upload no Prontuário Digital restrito a Administradores, Gestores e ao próprio titular.")

    status_auditoria = "PENDENTE_RH" if role == "colaborador" else "APROVADO"

    cat_norm = (categoria or "").strip().upper()
    categorias_validas = obter_categorias_permitidas(repo)
    if cat_norm not in categorias_validas:
        raise BusinessRuleError(
            f"Categoria inválida '{categoria}'. Permitidas: {sorted(categorias_validas)}."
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
        "status_auditoria": status_auditoria,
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


def mover_ou_editar_documento_dominio(
    doc_id: int,
    user: dict,
    repo: DocumentosRepositoryPort,
    nova_categoria: Optional[str] = None,
    novo_titulo: Optional[str] = None,
    visivel_colaborador: Optional[bool] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Gerenciamento de documentos restrito a Administradores e Gestores.")

    doc = repo.buscar_documento_por_id(doc_id)
    if not doc:
        raise ResourceNotFoundError(f"Documento ID {doc_id} não encontrado.")

    updates = {}
    if nova_categoria:
        cat_norm = nova_categoria.strip().upper()
        permitidas = obter_categorias_permitidas(repo)
        if cat_norm not in permitidas:
            raise BusinessRuleError(f"Pasta/Categoria '{nova_categoria}' inválida. Permitidas: {sorted(permitidas)}.")
        updates["categoria"] = cat_norm

    if novo_titulo:
        clean_tit = novo_titulo.strip()
        if len(clean_tit) < 2:
            raise BusinessRuleError("O título do documento deve conter pelo menos 2 caracteres.")
        updates["titulo"] = clean_tit

    if visivel_colaborador is not None:
        updates["visivel_colaborador"] = bool(visivel_colaborador)

    updated_doc = repo.atualizar_documento(doc_id, updates)

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="MOVER_OU_EDITAR_DOCUMENTO",
        tipo_recurso="documentos_prontuario",
        recurso_id=str(doc_id),
        detalhes=json.dumps({"updates": updates, "categoria_anterior": doc.get("categoria")}),
        ip_origem=client_ip,
    )
    return updated_doc or {}


def excluir_documento_dominio(
    doc_id: int,
    user: dict,
    repo: DocumentosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") != "admin":
        raise ForbiddenError("Exclusão de documentos restrita ao Administrador / RH.")

    doc = repo.buscar_documento_por_id(doc_id)
    if not doc:
        raise ResourceNotFoundError(f"Documento ID {doc_id} não encontrado.")

    # Bloqueio estrito de custódia médica e histórico probatório (LGPD Art. 11 / Portaria 671)
    if (doc.get("categoria") or "").upper() == "ATESTADO":
        repo.registrar_auditoria_lgpd(
            usuario_id=user.get("id"),
            acao="TENTATIVA_EXCLUSAO_ATESTADO_BLOQUEADA",
            tipo_recurso="documentos_prontuario",
            recurso_id=str(doc_id),
            detalhes=json.dumps({"titulo": doc.get("titulo"), "motivo": "Bloqueio estrito de custódia médica LGPD Art. 11"}),
            ip_origem=client_ip,
        )
        raise BusinessRuleError("Documentos de saúde e atestados médicos sob custódia legal não podem ser excluídos fisicamente.")

    sucesso = repo.excluir_documento(doc_id)
    if not sucesso:
        raise BusinessRuleError("Não foi possível excluir o documento.")

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="EXCLUIR_DOCUMENTO_PRONTUARIO",
        tipo_recurso="documentos_prontuario",
        recurso_id=str(doc_id),
        detalhes=json.dumps({"titulo": doc.get("titulo"), "categoria": doc.get("categoria"), "colaborador_id": doc.get("colaborador_id")}),
        ip_origem=client_ip,
    )
    return {"sucesso": True, "mensagem": f"Documento '{doc.get('titulo')}' excluído com sucesso."}


def listar_pastas_dominio(user: dict, repo: DocumentosRepositoryPort) -> List[dict]:
    return repo.listar_pastas(empresa_id=1)


def criar_pasta_dominio(
    dados: dict,
    user: dict,
    repo: DocumentosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Criação de pastas do GED restrita a Administradores e Gestores.")

    slug = (dados.get("slug") or "").strip().lower()
    nome = (dados.get("nome") or "").strip()
    if not slug or not nome:
        raise BusinessRuleError("Identificador (slug) e nome da pasta são obrigatórios.")

    existente = repo.buscar_pasta_por_slug(slug)
    if existente:
        raise BusinessRuleError(f"Já existe uma pasta com o identificador '{slug}'.")

    pasta = repo.criar_pasta(dados)
    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="CRIAR_PASTA_GED",
        tipo_recurso="ged_configuracoes_pastas",
        recurso_id=str(pasta.get("id")),
        detalhes=json.dumps({"slug": slug, "nome": nome}),
        ip_origem=client_ip,
    )
    return pasta


def excluir_pasta_dominio(
    pasta_id: int,
    user: dict,
    repo: DocumentosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") != "admin":
        raise ForbiddenError("Exclusão de pastas restrita ao Administrador / RH.")

    pastas = repo.listar_pastas()
    pasta = next((p for p in pastas if p["id"] == pasta_id), None)
    if not pasta:
        raise ResourceNotFoundError(f"Pasta ID {pasta_id} não encontrada.")

    if pasta.get("total_documentos", 0) > 0:
        raise BusinessRuleError(
            f"Não é possível excluir a pasta '{pasta['nome']}' pois ela contém {pasta['total_documentos']} documento(s). Mova os documentos antes de excluir."
        )

    sucesso = repo.excluir_pasta(pasta_id)
    if not sucesso:
        raise BusinessRuleError("Falha ao excluir pasta.")

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="EXCLUIR_PASTA_GED",
        tipo_recurso="ged_configuracoes_pastas",
        recurso_id=str(pasta_id),
        detalhes=json.dumps({"slug": pasta.get("slug"), "nome": pasta.get("nome")}),
        ip_origem=client_ip,
    )
    return {"sucesso": True, "mensagem": f"Pasta '{pasta['nome']}' excluída com sucesso."}


def criar_envelope_para_documento_dominio(
    doc_id: int,
    titulo: str,
    signatarios: List[dict],
    prazo_limite: Optional[str],
    user: dict,
    repo: DocumentosRepositoryPort,
    event_store: Optional[EventStorePort] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Apenas Administradores e Gestores podem enviar documentos para assinatura.")

    doc = repo.buscar_documento_por_id(doc_id)
    if not doc:
        raise ResourceNotFoundError(f"Documento ID {doc_id} não encontrado no GED.")

    if not titulo or not titulo.strip():
        raise BusinessRuleError("O título do envelope é obrigatório.")
    if not signatarios:
        raise BusinessRuleError("Informe pelo menos um signatário para a coleta de assinaturas.")

    import uuid
    envelope_uuid = f"env-{uuid.uuid4().hex[:12]}"
    stream_id = f"ged_envelope-{envelope_uuid}"

    # 1. Validação de regras e emissão de evento no Aggregate Root (Event Sourcing ADR-006)
    agregado = EnvelopeAssinaturaAggregate(envelope_id=envelope_uuid)
    agregado.criar_envelope(
        titulo=titulo.strip(),
        categoria=doc.get("categoria", "GERAL"),
        empresa_id=doc.get("empresa_id", 1),
        criado_por_usuario_id=user.get("id", 1),
        documento_original_id=doc_id,
        hash_sha256_original=doc.get("hash_sha256") or "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        signatarios=signatarios,
        prazo_limite=prazo_limite,
        metadata={"ip_origem": client_ip, "criado_por_role": user.get("role")},
    )

    uncommitted = agregado.get_uncommitted_events()
    if event_store is not None and uncommitted:
        event_store.append_to_stream(
            stream_id=stream_id,
            events=uncommitted,
            expected_version=0,
        )
        agregado.mark_changes_as_committed()

    # 2. Projeção Relacional CQRS
    dados_envelope = {
        "stream_id": stream_id,
        "empresa_id": doc.get("empresa_id", 1),
        "titulo": titulo.strip(),
        "categoria": doc.get("categoria", "GERAL"),
        "status": "PENDENTE",
        "documento_original_id": doc_id,
        "criado_por_usuario_id": user.get("id", 1),
        "prazo_limite": prazo_limite,
        "hash_sha256_original": doc.get("hash_sha256"),
        "codigo_validacao": f"VAL-{uuid.uuid4().hex[:8].upper()}",
    }

    envelope = repo.criar_envelope(dados_envelope, signatarios)

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="ENVIAR_DOCUMENTO_ASSINATURA",
        tipo_recurso="ged_envelopes_read_model",
        recurso_id=str(envelope.get("id")),
        detalhes=json.dumps({
            "documento_id": doc_id,
            "titulo": titulo,
            "total_signatarios": len(signatarios),
            "stream_id": stream_id,
        }),
        ip_origem=client_ip,
    )
    return envelope


def listar_envelopes_dominio(
    user: dict,
    repo: DocumentosRepositoryPort,
    status: Optional[str] = None,
) -> List[dict]:
    return repo.listar_envelopes(empresa_id=1, status=status)


def obter_arvore_canonica_ged_dominio(
    user: dict,
    repo: DocumentosRepositoryPort,
) -> dict:
    """Retorna projeção de árvore canônica estrutural (Unidade > Setor > Colaborador > Subpastas)."""
    arvore = repo.obter_arvore_canonica(user)
    return {"arvore": arvore}

