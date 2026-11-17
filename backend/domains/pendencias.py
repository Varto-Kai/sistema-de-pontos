"""Domínio / BFF da Central de Pendências do Gestor & RH (Sprint 1 — TASK-088)."""
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field

from ..core.events import EventStorePort, OptimisticConcurrencyError
from ..core.exceptions import BusinessRuleError, DomainError, ForbiddenError
from ..core.ports import (
    AtestadosRepositoryPort,
    EscalasProjectionPort,
    FeriasRepositoryPort,
    PendenciasRepositoryPort,
    PtrpRepositoryPort,
)
from .atestados import DecidirAtestadoRequest, decidir_atestado_dominio
from .escalas import SolicitacaoEscalaAggregate, homologar_solicitacao_escala_dominio
from .ferias import DecidirFeriasRequest, decidir_ferias_dominio
from .ptrp import processar_decisao_ajuste

VALID_PENDENCIA_TIPOS = {"AJUSTE", "ATESTADO", "INCONSISTENCIA", "ESCALA", "FERIAS"}


class ItemPendenciaLote(BaseModel):
    tipo: str = Field(..., description="AJUSTE, ATESTADO, INCONSISTENCIA, ESCALA ou FERIAS")
    id: int = Field(..., gt=0)
    justificativa: Optional[str] = Field(None, max_length=500)


class ProcessarLotePendenciasRequest(BaseModel):
    itens: List[ItemPendenciaLote] = Field(..., min_length=1, max_length=100)
    acao: str = Field("APROVAR", description="APROVAR ou RECUSAR")
    justificativa_decisao: str = Field(
        "Processado via Central de Pendências.", max_length=500
    )


def _scope_colaboradores_ids(user: dict, repo: PendenciasRepositoryPort) -> Optional[List[int]]:
    role = user.get("role")
    if role not in ("gestor", "admin"):
        raise ForbiddenError("A Central de Pendências é restrita a Gestores e Administradores.")
    if role == "admin":
        return None
    viewer_cid = user.get("colaborador_id")
    liderados = repo.listar_liderados_gestor("gestor", viewer_cid)
    return [int(c["id"]) for c in liderados if int(c["id"]) != int(viewer_cid or -1)]


def listar_pendencias_dominio(
    user: dict,
    repo: PendenciasRepositoryPort,
    tipo: Optional[str] = None,
    departamento: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    liderados_ids = _scope_colaboradores_ids(user, repo)
    tipo_filter = tipo.strip().upper() if tipo and tipo.strip() and tipo.strip().upper() != "TODOS" else None
    if tipo_filter and tipo_filter not in VALID_PENDENCIA_TIPOS:
        raise BusinessRuleError(
            f"Tipo de pendência inválido '{tipo}'. Permitidos: {sorted(VALID_PENDENCIA_TIPOS)}."
        )

    dept_filter = (
        departamento.strip().lower()
        if departamento and departamento.strip() and departamento.strip().upper() != "TODOS"
        else None
    )

    # Fetch até max_fetch por origem para montar BFF ordenado e contadores exatos do escopo
    fetch_cap = max(200, limit + offset)
    role = user.get("role")

    itens: List[dict[str, Any]] = []

    for aj in repo.listar_ajustes_pendentes(liderados_ids=liderados_ids, limit=fetch_cap, offset=0):
        if dept_filter and (aj.get("departamento") or "").strip().lower() != dept_filter:
            continue

        tem_foto_marcacao = bool(aj.get("marcacao_id") and aj.get("marcacao_tem_foto"))
        tem_anexo_ajuste = bool(aj.get("anexo_nome"))
        if tem_foto_marcacao:
            tem_anexo = True
            tipo_anexo = "FOTO_FACIAL"
            miniatura_url = f"/api/marcacoes/{aj['marcacao_id']}/comprovante-visual"
        elif tem_anexo_ajuste:
            tem_anexo = True
            tipo_anexo = "COMPROVANTE"
            miniatura_url = f"/api/ajustes/{aj['id']}/anexo"
        else:
            tem_anexo = False
            tipo_anexo = "NENHUM"
            miniatura_url = None

        itens.append({
            "tipo": "AJUSTE",
            "id": int(aj["id"]),
            "colaborador_id": int(aj["colaborador_id"]),
            "colaborador_nome": aj.get("colaborador_nome"),
            "colaborador_matricula": aj.get("colaborador_matricula"),
            "departamento": aj.get("departamento"),
            "cargo": aj.get("cargo"),
            "titulo": f"Ajuste de Ponto ({aj.get('tipo_ajuste')})",
            "descricao": aj.get("justificativa") or aj.get("motivo_legal") or "Solicitação de ajuste",
            "data_referencia": aj.get("data_ajuste"),
            "horario_novo": aj.get("hora_ajuste"),
            "status": aj.get("status", "PENDENTE"),
            "criado_em": aj.get("data_ajuste"),
            "sigilo_medico": False,
            "tem_anexo": tem_anexo,
            "tipo_anexo": tipo_anexo,
            "miniatura_url": miniatura_url,
        })

    for at in repo.listar_atestados_pendentes(liderados_ids=liderados_ids, limit=fetch_cap, offset=0):
        if dept_filter and (at.get("departamento") or "").strip().lower() != dept_filter:
            continue
        is_gestor = role == "gestor"
        tem_arquivo_atestado = bool(at.get("arquivo_id"))

        if is_gestor:
            tem_anexo = False
            tipo_anexo = "NENHUM"
            miniatura_url = None
        elif tem_arquivo_atestado:
            tem_anexo = True
            tipo_anexo = "COMPROVANTE"
            miniatura_url = f"/api/atestados/{int(at['atestado_id'])}/anexo"
        else:
            tem_anexo = False
            tipo_anexo = "NENHUM"
            miniatura_url = None

        itens.append({
            "tipo": "ATESTADO",
            "id": int(at["atestado_id"]),
            "ajuste_id": int(at["ajuste_id"]),
            "colaborador_id": int(at["colaborador_id"]),
            "colaborador_nome": at.get("colaborador_nome"),
            "colaborador_matricula": at.get("colaborador_matricula"),
            "departamento": at.get("departamento"),
            "cargo": at.get("cargo"),
            "titulo": f"Atestado Médico ({at['data_inicio']} a {at['data_fim']})",
            "descricao": at.get("justificativa") or "Atestado médico submetido",
            "data_referencia": at.get("data_inicio"),
            "data_inicio": at.get("data_inicio"),
            "data_fim": at.get("data_fim"),
            "horas_abono": int(at.get("horas_abono") or 0),
            "cid": None if is_gestor else at.get("cid"),
            "arquivo_id": None if is_gestor else at.get("arquivo_id"),
            "status": at.get("status", "PENDENTE"),
            "criado_em": at.get("data_inicio"),
            "sigilo_medico": is_gestor,
            "tem_anexo": tem_anexo,
            "tipo_anexo": tipo_anexo,
            "miniatura_url": miniatura_url,
        })

    for inc in repo.listar_inconsistencias_abertas(liderados_ids=liderados_ids, limit=fetch_cap, offset=0):
        if dept_filter and (inc.get("departamento") or "").strip().lower() != dept_filter:
            continue
        itens.append({
            "tipo": "INCONSISTENCIA",
            "id": int(inc["id"]),
            "colaborador_id": int(inc["colaborador_id"]),
            "colaborador_nome": inc.get("colaborador_nome"),
            "colaborador_matricula": inc.get("colaborador_matricula"),
            "departamento": inc.get("departamento"),
            "cargo": inc.get("cargo"),
            "titulo": f"Inconsistência ({inc.get('tipo_inconsistencia')})",
            "descricao": inc.get("descricao") or "Divergência detectada na coleta de ponto",
            "data_referencia": inc.get("data"),
            "status": inc.get("status", "ABERTA"),
            "criado_em": inc.get("criado_em") or inc.get("data"),
            "sigilo_medico": False,
            "tem_anexo": False,
            "tipo_anexo": "NENHUM",
            "miniatura_url": None,
        })

    for esc in repo.listar_solicitacoes_escala_pendentes(liderados_ids=liderados_ids, limit=fetch_cap, offset=0):
        if dept_filter and (esc.get("departamento") or "").strip().lower() != dept_filter:
            continue
        itens.append({
            "tipo": "ESCALA",
            "id": int(esc["id"]),
            "colaborador_id": int(esc["colaborador_id"]),
            "colaborador_nome": esc.get("colaborador_nome"),
            "colaborador_matricula": esc.get("colaborador_matricula"),
            "departamento": esc.get("departamento"),
            "cargo": esc.get("cargo"),
            "titulo": f"Solicitação de Escala ({esc.get('tipo_solicitacao')})",
            "descricao": esc.get("motivo") or "Pedido de alteração ou folga na escala",
            "data_referencia": esc.get("data_solicitada"),
            "turno_solicitado_id": esc.get("turno_solicitado_id"),
            "status": esc.get("status", "PENDENTE"),
            "criado_em": esc.get("criado_em") or esc.get("data_solicitada"),
            "sigilo_medico": False,
            "tem_anexo": False,
            "tipo_anexo": "NENHUM",
            "miniatura_url": None,
        })

    for fer in repo.listar_ferias_pendentes(liderados_ids=liderados_ids, limit=fetch_cap, offset=0):
        if dept_filter and (fer.get("departamento") or "").strip().lower() != dept_filter:
            continue
        itens.append({
            "tipo": "FERIAS",
            "id": int(fer["id"]),
            "colaborador_id": int(fer["colaborador_id"]),
            "colaborador_nome": fer.get("colaborador_nome"),
            "colaborador_matricula": fer.get("colaborador_matricula"),
                "departamento": fer.get("departamento"),
                "cargo": fer.get("cargo"),
                "titulo": f"Férias CLT ({fer['data_inicio']} a {fer['data_fim']} · {fer['dias_solicitados']}d)",
                "descricao": (
                    f"Solicitação de {fer['dias_solicitados']} dia(s)"
                    + (f" + {fer['dias_abono']}d abono pecuniário" if fer.get("abono_pecuniario") else "")
                ),
                "data_referencia": fer.get("data_inicio"),
                "status": fer.get("status", "PENDENTE_GESTOR"),
                "criado_em": fer.get("criado_em") or fer.get("data_inicio"),
                "sigilo_medico": False,
            })

    totais = {
        "total": len(itens),
        "AJUSTE": sum(1 for x in itens if x["tipo"] == "AJUSTE"),
        "ATESTADO": sum(1 for x in itens if x["tipo"] == "ATESTADO"),
        "INCONSISTENCIA": sum(1 for x in itens if x["tipo"] == "INCONSISTENCIA"),
        "ESCALA": sum(1 for x in itens if x["tipo"] == "ESCALA"),
        "FERIAS": sum(1 for x in itens if x["tipo"] == "FERIAS"),
    }

    if tipo_filter:
        itens = [x for x in itens if x["tipo"] == tipo_filter]

    itens.sort(key=lambda x: str(x.get("data_referencia") or ""), reverse=True)
    paginated = itens[offset : offset + limit]

    return {
        "totais": totais,
        "total_filtrado": len(itens),
        "limit": limit,
        "offset": offset,
        "itens": paginated,
    }


def aprovar_pendencias_em_lote_dominio(
    req: ProcessarLotePendenciasRequest,
    user: dict,
    pendencias_repo: PendenciasRepositoryPort,
    ptrp_repo: PtrpRepositoryPort,
    atestados_repo: AtestadosRepositoryPort,
    escalas_repo: EscalasProjectionPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
    ferias_repo: Optional[FeriasRepositoryPort] = None,
) -> dict:
    if user.get("role") not in ("gestor", "admin"):
        raise ForbiddenError("Processamento em lote restrito a Gestores e Administradores.")

    acao_norm = (req.acao or "APROVAR").strip().upper()
    if acao_norm not in ("APROVAR", "RECUSAR"):
        raise BusinessRuleError("Ação em lote inválida. Use 'APROVAR' ou 'RECUSAR'.")

    processados: List[dict] = []
    erros: List[dict] = []
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for item in req.itens:
        tipo_u = item.tipo.strip().upper()
        just_texto = item.justificativa or req.justificativa_decisao
        try:
            if tipo_u == "AJUSTE":
                ptrp_acao = "APROVADO" if acao_norm == "APROVAR" else "REJEITADO"
                processar_decisao_ajuste(
                    ajuste_id=item.id,
                    acao=ptrp_acao,
                    justificativa_decisao=just_texto,
                    user=user,
                    repo=ptrp_repo,
                )
                processados.append({"tipo": tipo_u, "id": item.id, "status": ptrp_acao})

            elif tipo_u == "ATESTADO":
                res = decidir_atestado_dominio(
                    atestado_id=item.id,
                    req=DecidirAtestadoRequest(acao=acao_norm, justificativa_decisao=just_texto),
                    user=user,
                    repo=atestados_repo,
                    event_store=event_store,
                    client_ip=client_ip,
                )
                processados.append({"tipo": tipo_u, "id": item.id, "status": res.get("status")})

            elif tipo_u == "INCONSISTENCIA":
                inc = pendencias_repo.buscar_inconsistencia_por_id(item.id)
                if not inc:
                    raise BusinessRuleError(f"Inconsistência ID {item.id} não encontrada.")
                if user.get("role") == "gestor":
                    liderados = _scope_colaboradores_ids(user, pendencias_repo) or []
                    if int(inc["colaborador_id"]) not in liderados:
                        raise ForbiddenError("Inconsistência pertence a colaborador fora da sua equipe.")
                pendencias_repo.resolver_inconsistencia(item.id, now_iso)
                processados.append({"tipo": tipo_u, "id": item.id, "status": "RESOLVIDA"})

            elif tipo_u == "ESCALA":
                if acao_norm == "APROVAR":
                    raise BusinessRuleError(
                        "Aprovação de permuta de escala requer indicação de substituto na tela de Escalas."
                    )
                homologar_solicitacao_escala_dominio(
                    solicitacao_id=item.id,
                    status="RECUSADA",
                    aprovador_usuario_id=int(user["id"]),
                    expected_version=None,
                    proj_repo=escalas_repo,
                    event_store=event_store,
                    justificativa_supervisor=just_texto,
                )
                processados.append({"tipo": tipo_u, "id": item.id, "status": "RECUSADO"})

            elif tipo_u == "FERIAS":
                if ferias_repo is None:
                    raise BusinessRuleError("Repositório de férias indisponível para processamento em lote.")
                res_fer = decidir_ferias_dominio(
                    solicitacao_id=item.id,
                    req=DecidirFeriasRequest(acao=acao_norm, justificativa_decisao=just_texto),
                    user=user,
                    repo=ferias_repo,
                    event_store=event_store,
                    client_ip=client_ip,
                )
                processados.append({"tipo": tipo_u, "id": item.id, "status": res_fer.get("status")})

            else:
                raise BusinessRuleError(f"Tipo de pendência desconhecido: '{item.tipo}'.")
        except DomainError as exc:
            erros.append({"tipo": tipo_u, "id": item.id, "erro": str(exc.detail)})
        except Exception as exc:
            erros.append({"tipo": tipo_u, "id": item.id, "erro": str(exc)})

    return {
        "sucesso": len(erros) == 0,
        "total_solicitados": len(req.itens),
        "total_sucesso": len(processados),
        "total_erros": len(erros),
        "processados": processados,
        "erros": erros,
    }
