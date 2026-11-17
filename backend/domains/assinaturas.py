"""Domínio de Assinatura Eletrônica, Contestação & Contra-Assinatura do Gestor (Sprint 2 — TASK-089)."""
import hashlib
import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from ..core.events import AggregateRoot, DomainEvent, EventStorePort
from ..core.exceptions import (
    BusinessRuleError,
    DomainError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import AssinaturasRepositoryPort, CltRepositoryPort, EmailSenderPort
from .clt import apurar_tratamento_mensal


class EspelhoAssinaturaAggregate(AggregateRoot):
    """Agregado Event-Sourced do Espelho Mensal (stream `espelho-{colaborador_id}-{mes_ano}`)."""

    def __init__(self, colaborador_id: int, mes_ano: str):
        super().__init__(aggregate_type="espelho", aggregate_id=f"{colaborador_id}-{mes_ano}")
        self.colaborador_id = int(colaborador_id)
        self.mes_ano = mes_ano
        self.versao_atual = 1
        self.status_assinatura = "AGUARDANDO_COLABORADOR"
        self.hash_colaborador: Optional[str] = None
        self.hash_contra_assinatura: Optional[str] = None
        self.motivo_contestacao: Optional[str] = None

    def registrar_assinatura_colaborador(
        self,
        versao: int,
        hash_integridade_espelho: str,
        data_assinatura: str,
        ip_assinatura: str,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="EspelhoAssinadoColaborador",
            payload={
                "colaborador_id": self.colaborador_id,
                "mes_ano": self.mes_ano,
                "versao": int(versao),
                "hash_integridade_espelho": hash_integridade_espelho,
                "data_assinatura": data_assinatura,
                "ip_assinatura": ip_assinatura,
                "status_assinatura": "AGUARDANDO_GESTOR",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def contestar(
        self,
        versao: int,
        motivo_contestacao: str,
        usuario_id: int,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="EspelhoContestado",
            payload={
                "colaborador_id": self.colaborador_id,
                "mes_ano": self.mes_ano,
                "versao": int(versao),
                "motivo_contestacao": motivo_contestacao,
                "usuario_id": usuario_id,
                "status_assinatura": "CONTESTADO",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def retificar(
        self,
        versao_anterior: int,
        nova_versao: int,
        atualizado_por: str,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="EspelhoRetificadoVersao",
            payload={
                "colaborador_id": self.colaborador_id,
                "mes_ano": self.mes_ano,
                "versao_anterior": int(versao_anterior),
                "nova_versao": int(nova_versao),
                "atualizado_por": atualizado_por,
                "status_assinatura": "AGUARDANDO_COLABORADOR",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def contra_assinar_gestor(
        self,
        versao: int,
        gestor_usuario_id: int,
        hash_contra_assinatura: str,
        data_assinatura_gestor: str,
        ip_assinatura_gestor: str,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="EspelhoContraAssinadoGestor",
            payload={
                "colaborador_id": self.colaborador_id,
                "mes_ano": self.mes_ano,
                "versao": int(versao),
                "gestor_usuario_id": int(gestor_usuario_id),
                "hash_integridade_espelho": self.hash_colaborador,
                "hash_contra_assinatura": hash_contra_assinatura,
                "data_assinatura_gestor": data_assinatura_gestor,
                "ip_assinatura_gestor": ip_assinatura_gestor,
                "status_assinatura": "HOMOLOGADO",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def on_espelhoassinadocolaborador(self, event: DomainEvent) -> None:
        p = event.payload
        self.versao_atual = int(p.get("versao") or 1)
        self.hash_colaborador = p.get("hash_integridade_espelho")
        self.status_assinatura = p.get("status_assinatura", "AGUARDANDO_GESTOR")
        self.motivo_contestacao = None

    def on_espelhocontestado(self, event: DomainEvent) -> None:
        p = event.payload
        self.versao_atual = int(p.get("versao") or self.versao_atual)
        self.status_assinatura = "CONTESTADO"
        self.motivo_contestacao = p.get("motivo_contestacao")

    def on_espelhoretificadoversao(self, event: DomainEvent) -> None:
        p = event.payload
        self.versao_atual = int(p.get("nova_versao") or self.versao_atual + 1)
        self.status_assinatura = "AGUARDANDO_COLABORADOR"
        self.hash_colaborador = None
        self.hash_contra_assinatura = None
        self.motivo_contestacao = None

    def on_espelhocontraassinadogestor(self, event: DomainEvent) -> None:
        p = event.payload
        self.versao_atual = int(p.get("versao") or self.versao_atual)
        self.hash_contra_assinatura = p.get("hash_contra_assinatura")
        self.status_assinatura = "HOMOLOGADO"


class ContestarEspelhoRequest(BaseModel):
    colaborador_id: Optional[int] = None
    mes_ano: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    motivo_contestacao: str = Field(..., min_length=5, max_length=600)


class RetificarEspelhoRequest(BaseModel):
    colaborador_id: int
    mes_ano: str = Field(..., pattern=r"^\d{4}-\d{2}$")


class ContraAssinarLoteRequest(BaseModel):
    mes_ano: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    colaborador_ids: List[int] = Field(..., min_length=1, max_length=200)


class LembretesAssinaturaRequest(BaseModel):
    colaborador_ids: Optional[List[int]] = None


def contestar_espelho_dominio(
    req: ContestarEspelhoRequest,
    user: dict,
    repo: AssinaturasRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    colab_id = req.colaborador_id or user.get("colaborador_id")
    if not colab_id:
        raise BusinessRuleError("Identificação do colaborador ausente.")
    if user.get("role") == "colaborador" and int(user.get("colaborador_id") or -1) != int(colab_id):
        raise ForbiddenError("Você só pode contestar seu próprio espelho de ponto.")

    esp = repo.buscar_ultimo_espelho_colaborador(int(colab_id), req.mes_ano)
    if not esp or esp.get("status") != "FECHADO":
        raise BusinessRuleError(
            "Apenas espelhos fechados formalmente podem ser contestados."
        )
    if esp.get("status_assinatura") == "HOMOLOGADO":
        raise BusinessRuleError(
            "Espelho já homologado por colaborador e gestor. Solicite reabertura da competência ao RH."
        )

    versao_alvo = int(esp.get("versao") or 1)
    motivo_clean = req.motivo_contestacao.strip()

    stream_id = f"espelho-{int(colab_id)}-{req.mes_ano}"
    events, version = event_store.load_stream(stream_id)
    agg = EspelhoAssinaturaAggregate(colaborador_id=int(colab_id), mes_ano=req.mes_ano)
    if events:
        agg.hydrate(events)

    agg.contestar(
        versao=versao_alvo,
        motivo_contestacao=motivo_clean,
        usuario_id=int(user["id"]),
        metadata={"ip": client_ip},
    )
    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=version)
    agg.mark_changes_as_committed()

    updated = repo.registrar_contestacao_espelho(
        colaborador_id=int(colab_id),
        mes_ano=req.mes_ano,
        versao=versao_alvo,
        motivo=motivo_clean,
    )
    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="ESPELHO_CONTESTADO",
        tipo_recurso="espelho_mensal",
        recurso_id=f"{colab_id}:{req.mes_ano}:v{versao_alvo}",
        detalhes=json.dumps({"motivo_contestacao": motivo_clean, "versao": versao_alvo}),
        ip_origem=client_ip,
    )
    return {
        "sucesso": True,
        "mensagem": f"Espelho v{versao_alvo} contestado formalmente. O gestor/RH foi notificado para retificação.",
        "espelho": updated,
    }


def retificar_espelho_dominio(
    req: RetificarEspelhoRequest,
    user: dict,
    repo: AssinaturasRepositoryPort,
    clt_repo: CltRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    if user.get("role") not in ("gestor", "admin"):
        raise ForbiddenError("Apenas gestores e administradores podem emitir versão retificada do espelho.")

    colab = repo.buscar_colaborador_por_id(req.colaborador_id)
    if not colab:
        raise ResourceNotFoundError(f"Colaborador ID {req.colaborador_id} não encontrado.")
    if user.get("role") == "gestor" and colab.get("gestor_id") != user.get("colaborador_id"):
        raise ForbiddenError("Você não tem alçada para retificar espelho deste colaborador.")

    atual = repo.buscar_ultimo_espelho_colaborador(req.colaborador_id, req.mes_ano)
    if not atual:
        raise ResourceNotFoundError("Espelho anterior não encontrado para retificação.")

    versao_anterior = int(atual.get("versao") or 1)
    nova_versao = versao_anterior + 1

    tratamento = apurar_tratamento_mensal(
        req.colaborador_id,
        req.mes_ano,
        {"role": "admin", "colaborador_id": None},
        repo=clt_repo,
    )
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    autor = user.get("colaborador_nome") or user.get("email") or f"Usuario {user['id']}"

    nova_row = repo.criar_versao_retificada_espelho(
        colaborador_id=req.colaborador_id,
        mes_ano=req.mes_ano,
        nova_versao=nova_versao,
        totais=tratamento.get("totais", {}),
        atualizado_por=autor,
        atualizado_em=now_iso,
    )

    stream_id = f"espelho-{req.colaborador_id}-{req.mes_ano}"
    events, version = event_store.load_stream(stream_id)
    agg = EspelhoAssinaturaAggregate(colaborador_id=req.colaborador_id, mes_ano=req.mes_ano)
    if events:
        agg.hydrate(events)
    agg.retificar(
        versao_anterior=versao_anterior,
        nova_versao=nova_versao,
        atualizado_por=autor,
        metadata={"usuario_id": user.get("id"), "ip": client_ip},
    )
    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=version)
    agg.mark_changes_as_committed()

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="ESPELHO_RETIFICADO",
        tipo_recurso="espelho_mensal",
        recurso_id=f"{req.colaborador_id}:{req.mes_ano}:v{nova_versao}",
        detalhes=json.dumps({"versao_anterior": versao_anterior, "nova_versao": nova_versao}),
        ip_origem=client_ip,
    )
    return {
        "sucesso": True,
        "mensagem": f"Nova versão v{nova_versao} emitida preservando o histórico v{versao_anterior}.",
        "versao_anterior": versao_anterior,
        "nova_versao": nova_versao,
        "espelho": nova_row,
    }


def painel_assinaturas_dominio(
    mes_ano: str,
    user: dict,
    repo: AssinaturasRepositoryPort,
) -> dict:
    role = user.get("role")
    if role not in ("gestor", "admin"):
        raise ForbiddenError("Painel de assinaturas restrito a Gestores e Administradores.")

    liderados_ids = None
    if role == "gestor":
        liderados = repo.listar_liderados_gestor("gestor", user.get("colaborador_id"))
        liderados_ids = [int(c["id"]) for c in liderados]

    itens = repo.listar_painel_assinaturas(mes_ano=mes_ano, liderados_ids=liderados_ids)
    comp = repo.obter_competencia(mes_ano)

    total = len(itens)
    homologados = sum(1 for x in itens if x["status_assinatura"] == "HOMOLOGADO")
    aguardando_gestor = sum(1 for x in itens if x["status_assinatura"] == "AGUARDANDO_GESTOR")
    aguardando_colaborador = sum(1 for x in itens if x["status_assinatura"] == "AGUARDANDO_COLABORADOR")
    contestados = sum(1 for x in itens if x["status_assinatura"] == "CONTESTADO")
    assinados_colaborador = sum(1 for x in itens if x["assinado_colaborador"])
    percentual_adesao = round((assinados_colaborador / total) * 100.0, 1) if total > 0 else 0.0

    return {
        "mes_ano": mes_ano,
        "competencia_status": comp.get("status") if comp else "ABERTO",
        "indicadores": {
            "total": total,
            "assinados_colaborador": assinados_colaborador,
            "homologados": homologados,
            "aguardando_gestor": aguardando_gestor,
            "aguardando_colaborador": aguardando_colaborador,
            "contestados": contestados,
            "percentual_adesao": percentual_adesao,
        },
        "itens": itens,
    }


def contra_assinar_lote_dominio(
    req: ContraAssinarLoteRequest,
    user: dict,
    repo: AssinaturasRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    role = user.get("role")
    if role not in ("gestor", "admin"):
        raise ForbiddenError("Contra-assinatura restrita a Gestores e Administradores.")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    homologados: List[dict] = []
    erros: List[dict] = []

    for cid in req.colaborador_ids:
        try:
            colab = repo.buscar_colaborador_por_id(cid)
            if not colab:
                raise ResourceNotFoundError(f"Colaborador ID {cid} não encontrado.")
            if role == "gestor" and colab.get("gestor_id") != user.get("colaborador_id"):
                raise ForbiddenError(f"Colaborador ID {cid} não pertence à sua equipe.")
            if user.get("colaborador_id") == cid and role != "admin":
                raise ForbiddenError("Auto contra-assinatura não permitida para gestor.")

            esp = repo.buscar_ultimo_espelho_colaborador(cid, req.mes_ano)
            if not esp or esp.get("status") != "FECHADO":
                raise BusinessRuleError(f"Espelho do colaborador {cid} não está fechado.")
            if esp.get("status_assinatura") == "CONTESTADO":
                raise BusinessRuleError(f"Espelho do colaborador {cid} está contestado e aguarda retificação.")
            if not esp.get("assinado_colaborador"):
                raise BusinessRuleError(
                    f"Colaborador {cid} ainda não assinou o espelho antes da contra-assinatura."
                )

            versao = int(esp.get("versao") or 1)
            hash_colab = esp.get("hash_integridade_espelho") or ""
            raw = (
                f"CONTRA_ASSINATURA|COLAB:{cid}|MES:{req.mes_ano}|V:{versao}"
                f"|HASH_COLAB:{hash_colab}|GESTOR:{user['id']}|TS:{now_str}|IP:{client_ip}"
            )
            hash_contra = hashlib.sha256(raw.encode("utf-8")).hexdigest()

            stream_id = f"espelho-{cid}-{req.mes_ano}"
            events, ver = event_store.load_stream(stream_id)
            agg = EspelhoAssinaturaAggregate(colaborador_id=cid, mes_ano=req.mes_ano)
            if events:
                agg.hydrate(events)
            else:
                agg.hash_colaborador = hash_colab

            agg.contra_assinar_gestor(
                versao=versao,
                gestor_usuario_id=int(user["id"]),
                hash_contra_assinatura=hash_contra,
                data_assinatura_gestor=now_str,
                ip_assinatura_gestor=client_ip,
                metadata={"usuario_id": user.get("id")},
            )
            event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=ver)
            agg.mark_changes_as_committed()

            repo.salvar_contra_assinatura_gestor(
                colaborador_id=cid,
                mes_ano=req.mes_ano,
                versao=versao,
                gestor_usuario_id=int(user["id"]),
                data_assinatura_gestor=now_str,
                ip_assinatura_gestor=client_ip,
                hash_contra_assinatura=hash_contra,
            )
            repo.registrar_auditoria_lgpd(
                usuario_id=user.get("id"),
                acao="ESPELHO_CONTRA_ASSINADO_GESTOR",
                tipo_recurso="espelho_mensal",
                recurso_id=f"{cid}:{req.mes_ano}:v{versao}",
                detalhes=json.dumps({"hash_contra_assinatura": hash_contra}),
                ip_origem=client_ip,
            )
            homologados.append({
                "colaborador_id": cid,
                "versao": versao,
                "status_assinatura": "HOMOLOGADO",
                "hash_contra_assinatura": hash_contra,
            })
        except DomainError as exc:
            erros.append({"colaborador_id": cid, "erro": str(exc.detail)})

    return {
        "sucesso": len(erros) == 0,
        "mes_ano": req.mes_ano,
        "total_homologados": len(homologados),
        "total_erros": len(erros),
        "homologados": homologados,
        "erros": erros,
    }


def enviar_lembretes_assinatura_dominio(
    mes_ano: str,
    user: dict,
    repo: AssinaturasRepositoryPort,
    email_sender: EmailSenderPort,
    client_ip: str = "127.0.0.1",
    colaborador_ids: Optional[List[int]] = None,
) -> dict:
    painel = painel_assinaturas_dominio(mes_ano=mes_ano, user=user, repo=repo)
    if colaborador_ids:
        ids_set = {int(cid) for cid in colaborador_ids}
        pendentes = [
            item
            for item in painel["itens"]
            if int(item["colaborador_id"]) in ids_set and item["status_assinatura"] != "HOMOLOGADO"
        ]
    else:
        pendentes = [
            item
            for item in painel["itens"]
            if item["status_assinatura"] in ("AGUARDANDO_COLABORADOR", "CONTESTADO", "AGUARDANDO_FECHAMENTO")
        ]
    enviados = 0
    for item in pendentes:
        destinatario = item.get("email") or f"colab.{item['colaborador_id']}@kairos.local"
        try:
            email_sender.enviar_notificacao(
                destinatario=destinatario,
                assunto=f"Lembrete de assinatura eletrônica do espelho ({mes_ano})",
                mensagem=f"Prezado(a) {item['nome']}, seu espelho de ponto referente ao período {mes_ano} está disponível para conferência e assinatura eletrônica.",
                dados_adicionais={"colaborador_id": item["colaborador_id"], "mes_ano": mes_ano},
            )
            enviados += 1
        except Exception:
            pass

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="LEMBRETES_ASSINATURA_ENVIADOS",
        tipo_recurso="espelho_mensal",
        recurso_id=mes_ano,
        detalhes=json.dumps({"notificados": enviados, "colaborador_ids": colaborador_ids}),
        ip_origem=client_ip,
    )
    return {
        "sucesso": True,
        "mes_ano": mes_ano,
        "notificados": enviados,
        "mensagem": f"{enviados} lembrete(s) disparado(s) para assinatura do espelho {mes_ano}.",
    }
