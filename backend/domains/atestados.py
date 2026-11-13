"""Domínio de Atestados Médicos e Afastamentos no PTRP com Event Sourcing & Sigilo LGPD (Sprint 1 — TASK-088)."""
import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from ..core.events import AggregateRoot, DomainEvent, EventStorePort
from ..core.exceptions import (
    BusinessRuleError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import AtestadosRepositoryPort
from ..core.storage import delete_file, read_file_bytes, save_file


class AtestadoAggregate(AggregateRoot):
    """Agregado Event-Sourced de Atestado Médico (stream `atestado-{id}`)."""

    def __init__(self, aggregate_id: int):
        super().__init__(aggregate_type="atestado", aggregate_id=str(aggregate_id))
        self.ajuste_id: Optional[int] = None
        self.colaborador_id: Optional[int] = None
        self.data_inicio: Optional[str] = None
        self.data_fim: Optional[str] = None
        self.horas_abono: int = 0
        self.cid: Optional[str] = None
        self.arquivo_id: Optional[int] = None
        self.status: str = "PENDENTE"

    def submeter(
        self,
        ajuste_id: int,
        colaborador_id: int,
        data_inicio: str,
        data_fim: str,
        horas_abono: int,
        cid: Optional[str],
        nome_medico: Optional[str],
        crm_medico: Optional[str],
        arquivo_id: Optional[int],
        justificativa: str,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="AtestadoSubmetido",
            payload={
                "atestado_id": int(self.aggregate_id),
                "ajuste_id": int(ajuste_id),
                "colaborador_id": int(colaborador_id),
                "data_inicio": data_inicio,
                "data_fim": data_fim,
                "horas_abono": int(horas_abono or 0),
                "cid": cid,
                "nome_medico": nome_medico,
                "crm_medico": crm_medico,
                "arquivo_id": arquivo_id,
                "justificativa": justificativa,
                "status": "PENDENTE",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def decidir(
        self,
        acao: str,
        aprovador_usuario_id: int,
        aprovado_por: str,
        justificativa_decisao: str,
        metadata: Optional[dict] = None,
    ) -> str:
        acao_norm = acao.strip().upper()
        if acao_norm not in ("APROVAR", "RECUSAR", "REJEITAR"):
            raise BusinessRuleError("Ação inválida. Use 'APROVAR' ou 'RECUSAR'.")
        if self.status != "PENDENTE":
            raise BusinessRuleError(f"Atestado já foi finalizado com status '{self.status}'.")

        novo_status = "APROVADO" if acao_norm == "APROVAR" else "RECUSADO"
        if novo_status == "RECUSADO" and len((justificativa_decisao or "").strip()) < 3:
            raise BusinessRuleError("Justificativa é obrigatória ao recusar um atestado médico.")

        self.raise_event(
            event_type="AtestadoDecidido",
            payload={
                "atestado_id": int(self.aggregate_id),
                "ajuste_id": self.ajuste_id,
                "status": novo_status,
                "aprovador_usuario_id": aprovador_usuario_id,
                "aprovado_por": aprovado_por,
                "justificativa_decisao": justificativa_decisao,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )
        return novo_status

    def on_atestadosubmetido(self, event: DomainEvent) -> None:
        p = event.payload
        self.ajuste_id = p.get("ajuste_id")
        self.colaborador_id = p.get("colaborador_id")
        self.data_inicio = p.get("data_inicio")
        self.data_fim = p.get("data_fim")
        self.horas_abono = int(p.get("horas_abono") or 0)
        self.cid = p.get("cid")
        self.arquivo_id = p.get("arquivo_id")
        self.status = p.get("status", "PENDENTE")

    def on_atestadodecidido(self, event: DomainEvent) -> None:
        self.status = event.payload["status"]


class DecidirAtestadoRequest(BaseModel):
    acao: str = Field(..., description="APROVAR ou RECUSAR")
    justificativa_decisao: str = Field("", max_length=500)


def _validate_date_iso(raw: str, label: str) -> str:
    val = (raw or "").strip()[:10]
    try:
        datetime.strptime(val, "%Y-%m-%d")
    except ValueError:
        raise BusinessRuleError(f"{label} deve estar no formato YYYY-MM-DD.")
    return val


def sanitize_atestado_lgpd(atestado: dict, user: dict) -> dict:
    """Aplica sigilo médico LGPD Art. 11: mascara CID e oculta anexo para gestor não-titular."""
    d = dict(atestado)
    role = user.get("role")
    is_owner = user.get("colaborador_id") is not None and int(user["colaborador_id"]) == int(d["colaborador_id"])

    if role == "gestor" and not is_owner:
        d["cid"] = None
        d["nome_medico"] = None
        d["crm_medico"] = None
        d["arquivo_id"] = None
        d["arquivo_nome"] = None
        d["arquivo_mime"] = None
        d["arquivo_caminho"] = None
        d["hash_sha256"] = None
        d["sigilo_medico_aplicado"] = True
    else:
        d.pop("arquivo_caminho", None)
        d["sigilo_medico_aplicado"] = False
    return d


def _assert_can_view_atestado(atestado: dict, user: dict) -> None:
    role = user.get("role")
    viewer_colab_id = user.get("colaborador_id")
    if role == "admin":
        return
    if viewer_colab_id is not None and int(viewer_colab_id) == int(atestado["colaborador_id"]):
        return
    if role == "gestor" and viewer_colab_id is not None and atestado.get("gestor_id") == viewer_colab_id:
        return
    raise ForbiddenError("Acesso não autorizado a este atestado médico.")


def submeter_atestado_dominio(
    user: dict,
    data_inicio: str,
    data_fim: str,
    justificativa: str,
    repo: AtestadosRepositoryPort,
    event_store: EventStorePort,
    colaborador_id: Optional[int] = None,
    horas_abono: int = 0,
    cid: Optional[str] = None,
    nome_medico: Optional[str] = None,
    crm_medico: Optional[str] = None,
    arquivo_bytes: Optional[bytes] = None,
    arquivo_nome: Optional[str] = None,
    arquivo_mime: Optional[str] = None,
    client_ip: str = "127.0.0.1",
) -> dict:
    di = _validate_date_iso(data_inicio, "data_inicio")
    df = _validate_date_iso(data_fim, "data_fim")
    if df < di:
        raise BusinessRuleError("Data de fim do atestado não pode ser anterior à data de início.")

    horas_val = int(horas_abono or 0)
    if horas_val < 0 or horas_val > 24:
        raise BusinessRuleError("horas_abono deve estar entre 0 e 24.")
    if di != df and horas_val > 0:
        raise BusinessRuleError("Abono parcial em horas aplica-se somente quando data_inicio == data_fim.")

    target_colab_id = colaborador_id or user.get("colaborador_id")
    if not target_colab_id:
        raise BusinessRuleError("Colaborador alvo é obrigatório para lançamento de atestado.")

    if user.get("role") != "admin" and int(target_colab_id) != int(user.get("colaborador_id") or -1):
        raise ForbiddenError("Colaboradores e gestores só podem submeter atestado para sua própria matrícula ou via RH.")

    colab = repo.buscar_colaborador_por_id(int(target_colab_id))
    if not colab:
        raise ResourceNotFoundError(f"Colaborador ID {target_colab_id} não encontrado.")

    justificativa_clean = (justificativa or "Atestado médico apresentado pelo colaborador.").strip()
    if len(justificativa_clean) < 3:
        justificativa_clean = "Atestado médico apresentado pelo colaborador."

    stored_path: Optional[str] = None
    arquivo_id: Optional[int] = None
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        if arquivo_bytes is not None:
            stored = save_file(
                content=arquivo_bytes,
                original_filename=arquivo_nome or "atestado.pdf",
                content_type=arquivo_mime,
                subdir=f"empresa_{colab.get('empresa_id', 1)}/colab_{colab['id']}/atestados",
            )
            stored_path = stored.arquivo_caminho
            arquivo_id = repo.inserir_documento_prontuario({
                "empresa_id": colab.get("empresa_id", 1),
                "colaborador_id": colab["id"],
                "categoria": "ATESTADO",
                "titulo": f"Atestado Médico ({di} a {df})",
                "arquivo_caminho": stored.arquivo_caminho,
                "arquivo_nome": stored.arquivo_nome,
                "arquivo_mime": stored.arquivo_mime,
                "arquivo_bytes": stored.arquivo_bytes,
                "hash_sha256": stored.hash_sha256,
                "visivel_colaborador": 1,
                "criado_por_usuario_id": user.get("id"),
                "criado_em": now_iso,
            })

        created = repo.inserir_ajuste_atestado(
            dados_ajuste={
                "colaborador_id": colab["id"],
                "data_ajuste": di,
                "justificativa": justificativa_clean,
                "motivo_legal": "Art. 473 CLT / Art. 60 Lei 8.213/91 - Atestado Médico",
                "status": "PENDENTE",
                "stream_version": 1,
            },
            detalhes_atestado={
                "data_inicio": di,
                "data_fim": df,
                "horas_abono": horas_val,
                "cid": cid.strip().upper() if cid and cid.strip() else None,
                "nome_medico": nome_medico.strip() if nome_medico and nome_medico.strip() else None,
                "crm_medico": crm_medico.strip() if crm_medico and crm_medico.strip() else None,
                "arquivo_id": arquivo_id,
            },
        )
        atestado_id = created["atestado_id"]
        ajuste_id = created["ajuste_id"]

        agg = AtestadoAggregate(atestado_id)
        agg.submeter(
            ajuste_id=ajuste_id,
            colaborador_id=colab["id"],
            data_inicio=di,
            data_fim=df,
            horas_abono=horas_val,
            cid=cid.strip().upper() if cid and cid.strip() else None,
            nome_medico=nome_medico.strip() if nome_medico and nome_medico.strip() else None,
            crm_medico=crm_medico.strip() if crm_medico and crm_medico.strip() else None,
            arquivo_id=arquivo_id,
            justificativa=justificativa_clean,
            metadata={"usuario_id": user.get("id"), "ip": client_ip},
        )
        event_store.append_to_stream(agg.stream_id, agg.get_uncommitted_events(), expected_version=0)
        agg.mark_changes_as_committed()

        repo.registrar_auditoria_lgpd(
            usuario_id=user.get("id"),
            acao="ATESTADO_SUBMETIDO",
            tipo_recurso="detalhes_atestado",
            recurso_id=str(atestado_id),
            detalhes=json.dumps({
                "ajuste_id": ajuste_id,
                "colaborador_id": colab["id"],
                "data_inicio": di,
                "data_fim": df,
                "arquivo_id": arquivo_id,
            }),
            ip_origem=client_ip,
        )
    except Exception:
        if stored_path:
            try:
                delete_file(stored_path)
            except Exception:
                pass
        raise

    detalhe = repo.buscar_atestado_por_id(atestado_id)
    return sanitize_atestado_lgpd(detalhe or created, user)


def listar_meus_atestados_dominio(
    user: dict,
    repo: AtestadosRepositoryPort,
) -> List[dict]:
    colab_id = user.get("colaborador_id")
    if not colab_id:
        return []
    rows = repo.listar_atestados_colaborador(int(colab_id))
    return [sanitize_atestado_lgpd(r, user) for r in rows]


def detalhar_atestado_dominio(
    atestado_id: int,
    user: dict,
    repo: AtestadosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> dict:
    row = repo.buscar_atestado_por_id(atestado_id)
    if not row:
        raise ResourceNotFoundError(f"Atestado ID {atestado_id} não encontrado.")
    _assert_can_view_atestado(row, user)

    is_owner = user.get("colaborador_id") is not None and int(user["colaborador_id"]) == int(row["colaborador_id"])
    if user.get("role") == "admin" or is_owner:
        repo.registrar_auditoria_lgpd(
            usuario_id=user.get("id"),
            acao="VISUALIZACAO_ATESTADO_MEDICO",
            tipo_recurso="detalhes_atestado",
            recurso_id=str(atestado_id),
            detalhes=json.dumps({"role": user.get("role"), "titular": is_owner}),
            ip_origem=client_ip,
        )

    return sanitize_atestado_lgpd(row, user)


def download_anexo_atestado_dominio(
    atestado_id: int,
    user: dict,
    repo: AtestadosRepositoryPort,
    client_ip: str = "127.0.0.1",
) -> tuple[bytes, str, str]:
    row = repo.buscar_atestado_por_id(atestado_id)
    if not row:
        raise ResourceNotFoundError(f"Atestado ID {atestado_id} não encontrado.")

    role = user.get("role")
    is_owner = user.get("colaborador_id") is not None and int(user["colaborador_id"]) == int(row["colaborador_id"])
    if role != "admin" and not is_owner:
        raise ForbiddenError(
            "Download de anexo médico é restrito ao RH (Admin) e ao próprio titular (LGPD Art. 11)."
        )

    if not row.get("arquivo_id") or not row.get("arquivo_caminho"):
        raise ResourceNotFoundError("Este atestado não possui anexo médico digitalizado.")

    content = read_file_bytes(row["arquivo_caminho"])
    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="DOWNLOAD_ANEXO_ATESTADO",
        tipo_recurso="documentos_prontuario",
        recurso_id=str(row["arquivo_id"]),
        detalhes=json.dumps({"atestado_id": atestado_id}),
        ip_origem=client_ip,
    )
    return content, row.get("arquivo_nome") or "atestado.pdf", row.get("arquivo_mime") or "application/pdf"


def decidir_atestado_dominio(
    atestado_id: int,
    req: DecidirAtestadoRequest,
    user: dict,
    repo: AtestadosRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    row = repo.buscar_atestado_por_id(atestado_id)
    if not row:
        raise ResourceNotFoundError(f"Atestado ID {atestado_id} não encontrado.")

    role = user.get("role")
    viewer_colab_id = user.get("colaborador_id")
    if role not in ("gestor", "admin"):
        raise ForbiddenError("Apenas gestores ou administradores podem decidir atestados.")
    if role == "gestor" and row.get("gestor_id") != viewer_colab_id:
        raise ForbiddenError("Gestor não possui autoridade sobre este colaborador.")
    if viewer_colab_id is not None and int(viewer_colab_id) == int(row["colaborador_id"]) and role != "admin":
        raise ForbiddenError("Conflito de interesse: você não pode aprovar o próprio atestado.")

    stream_id = f"atestado-{atestado_id}"
    events, version = event_store.load_stream(stream_id)
    agg = AtestadoAggregate(atestado_id)
    if events:
        agg.hydrate(events)
    else:
        agg.ajuste_id = row["ajuste_id"]
        agg.colaborador_id = row["colaborador_id"]
        agg.data_inicio = row["data_inicio"]
        agg.data_fim = row["data_fim"]
        agg.horas_abono = int(row.get("horas_abono") or 0)
        agg.status = row.get("status", "PENDENTE")

    aprovador_nome = user.get("colaborador_nome") or user.get("email") or f"Usuario {user['id']}"
    novo_status = agg.decidir(
        acao=req.acao,
        aprovador_usuario_id=int(user["id"]),
        aprovado_por=aprovador_nome,
        justificativa_decisao=req.justificativa_decisao,
        metadata={"usuario_id": user.get("id"), "ip": client_ip},
    )
    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=version)
    agg.mark_changes_as_committed()

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    repo.atualizar_status_atestado(
        ajuste_id=int(row["ajuste_id"]),
        status=novo_status,
        aprovado_por=aprovador_nome,
        aprovador_usuario_id=int(user["id"]),
        justificativa_decisao=req.justificativa_decisao,
        data_aprovacao=now_iso,
    )
    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao=f"ATESTADO_{novo_status}",
        tipo_recurso="detalhes_atestado",
        recurso_id=str(atestado_id),
        detalhes=json.dumps({
            "ajuste_id": row["ajuste_id"],
            "status": novo_status,
            "justificativa_decisao": req.justificativa_decisao,
        }),
        ip_origem=client_ip,
    )

    updated = repo.buscar_atestado_por_id(atestado_id)
    return sanitize_atestado_lgpd(updated or row, user)
