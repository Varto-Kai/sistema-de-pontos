"""
Domínio 3 — Tratamento PTRP, Gestão de Competências & Assinatura de Espelho (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de `PtrpRepositoryPort`, `CltRepositoryPort` e `DomainError`.
"""
import hashlib
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, field_validator

from ..core.exceptions import (
    BusinessRuleError,
    ForbiddenError,
    ResourceNotFoundError,
)
from ..core.ports import PtrpRepositoryPort, CltRepositoryPort
from .clt import apurar_tratamento_mensal


# ==========================================
# Contratos de Entrada — Domínio 3 (PTRP, Competências & Espelho)
# ==========================================
class AjusteRequest(BaseModel):
    colaborador_id: Optional[int] = None
    data_ajuste: str
    hora_ajuste: Optional[str] = "00:00"
    tipo_ajuste: str
    marcacao_id: Optional[int] = None
    justificativa: str
    motivo_legal: Optional[str] = "Artigo 473 CLT / Solicitação do Colaborador"
    anexo_nome: Optional[str] = None

    @field_validator("justificativa")
    @classmethod
    def validar_justificativa(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("A justificativa é obrigatória para solicitação de ajuste.")
        return v.strip()

    @field_validator("tipo_ajuste")
    @classmethod
    def validar_tipo_ajuste(cls, v: str) -> str:
        tipos_validos = {"INCLUSAO_PONTO", "DESCONSIDERAR_PONTO", "ABONO_ATESTADO", "FALTA_LEGAL"}
        if v not in tipos_validos:
            raise ValueError(f"Tipo de ajuste inválido. Deve ser um de: {', '.join(sorted(tipos_validos))}")
        return v


class DecisaoAjusteRequest(BaseModel):
    justificativa: Optional[str] = None
    motivo: Optional[str] = None


class AcaoAjusteRequest(BaseModel):
    acao: str
    justificativa: Optional[str] = None
    motivo: Optional[str] = None


class ReabrirCompetenciaRequest(BaseModel):
    motivo: Optional[str] = "Reabertura administrativa formal da competência"


class AssinarEspelhoRequest(BaseModel):
    colaborador_id: Optional[int] = None
    mes_ano: str
    hash_conteudo: Optional[str] = None


# ==========================================
# Casos de Uso — Ajustes PTRP & Governança EC-002
# ==========================================
class DecidirAjusteUseCase:
    """Caso de Uso explícito para Aprovação/Rejeição de Ajuste com Governança EC-002 (DIP)."""

    def __init__(self, repo: PtrpRepositoryPort):
        self.repo = repo

    def execute(
        self,
        ajuste_id: int,
        acao: str,
        justificativa_decisao: Optional[str],
        user: dict
    ) -> dict:
        return processar_decisao_ajuste(
            ajuste_id=ajuste_id,
            acao=acao,
            justificativa_decisao=justificativa_decisao,
            user=user,
            repo=self.repo
        )


def criar_ajuste_dominio(
    req: AjusteRequest,
    user: dict,
    repo: PtrpRepositoryPort
) -> dict:
    mes_ano = req.data_ajuste[:7]
    comp = repo.obter_competencia(mes_ano)
    if comp and comp.get("status") == "FECHADO":
        raise BusinessRuleError(
            "Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    if user["role"] == "colaborador":
        colab_id = user.get("colaborador_id")
        if req.colaborador_id and req.colaborador_id != colab_id:
            raise ForbiddenError(
                "Você só pode solicitar ajustes para seu próprio registro de ponto."
            )
        status_inicial = "PENDENTE"
        aprovador_str = None
        aprovador_usuario_id = None
        data_aprovacao = None
    elif user["role"] == "gestor":
        colab_id = req.colaborador_id or user.get("colaborador_id")
        if colab_id == user.get("colaborador_id"):
            raise ForbiddenError(
                "Violação de Governança (EC-002): Auto-aprovação de ajuste proibida para gestores. A solicitação deve ser encaminhada ao Admin/RH."
            )
        colab_alvo = repo.buscar_colaborador_por_id(colab_id)
        if not colab_alvo or colab_alvo.get("gestor_id") != user.get("colaborador_id"):
            raise ForbiddenError("Acesso negado: Este colaborador não pertence à sua equipe.")
        status_inicial = "APROVADO"
        aprovador_str = f"{user.get('colaborador_nome') or user['email']} (GESTOR)"
        aprovador_usuario_id = user["id"]
        data_aprovacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    else:
        colab_id = req.colaborador_id or 1
        status_inicial = "APROVADO"
        aprovador_str = f"{user.get('colaborador_nome') or user['email']} (ADMIN)"
        aprovador_usuario_id = user["id"]
        data_aprovacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    desconsiderar_id = (
        req.marcacao_id
        if (status_inicial == "APROVADO" and req.tipo_ajuste == "DESCONSIDERAR_PONTO" and req.marcacao_id)
        else None
    )

    ajuste_id = repo.inserir_ajuste(
        dados_ajuste={
            "colaborador_id": colab_id,
            "data_ajuste": req.data_ajuste,
            "hora_ajuste": req.hora_ajuste or "00:00",
            "tipo_ajuste": req.tipo_ajuste,
            "marcacao_id": req.marcacao_id,
            "justificativa": req.justificativa,
            "motivo_legal": req.motivo_legal or "Artigo 473 CLT / Solicitação do Colaborador",
            "anexo_nome": req.anexo_nome,
            "status": status_inicial,
            "aprovado_por": aprovador_str,
            "aprovador_usuario_id": aprovador_usuario_id,
            "data_aprovacao": data_aprovacao
        },
        desconsiderar_marcacao_id=desconsiderar_id
    )

    return {
        "sucesso": True,
        "mensagem": "Ajuste registrado e auditado com sucesso!" if status_inicial == "APROVADO" else "Solicitação de ajuste enviada para aprovação do gestor!",
        "ajuste_id": ajuste_id,
        "status": status_inicial
    }


def listar_ajustes_dominio(
    colaborador_id: Optional[int],
    user: dict,
    repo: PtrpRepositoryPort
) -> List[dict]:
    if user["role"] == "colaborador":
        colaborador_id = user["colaborador_id"]

    registros = repo.listar_ajustes(colaborador_id=colaborador_id)
    rows = []
    for r in registros:
        d = dict(r)
        if user["role"] == "gestor" and d["colaborador_id"] != user.get("colaborador_id"):
            if d.get("tipo_ajuste") == "ABONO_ATESTADO":
                d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
        rows.append(d)
    return rows


def detalhar_ajuste_dominio(
    ajuste_id: int,
    user: dict,
    repo: PtrpRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    row = repo.buscar_ajuste_por_id(ajuste_id)
    if not row:
        raise ResourceNotFoundError("Ajuste não encontrado.")

    d = dict(row)
    if user["role"] == "colaborador" and d["colaborador_id"] != user.get("colaborador_id"):
        raise ForbiddenError("Acesso negado a ajuste de outro colaborador.")

    if user["role"] == "gestor" and d["colaborador_id"] != user.get("colaborador_id"):
        if d.get("tipo_ajuste") == "ABONO_ATESTADO":
            d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
            d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
    else:
        if d.get("tipo_ajuste") == "ABONO_ATESTADO" or "CID" in (d.get("motivo_legal") or "").upper():
            repo.registrar_auditoria_lgpd(
                usuario_id=user.get("id"),
                acao="LEITURA_DADO_SENSIVEL",
                tipo_recurso="DADO_SAUDE_CID",
                recurso_id=str(ajuste_id),
                detalhes=f"Leitura de atestado/CID do ajuste #{ajuste_id} ({d.get('justificativa', '')})",
                ip_origem=client_ip
            )
    return d


def processar_decisao_ajuste(
    ajuste_id: int,
    acao: str,
    justificativa_decisao: Optional[str],
    user: dict,
    repo: PtrpRepositoryPort
) -> dict:
    """
    Método único de domínio para aprovação ou rejeição de ajustes (EC-002 e Competência Fechada).
    """
    if user["role"] not in ["gestor", "admin"]:
        raise ForbiddenError("Apenas gestores e administradores podem aprovar ou rejeitar ajustes.")

    if acao not in ["APROVADO", "REJEITADO"]:
        raise BusinessRuleError("Ação inválida. Use 'APROVADO' ou 'REJEITADO'.")

    aj = repo.buscar_ajuste_por_id(ajuste_id)
    if not aj:
        raise ResourceNotFoundError("Solicitação de ajuste não encontrada.")

    mes_ano = aj["data_ajuste"][:7]
    comp = repo.obter_competencia(mes_ano)
    if comp and comp.get("status") == "FECHADO":
        raise BusinessRuleError(
            "Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
        )

    if user["role"] == "gestor":
        if aj["colaborador_id"] == user.get("colaborador_id"):
            raise ForbiddenError(
                "Violação de Governança (EC-002): Você não pode aprovar ou rejeitar seu próprio ajuste."
            )
        colab_alvo = repo.buscar_colaborador_por_id(aj["colaborador_id"])
        if not colab_alvo or colab_alvo.get("gestor_id") != user.get("colaborador_id"):
            raise ForbiddenError("Acesso negado: Este colaborador não pertence à sua equipe.")

    aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    decisao_padrao = "Aprovado pelo gestor" if acao == "APROVADO" else "Rejeitado pelo gestor"
    decisao_texto = justificativa_decisao or decisao_padrao

    desconsiderar_id = (
        aj.get("marcacao_id")
        if (acao == "APROVADO" and aj.get("tipo_ajuste") == "DESCONSIDERAR_PONTO" and aj.get("marcacao_id"))
        else None
    )

    repo.atualizar_decisao_ajuste(
        ajuste_id=ajuste_id,
        status=acao,
        aprovado_por=aprovador_str,
        aprovador_usuario_id=user["id"],
        justificativa_decisao=decisao_texto,
        data_aprovacao=now_str,
        desconsiderar_marcacao_id=desconsiderar_id,
        motivo_desconsideracao=aj.get("justificativa")
    )

    return {
        "sucesso": True,
        "mensagem": f"Solicitação #{ajuste_id} marcada como {acao} com sucesso!",
        "ajuste_id": ajuste_id,
        "status": acao,
        "aprovado_por": aprovador_str,
        "aprovador_usuario_id": user["id"],
        "justificativa_decisao": decisao_texto,
        "data_aprovacao": now_str
    }


def obter_dashboard_gestor_dominio(
    user: dict,
    repo: PtrpRepositoryPort
) -> dict:
    if user["role"] not in ["gestor", "admin"]:
        raise ForbiddenError("Acesso restrito a gestores e administradores.")

    liderados = repo.listar_liderados_gestor(
        role=user["role"],
        colaborador_id=user.get("colaborador_id")
    )
    liderados_ids = [l["id"] for l in liderados]

    pendencias = []
    for row in repo.listar_ajustes_pendentes_equipe(liderados_ids):
        item = dict(row)
        tipos_desc = {
            "INCLUSAO_PONTO": "Inclusão de Ponto",
            "ABONO_ATESTADO": "Abono / Atestado",
            "DESCONSIDERAR_PONTO": "Desconsiderar Registro"
        }
        item["tipo_label"] = tipos_desc.get(item["tipo_ajuste"], item["tipo_ajuste"])
        pendencias.append(item)

    banco_resumo = {"positivo": [], "negativo": [], "normal": []}
    hoje_str = date.today().strftime("%Y-%m-%d")
    escala_equipe = []

    for colab in liderados:
        saldo_minutos = colab.get("saldo_banco_minutos") or 0
        s_sinal = "+" if saldo_minutos > 0 else ("-" if saldo_minutos < 0 else "")
        s_abs = abs(saldo_minutos)
        s_formatado = f"{s_sinal}{s_abs // 60:02d}:{s_abs % 60:02d}"

        item_banco = {
            "id": colab["id"],
            "nome": colab["nome"],
            "cargo": colab["cargo"],
            "saldo_minutos": saldo_minutos,
            "saldo_formatado": s_formatado
        }

        if saldo_minutos > 0:
            banco_resumo["positivo"].append(item_banco)
        elif saldo_minutos < 0:
            banco_resumo["negativo"].append(item_banco)
        else:
            banco_resumo["normal"].append(item_banco)

        qtd_marcacoes_hoje = repo.contar_marcacoes_dia(colab["id"], hoje_str)
        tem_pendencia = any(p["colaborador_id"] == colab["id"] for p in pendencias)
        is_dia_util = date.today().weekday() < 5

        status_escala = "Ok"
        if tem_pendencia or (is_dia_util and qtd_marcacoes_hoje == 0 and colab.get("escala_tipo") == "5x2"):
            status_escala = "Pendente"

        horario_previsto = f"{colab.get('horario_entrada') or '08:00'} às {colab.get('horario_saida') or '17:00'}"
        escala_label = (
            f"{colab.get('escala_tipo') or '5x2'} (Seg a Sex)"
            if colab.get("escala_tipo") == "5x2"
            else f"{colab.get('escala_tipo') or '12x36'} (Plantonista)"
        )

        escala_equipe.append({
            "id": colab["id"],
            "nome": colab["nome"],
            "cargo": colab["cargo"],
            "escala": escala_label,
            "horario_previsto": horario_previsto,
            "status": status_escala
        })

    return {
        "gestor": {
            "nome": user.get("colaborador_nome") or user["email"],
            "role": user["role"]
        },
        "pendencias": pendencias,
        "banco_horas": banco_resumo,
        "escala_equipe": escala_equipe
    }


def fechar_competencia_dominio(
    mes_ano: str,
    user: dict,
    repo: PtrpRepositoryPort,
    clt_repo: CltRepositoryPort
) -> dict:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    autor_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"

    comp = repo.obter_competencia(mes_ano)
    versao_atual = (comp.get("versao_atual") or 1) if comp else 1

    colaboradores = repo.listar_todos_colaboradores()
    espelhos_calculados = []
    espelhos_gerados = []

    for colab in colaboradores:
        cid = colab["id"]
        try:
            tratamento = apurar_tratamento_mensal(
                cid, mes_ano, {"role": "admin", "colaborador_id": None}, repo=clt_repo
            )
            tot = tratamento["totais"]
        except Exception:
            tot = {
                "trabalhado_formatado": "00:00",
                "he_50_formatado": "00:00",
                "he_100_formatado": "00:00",
                "noturno_formatado": "00:00",
                "saldo_banco_minutos": 0
            }

        espelhos_calculados.append({
            "colaborador_id": cid,
            "totais": tot
        })
        espelhos_gerados.append({
            "colaborador_id": cid,
            "nome": colab["nome"],
            "versao": versao_atual,
            "status": "FECHADO"
        })

    repo.salvar_fechamento_competencia(
        mes_ano=mes_ano,
        versao_atual=versao_atual,
        fechado_em=now_str,
        fechado_por=autor_str,
        espelhos_calculados=espelhos_calculados
    )

    return {
        "sucesso": True,
        "mensagem": f"Competência {mes_ano} fechada com sucesso (Versão v{versao_atual}).",
        "mes_ano": mes_ano,
        "status": "FECHADO",
        "versao_atual": versao_atual,
        "fechado_em": now_str,
        "fechado_por": autor_str,
        "espelhos": espelhos_gerados
    }


def reabrir_competencia_dominio(
    mes_ano: str,
    req: Optional[ReabrirCompetenciaRequest],
    user: dict,
    repo: PtrpRepositoryPort
) -> dict:
    comp = repo.obter_competencia(mes_ano)
    if not comp:
        raise ResourceNotFoundError(f"Competência {mes_ano} não encontrada.")

    versao_anterior = comp.get("versao_atual") or 1
    nova_versao = versao_anterior + 1
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    autor_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
    motivo_str = (req.motivo if req and req.motivo else "Reabertura formal para ajustes retroativos")

    repo.salvar_reabertura_competencia(
        mes_ano=mes_ano,
        nova_versao=nova_versao,
        reaberto_em=now_str,
        reaberto_por=autor_str,
        motivo=motivo_str
    )

    return {
        "sucesso": True,
        "mensagem": f"Competência {mes_ano} reaberta com sucesso! Nova versão ativa: v{nova_versao} (versão v{versao_anterior} preservada no histórico).",
        "mes_ano": mes_ano,
        "status": "ABERTO",
        "versao_anterior": versao_anterior,
        "nova_versao": nova_versao,
        "versao_atual": nova_versao,
        "reaberto_em": now_str,
        "reaberto_por": autor_str,
        "motivo": motivo_str
    }


def consultar_competencia_dominio(
    mes_ano: str,
    repo: PtrpRepositoryPort
) -> dict:
    comp = repo.obter_competencia(mes_ano)
    espelhos = repo.listar_historico_espelhos_competencia(mes_ano)

    if not comp:
        return {
            "mes_ano": mes_ano,
            "status": "ABERTO",
            "versao_atual": 1,
            "historico_espelhos": espelhos
        }

    res = dict(comp)
    res["historico_espelhos"] = espelhos
    return res


def assinar_espelho_dominio(
    req: AssinarEspelhoRequest,
    user: dict,
    repo: PtrpRepositoryPort,
    client_ip: str = "127.0.0.1",
    event_store=None,
) -> dict:
    colab_id = req.colaborador_id or user.get("colaborador_id")
    if not colab_id:
        raise BusinessRuleError("Identificação do colaborador ausente.")

    if user["role"] == "colaborador" and user.get("colaborador_id") != colab_id:
        raise ForbiddenError("Você só pode assinar o seu próprio espelho de ponto.")

    esp_check = repo.buscar_ultimo_espelho_colaborador(colab_id, req.mes_ano)
    if esp_check and esp_check.get("status_assinatura") == "CONTESTADO":
        raise BusinessRuleError(
            "Espelho contestado aguarda retificação (nova versão) antes da assinatura eletrônica."
        )

    comp = repo.obter_competencia(req.mes_ano)
    if not comp or comp.get("status") != "FECHADO":
        if not esp_check or esp_check.get("status") != "FECHADO":
            raise BusinessRuleError(
                "O espelho só pode ser assinado após o fechamento formal da competência."
            )
        versao_alvo = esp_check.get("versao") or 1
    else:
        versao_alvo = (esp_check.get("versao") if esp_check and esp_check.get("status") == "FECHADO" else None) or comp.get("versao_atual") or 1

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if req.hash_conteudo:
        hash_espelho = req.hash_conteudo
    else:
        raw_to_hash = f"ESPELHO|COLAB:{colab_id}|MES:{req.mes_ano}|VERSAO:{versao_alvo}|TIMESTAMP:{now_str}|IP:{client_ip}"
        hash_espelho = hashlib.sha256(raw_to_hash.encode("utf-8")).hexdigest()

    repo.salvar_assinatura_espelho(
        colaborador_id=colab_id,
        mes_ano=req.mes_ano,
        versao=versao_alvo,
        data_assinatura=now_str,
        ip_assinatura=client_ip,
        hash_espelho=hash_espelho
    )

    if event_store is not None:
        from .assinaturas import EspelhoAssinaturaAggregate
        stream_id = f"espelho-{colab_id}-{req.mes_ano}"
        evts, ver = event_store.load_stream(stream_id)
        agg = EspelhoAssinaturaAggregate(colaborador_id=int(colab_id), mes_ano=req.mes_ano)
        if evts:
            agg.hydrate(evts)
        agg.registrar_assinatura_colaborador(
            versao=int(versao_alvo),
            hash_integridade_espelho=hash_espelho,
            data_assinatura=now_str,
            ip_assinatura=client_ip,
            metadata={"usuario_id": user.get("id")},
        )
        event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=ver)
        agg.mark_changes_as_committed()

    return {
        "sucesso": True,
        "mensagem": "Espelho de ponto assinado eletronicamente pelo colaborador com fé pública!",
        "dados_assinatura": {
            "colaborador_id": colab_id,
            "mes_ano": req.mes_ano,
            "versao": versao_alvo,
            "status_assinatura": "AGUARDANDO_GESTOR",
            "data_assinatura": now_str,
            "ip_assinatura": client_ip,
            "hash_integridade_espelho": hash_espelho
        }
    }
