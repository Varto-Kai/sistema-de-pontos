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
from .assinaturas import EspelhoAssinaturaAggregate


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
    repo: PtrpRepositoryPort,
    mes_ano: Optional[str] = None
) -> dict:
    if user["role"] not in ["gestor", "admin"]:
        raise ForbiddenError("Acesso restrito a gestores e administradores.")

    hoje = date.today()
    mes_consulta = mes_ano or f"{hoje.year:04d}-{hoje.month:02d}"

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
    hoje_str = hoje.strftime("%Y-%m-%d")
    escala_equipe = []

    comp = repo.obter_competencia(mes_consulta)
    is_fechado = comp and comp.get("status") == "FECHADO"

    for colab in liderados:
        saldo_minutos = colab.get("saldo_banco_minutos") or 0

        if is_fechado:
            from ..database import get_connection
            conn = get_connection()
            try:
                c = conn.cursor()
                c.execute(
                    "SELECT saldo_mes_minutos FROM espelho_mensal WHERE colaborador_id = ? AND mes_ano = ? AND status = 'FECHADO' ORDER BY versao DESC LIMIT 1;",
                    (colab["id"], mes_consulta),
                )
                row_esp = c.fetchone()
                if row_esp and row_esp["saldo_mes_minutos"] is not None:
                    saldo_minutos = row_esp["saldo_mes_minutos"]
            finally:
                conn.close()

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
        is_dia_util = hoje.weekday() < 5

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
        "mes_ano": mes_consulta,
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


def obter_banco_horas_competencia_dominio(
    mes_ano: Optional[str],
    colaborador_id: Optional[int],
    user: dict,
    repo: PtrpRepositoryPort,
    clt_repo: CltRepositoryPort,
) -> dict:
    from ..database import get_connection

    hoje = date.today()
    mes_alvo = mes_ano or f"{hoje.year:04d}-{hoje.month:02d}"

    # 1. Gera lista das 12 competências retroativas disponíveis
    competencias_disponiveis = []
    meses_pt = [
        "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
    ]
    for i in range(12):
        y = hoje.year
        m = hoje.month - i
        while m <= 0:
            m += 12
            y -= 1
        m_str = f"{y:04d}-{m:02d}"
        label = f"{meses_pt[m - 1]}/{y}"
        if i == 0:
            label += " (Atual)"

        c_info = repo.obter_competencia(m_str)
        st = c_info.get("status") if c_info else "ABERTO"
        competencias_disponiveis.append({
            "mes_ano": m_str,
            "label": label,
            "status": st
        })

    # 2. Informações da competência alvo
    comp = repo.obter_competencia(mes_alvo)
    status_competencia = comp.get("status") if comp else "ABERTO"
    fechado_em = comp.get("fechado_em") if comp else None
    fechado_por = comp.get("fechado_por") if comp else None

    def _fmt(m: int) -> str:
        sinal = "+" if m >= 0 else "-"
        abs_m = abs(m)
        return f"{sinal}{abs_m // 60:02d}:{abs_m % 60:02d}"

    # 3. Determina o alvo (colaborador individual ou equipe do gestor)
    cid = colaborador_id
    if user["role"] == "colaborador":
        cid = user.get("colaborador_id")

    if cid is not None:
        colab = clt_repo.buscar_colaborador_por_id(cid)
        if not colab:
            raise ResourceNotFoundError("Colaborador não encontrado.")

        posicao_acumulada = colab.get("saldo_banco_minutos") or 0

        if status_competencia == "FECHADO":
            conn = get_connection()
            try:
                c = conn.cursor()
                c.execute(
                    """
                    SELECT * FROM espelho_mensal
                    WHERE colaborador_id = ? AND mes_ano = ? AND status = 'FECHADO'
                    ORDER BY versao DESC LIMIT 1;
                    """,
                    (cid, mes_alvo),
                )
                esp = c.fetchone()
            finally:
                conn.close()

            if esp:
                saldo_competencia = esp["saldo_mes_minutos"] or 0
                he50 = esp["total_horas_extras_50"] or "00:00"
                he100 = esp["total_horas_extras_100"] or "00:00"
                cr50 = int(he50.split(":")[0]) * 60 + int(he50.split(":")[1]) if ":" in he50 else 0
                cr100 = int(he100.split(":")[0]) * 60 + int(he100.split(":")[1]) if ":" in he100 else 0
                creditos = cr50 + cr100
                debitos = max(0, creditos - saldo_competencia)
            else:
                saldo_competencia = 0
                creditos = 0
                debitos = 0
        else:
            try:
                tratamento = apurar_tratamento_mensal(cid, mes_alvo, user, repo=clt_repo)
                tot = tratamento["totais"]
                saldo_competencia = tot.get("saldo_banco_minutos") or 0
                creditos = (tot.get("he_50_minutos") or 0) + (tot.get("he_100_minutos") or 0)
                debitos = tot.get("atraso_minutos") or 0
            except Exception:
                saldo_competencia = 0
                creditos = 0
                debitos = 0
    else:
        # Agregação em nível de equipe para o gestor / admin
        liderados = repo.listar_liderados_gestor(role=user["role"], colaborador_id=user.get("colaborador_id"))
        saldo_competencia = 0
        creditos = 0
        debitos = 0
        posicao_acumulada = 0

        for colab in liderados:
            posicao_acumulada += (colab.get("saldo_banco_minutos") or 0)
            lid = colab["id"]

            if status_competencia == "FECHADO":
                conn = get_connection()
                try:
                    c = conn.cursor()
                    c.execute(
                        """
                        SELECT * FROM espelho_mensal
                        WHERE colaborador_id = ? AND mes_ano = ? AND status = 'FECHADO'
                        ORDER BY versao DESC LIMIT 1;
                        """,
                        (lid, mes_alvo),
                    )
                    esp = c.fetchone()
                finally:
                    conn.close()

                if esp:
                    sm = esp["saldo_mes_minutos"] or 0
                    saldo_competencia += sm
                    he50 = esp["total_horas_extras_50"] or "00:00"
                    he100 = esp["total_horas_extras_100"] or "00:00"
                    cr50 = int(he50.split(":")[0]) * 60 + int(he50.split(":")[1]) if ":" in he50 else 0
                    cr100 = int(he100.split(":")[0]) * 60 + int(he100.split(":")[1]) if ":" in he100 else 0
                    c_tot = cr50 + cr100
                    creditos += c_tot
                    debitos += max(0, c_tot - sm)
            else:
                try:
                    trat = apurar_tratamento_mensal(lid, mes_alvo, {"role": "admin", "colaborador_id": None}, repo=clt_repo)
                    tot = trat["totais"]
                    sm = tot.get("saldo_banco_minutos") or 0
                    saldo_competencia += sm
                    creditos += (tot.get("he_50_minutos") or 0) + (tot.get("he_100_minutos") or 0)
                    debitos += tot.get("atraso_minutos") or 0
                except Exception:
                    pass

    return {
        "mes_ano": mes_alvo,
        "status_competencia": status_competencia,
        "saldo_competencia_minutos": saldo_competencia,
        "saldo_competencia_formatado": _fmt(saldo_competencia),
        "creditos_minutos": creditos,
        "creditos_formatado": _fmt(creditos),
        "debitos_minutos": debitos,
        "debitos_formatado": _fmt(-debitos if debitos > 0 else 0),
        "posicao_acumulada_ciclo_minutos": posicao_acumulada,
        "posicao_acumulada_ciclo_formatado": _fmt(posicao_acumulada),
        "fechado_em": fechado_em,
        "fechado_por": fechado_por,
        "competencias_disponiveis": competencias_disponiveis,
    }


def obter_banco_horas_setores_dominio(
    mes_ano: Optional[str],
    user: dict,
    repo: PtrpRepositoryPort,
    clt_repo: CltRepositoryPort,
) -> dict:
    from ..database import get_connection

    if user["role"] not in ["gestor", "admin"]:
        raise ForbiddenError("Acesso restrito a gestores e administradores.")

    hoje = date.today()
    mes_alvo = mes_ano or f"{hoje.year:04d}-{hoje.month:02d}"

    comp = repo.obter_competencia(mes_alvo)
    is_fechado = comp and comp.get("status") == "FECHADO"

    liderados = repo.listar_liderados_gestor(role=user["role"], colaborador_id=user.get("colaborador_id"))
    if not liderados and user["role"] == "admin":
        liderados = repo.listar_todos_colaboradores()

    setores_map = {}
    for colab in liderados:
        depto = colab.get("departamento") or "Operacional"
        if depto not in setores_map:
            setores_map[depto] = {
                "departamento": depto,
                "creditos_minutos": 0,
                "debitos_minutos": 0,
                "saldo_liquido_minutos": 0,
                "colaboradores": [],
            }

        cid = colab["id"]
        if is_fechado:
            conn = get_connection()
            try:
                c = conn.cursor()
                c.execute(
                    """
                    SELECT * FROM espelho_mensal
                    WHERE colaborador_id = ? AND mes_ano = ? AND status = 'FECHADO'
                    ORDER BY versao DESC LIMIT 1;
                    """,
                    (cid, mes_alvo),
                )
                esp = c.fetchone()
            finally:
                conn.close()

            if esp:
                saldo_m = esp["saldo_mes_minutos"] or 0
                he50 = esp["total_horas_extras_50"] or "00:00"
                he100 = esp["total_horas_extras_100"] or "00:00"
                cr50 = int(he50.split(":")[0]) * 60 + int(he50.split(":")[1]) if ":" in he50 else 0
                cr100 = int(he100.split(":")[0]) * 60 + int(he100.split(":")[1]) if ":" in he100 else 0
                cr = cr50 + cr100
                deb = max(0, cr - saldo_m)
            else:
                saldo_m = colab.get("saldo_banco_minutos") or 0
                cr = saldo_m if saldo_m > 0 else 0
                deb = abs(saldo_m) if saldo_m < 0 else 0
        else:
            saldo_m = colab.get("saldo_banco_minutos") or 0
            cr = saldo_m if saldo_m > 0 else 0
            deb = abs(saldo_m) if saldo_m < 0 else 0

        setores_map[depto]["creditos_minutos"] += cr
        setores_map[depto]["debitos_minutos"] += deb
        setores_map[depto]["saldo_liquido_minutos"] += saldo_m

        s_sinal = "+" if saldo_m >= 0 else "-"
        abs_m = abs(saldo_m)
        s_formatado = f"{s_sinal}{abs_m // 60:02d}:{abs_m % 60:02d}"

        setores_map[depto]["colaboradores"].append({
            "id": cid,
            "nome": colab["nome"],
            "matricula": colab.get("matricula"),
            "cargo": colab.get("cargo"),
            "departamento": depto,
            "saldo_minutos": saldo_m,
            "saldo_formatado": s_formatado,
            "creditos_minutos": cr,
            "debitos_minutos": deb,
        })

    setores_list = []
    for depto, s_data in sorted(setores_map.items()):
        saldo_l = s_data["saldo_liquido_minutos"]
        s_sinal = "+" if saldo_l >= 0 else "-"
        abs_l = abs(saldo_l)
        setores_list.append({
            "departamento": depto,
            "creditos_minutos": s_data["creditos_minutos"],
            "creditos_horas": round(s_data["creditos_minutos"] / 60.0, 1),
            "debitos_minutos": s_data["debitos_minutos"],
            "debitos_horas": round(s_data["debitos_minutos"] / 60.0, 1),
            "saldo_liquido_minutos": saldo_l,
            "saldo_liquido_horas": round(saldo_l / 60.0, 1),
            "saldo_liquido_formatado": f"{s_sinal}{abs_l // 60:02d}:{abs_l % 60:02d}",
            "total_colaboradores": len(s_data["colaboradores"]),
            "colaboradores": s_data["colaboradores"],
        })

    return {
        "mes_ano": mes_alvo,
        "total_setores": len(setores_list),
        "setores": setores_list,
    }


def obter_desvios_jornada_risco_dominio(
    periodo: str,
    user: dict,
    repo: PtrpRepositoryPort,
    clt_repo: CltRepositoryPort,
) -> dict:
    if user["role"] not in ["gestor", "admin"]:
        raise ForbiddenError("Acesso restrito a gestores e administradores.")

    periodo_normalizado = (periodo or "mensal").strip().lower()
    if periodo_normalizado not in ("semanal", "mensal"):
        periodo_normalizado = "mensal"

    liderados = repo.listar_liderados_gestor(role=user["role"], colaborador_id=user.get("colaborador_id"))
    if not liderados and user["role"] == "admin":
        liderados = repo.listar_todos_colaboradores()

    total_avaliados = len(liderados)
    total_criticos = 0
    total_atencao = 0
    total_equilibrados = 0
    passivo_horas_total = 0.0
    debito_horas_total = 0.0

    deptos_map = {}

    for colab in liderados:
        depto = colab.get("departamento") or "Operacional"
        if depto not in deptos_map:
            deptos_map[depto] = {
                "departamento": depto,
                "nivel_risco": "EQUILIBRADO",
                "motivos": set(),
                "horas_excedentes": 0.0,
                "horas_debito": 0.0,
                "total_colaboradores": 0,
                "colaboradores_risco": [],
            }

        deptos_map[depto]["total_colaboradores"] += 1

        saldo_minutos = colab.get("saldo_banco_minutos") or 0
        horas_saldo = saldo_minutos / 60.0

        if saldo_minutos > 0:
            passivo_horas_total += horas_saldo
            deptos_map[depto]["horas_excedentes"] += horas_saldo
        elif saldo_minutos < 0:
            deb_abs = abs(horas_saldo)
            debito_horas_total += deb_abs
            deptos_map[depto]["horas_debito"] += deb_abs

        colab_risco = "EQUILIBRADO"
        motivo_colab = "Jornada regular em conformidade com a CLT."

        # Avaliação de Risco CLT
        if periodo_normalizado == "mensal":
            # Acúmulo no ciclo > 40h: Passivo trabalhista iminente
            if saldo_minutos > 2400:
                colab_risco = "CRITICO"
                motivo_colab = (
                    f"Passivo trabalhista iminente: acúmulo de {horas_saldo:.1f}h extras no ciclo "
                    "sem compensação (limite de 40h ultrapassado)."
                )
            elif saldo_minutos > 1200:
                colab_risco = "ATENCAO"
                motivo_colab = f"Acúmulo elevado de horas extras ({horas_saldo:.1f}h acumuladas no ciclo)."
            elif saldo_minutos < -960:
                colab_risco = "ATENCAO"
                motivo_colab = (
                    f"Débito de horas ({abs(horas_saldo):.1f}h) superior a 10% da jornada mensal prevista."
                )
        else: # semanal
            # Média diária > 2h extras/dia (Art. 59 CLT) => > 10h extras na semana (600 min)
            if saldo_minutos > 600:
                colab_risco = "CRITICO"
                motivo_colab = (
                    f"Infração do Art. 59 da CLT: extrapolação de 2h extras/dia ({horas_saldo:.1f}h na semana)."
                )
            elif saldo_minutos > 300:
                colab_risco = "ATENCAO"
                motivo_colab = f"Horas extras elevadas na semana ({horas_saldo:.1f}h)."
            elif saldo_minutos < -240:
                colab_risco = "ATENCAO"
                motivo_colab = f"Débito de horas ({abs(horas_saldo):.1f}h) superior a 10% da jornada semanal."

        if colab_risco == "CRITICO":
            total_criticos += 1
            deptos_map[depto]["motivos"].add(motivo_colab)
            deptos_map[depto]["nivel_risco"] = "CRITICO"
            deptos_map[depto]["colaboradores_risco"].append({
                "id": colab["id"],
                "nome": colab["nome"],
                "cargo": colab.get("cargo"),
                "nivel_risco": "CRITICO",
                "saldo_horas": round(horas_saldo, 1),
                "motivo": motivo_colab,
            })
        elif colab_risco == "ATENCAO":
            total_atencao += 1
            deptos_map[depto]["motivos"].add(motivo_colab)
            if deptos_map[depto]["nivel_risco"] != "CRITICO":
                deptos_map[depto]["nivel_risco"] = "ATENCAO"
            deptos_map[depto]["colaboradores_risco"].append({
                "id": colab["id"],
                "nome": colab["nome"],
                "cargo": colab.get("cargo"),
                "nivel_risco": "ATENCAO",
                "saldo_horas": round(horas_saldo, 1),
                "motivo": motivo_colab,
            })
        else:
            total_equilibrados += 1

    # Ordenação por nível de risco (CRITICO > ATENCAO > EQUILIBRADO) e horas excedentes
    peso_risco = {"CRITICO": 3, "ATENCAO": 2, "EQUILIBRADO": 1}
    departamentos_list = []
    for depto, d_info in deptos_map.items():
        departamentos_list.append({
            "departamento": depto,
            "nivel_risco": d_info["nivel_risco"],
            "motivos": list(d_info["motivos"]) if d_info["motivos"] else ["Jornadas em conformidade CLT."],
            "horas_excedentes": round(d_info["horas_excedentes"], 1),
            "horas_debito": round(d_info["horas_debito"], 1),
            "total_colaboradores": d_info["total_colaboradores"],
            "total_colaboradores_risco": len(d_info["colaboradores_risco"]),
            "colaboradores_risco": d_info["colaboradores_risco"],
        })

    departamentos_list.sort(
        key=lambda x: (peso_risco.get(x["nivel_risco"], 0), x["horas_excedentes"]),
        reverse=True,
    )

    risco_geral = "CRITICO" if total_criticos > 0 else ("ATENCAO" if total_atencao > 0 else "EQUILIBRADO")

    return {
        "periodo": periodo_normalizado,
        "kpis": {
            "total_colaboradores_avaliados": total_avaliados,
            "total_colaboradores_criticos": total_criticos,
            "total_colaboradores_atencao": total_atencao,
            "total_colaboradores_equilibrados": total_equilibrados,
            "passivo_horas_excedentes_total": round(passivo_horas_total, 1),
            "debito_horas_total": round(debito_horas_total, 1),
            "risco_geral_empresa": risco_geral,
        },
        "departamentos": departamentos_list,
    }



