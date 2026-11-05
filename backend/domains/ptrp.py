import hashlib
from datetime import datetime, date
from typing import Optional, List
from fastapi import HTTPException, Request
from pydantic import BaseModel, field_validator

from ..database import get_connection
from .identidade import registrar_auditoria_lgpd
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
# Serviços do Domínio 3 — Ajustes PTRP (Sem Duplicação)
# ==========================================
def criar_ajuste_dominio(req: AjusteRequest, user: dict) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        mes_ano = req.data_ajuste[:7]
        c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        if comp and comp["status"] == "FECHADO":
            raise HTTPException(
                status_code=400,
                detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
            )

        if user["role"] == "colaborador":
            colab_id = user.get("colaborador_id")
            if req.colaborador_id and req.colaborador_id != colab_id:
                raise HTTPException(
                    status_code=403,
                    detail="Você só pode solicitar ajustes para seu próprio registro de ponto."
                )
            status_inicial = "PENDENTE"
            aprovador_str = None
            aprovador_usuario_id = None
            data_aprovacao = None
        elif user["role"] == "gestor":
            colab_id = req.colaborador_id or user.get("colaborador_id")
            if colab_id == user.get("colaborador_id"):
                raise HTTPException(
                    status_code=403,
                    detail="Violação de Governança (EC-002): Auto-aprovação de ajuste proibida para gestores. A solicitação deve ser encaminhada ao Admin/RH."
                )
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

        c.execute("""
        INSERT INTO ajustes (
            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, 
            marcacao_id, justificativa, motivo_legal, anexo_nome, 
            status, aprovado_por, aprovador_usuario_id, data_aprovacao
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            colab_id, req.data_ajuste, req.hora_ajuste or "00:00", req.tipo_ajuste,
            req.marcacao_id, req.justificativa, req.motivo_legal or "Artigo 473 CLT / Solicitação do Colaborador",
            req.anexo_nome, status_inicial, aprovador_str, aprovador_usuario_id, data_aprovacao
        ))
        ajuste_id = c.lastrowid

        if status_inicial == "APROVADO" and req.tipo_ajuste == "DESCONSIDERAR_PONTO" and req.marcacao_id:
            c.execute("""
            UPDATE marcacoes 
            SET desconsiderada = 1, motivo_desconsideracao = ? 
            WHERE id = ?
            """, (req.justificativa, req.marcacao_id))

        conn.commit()
        return {
            "sucesso": True,
            "mensagem": "Ajuste registrado e auditado com sucesso!" if status_inicial == "APROVADO" else "Solicitação de ajuste enviada para aprovação do gestor!",
            "ajuste_id": ajuste_id,
            "status": status_inicial
        }
    finally:
        conn.close()


def listar_ajustes_dominio(colaborador_id: Optional[int], user: dict) -> List[dict]:
    conn = get_connection()
    try:
        c = conn.cursor()
        if user["role"] == "colaborador":
            colaborador_id = user["colaborador_id"]

        if colaborador_id:
            c.execute("""
            SELECT a.*, c.nome as colaborador_nome, c.matricula 
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            WHERE a.colaborador_id = ?
            ORDER BY a.id DESC
            """, (colaborador_id,))
        else:
            c.execute("""
            SELECT a.*, c.nome as colaborador_nome, c.matricula 
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            ORDER BY a.id DESC
            """)

        rows = []
        for r in c.fetchall():
            d = dict(r)
            if user["role"] == "gestor" and d["colaborador_id"] != user["colaborador_id"]:
                if d.get("tipo_ajuste") == "ABONO_ATESTADO":
                    d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                    d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
            rows.append(d)
        return rows
    finally:
        conn.close()


def detalhar_ajuste_dominio(ajuste_id: int, request: Request, user: dict) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("""
        SELECT a.*, c.nome as colaborador_nome, c.matricula
        FROM ajustes a
        JOIN colaboradores c ON a.colaborador_id = c.id
        WHERE a.id = ?
        """, (ajuste_id,))
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Ajuste não encontrado.")

        d = dict(row)
        if user["role"] == "colaborador" and d["colaborador_id"] != user.get("colaborador_id"):
            raise HTTPException(status_code=403, detail="Acesso negado a ajuste de outro colaborador.")

        client_ip = request.client.host if request.client else "127.0.0.1"

        if user["role"] == "gestor" and d["colaborador_id"] != user.get("colaborador_id"):
            if d.get("tipo_ajuste") == "ABONO_ATESTADO":
                d["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                d["anexo_nome"] = "[Restrito a Medicina do Trabalho]"
        else:
            if d.get("tipo_ajuste") == "ABONO_ATESTADO" or "CID" in (d.get("motivo_legal") or "").upper():
                registrar_auditoria_lgpd(
                    conn=conn,
                    usuario_id=user.get("id"),
                    acao="LEITURA_DADO_SENSIVEL",
                    tipo_recurso="DADO_SAUDE_CID",
                    recurso_id=str(ajuste_id),
                    detalhes=f"Leitura de atestado/CID do ajuste #{ajuste_id} ({d.get('justificativa', '')})",
                    ip_origem=client_ip
                )
        return d
    finally:
        conn.close()


def processar_decisao_ajuste(
    ajuste_id: int,
    acao: str,
    justificativa_decisao: Optional[str],
    user: dict
) -> dict:
    """
    Método único de domínio para aprovação ou rejeição de ajustes (elimina triplicação em main.py).
    """
    if user["role"] not in ["gestor", "admin"]:
        raise HTTPException(status_code=403, detail="Apenas gestores e administradores podem aprovar ou rejeitar ajustes.")

    if acao not in ["APROVADO", "REJEITADO"]:
        raise HTTPException(status_code=400, detail="Ação inválida. Use 'APROVADO' ou 'REJEITADO'.")

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM ajustes WHERE id = ?", (ajuste_id,))
        aj = c.fetchone()
        if not aj:
            raise HTTPException(status_code=404, detail="Solicitação de ajuste não encontrada.")

        mes_ano = aj["data_ajuste"][:7]
        c.execute("SELECT status FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        if comp and comp["status"] == "FECHADO":
            raise HTTPException(
                status_code=400,
                detail="Competência fechada. Para realizar ajustes, realize a reabertura formal da competência."
            )

        if user["role"] == "gestor" and aj["colaborador_id"] == user.get("colaborador_id"):
            raise HTTPException(
                status_code=403,
                detail="Violação de Governança (EC-002): Você não pode aprovar ou rejeitar seu próprio ajuste."
            )

        aprovador_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        decisao_padrao = "Aprovado pelo gestor" if acao == "APROVADO" else "Rejeitado pelo gestor"
        decisao_texto = justificativa_decisao or decisao_padrao

        c.execute("""
        UPDATE ajustes 
        SET status = ?, 
            aprovado_por = ?, 
            aprovador_usuario_id = ?,
            justificativa_decisao = ?,
            data_aprovacao = ? 
        WHERE id = ?
        """, (acao, aprovador_str, user["id"], decisao_texto, now_str, ajuste_id))

        if acao == "APROVADO" and aj["tipo_ajuste"] == "DESCONSIDERAR_PONTO" and aj["marcacao_id"]:
            c.execute("""
            UPDATE marcacoes 
            SET desconsiderada = 1, motivo_desconsideracao = ? 
            WHERE id = ?
            """, (aj["justificativa"], aj["marcacao_id"]))

        conn.commit()
    finally:
        conn.close()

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


def obter_dashboard_gestor_dominio(user: dict) -> dict:
    if user["role"] not in ["gestor", "admin"]:
        raise HTTPException(status_code=403, detail="Acesso restrito a gestores e administradores.")

    conn = get_connection()
    try:
        c = conn.cursor()
        if user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores ORDER BY nome ASC")
            liderados = [dict(r) for r in c.fetchall()]
        else:
            c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? ORDER BY nome ASC", (user["colaborador_id"],))
            rows = c.fetchall()
            if not rows:
                c.execute("SELECT * FROM colaboradores WHERE id != ? ORDER BY nome ASC", (user.get("colaborador_id") or 0,))
                rows = c.fetchall()
            liderados = [dict(r) for r in rows]

        liderados_ids = [l["id"] for l in liderados]

        pendencias = []
        if liderados_ids:
            placeholders = ",".join("?" for _ in liderados_ids)
            c.execute(f"""
            SELECT a.id, a.colaborador_id, a.data_ajuste, a.hora_ajuste, a.tipo_ajuste, 
                   a.justificativa, a.status, c.nome as colaborador_nome, c.cargo
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            WHERE a.status = 'PENDENTE' AND a.colaborador_id IN ({placeholders})
            ORDER BY a.id DESC
            """, liderados_ids)
            for row in c.fetchall():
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

            c.execute("""
            SELECT COUNT(*) as qtd FROM marcacoes 
            WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
            """, (colab["id"], f"{hoje_str}%"))
            qtd_marcacoes_hoje = c.fetchone()["qtd"]

            tem_pendencia = any(p["colaborador_id"] == colab["id"] for p in pendencias)
            is_dia_util = date.today().weekday() < 5

            status_escala = "Ok"
            if tem_pendencia or (is_dia_util and qtd_marcacoes_hoje == 0 and colab.get("escala_tipo") == "5x2"):
                status_escala = "Pendente"

            horario_previsto = f"{colab.get('horario_entrada') or '08:00'} às {colab.get('horario_saida') or '17:00'}"
            escala_label = f"{colab.get('escala_tipo') or '5x2'} (Seg a Sex)" if colab.get("escala_tipo") == "5x2" else f"{colab.get('escala_tipo') or '12x36'} (Plantonista)"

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
    finally:
        conn.close()


# ==========================================
# Serviços do Domínio 3 — Ciclo de Competências & Assinatura do Espelho
# ==========================================
def fechar_competencia_dominio(mes_ano: str, user: dict) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        autor_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"

        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()

        if comp:
            versao_atual = comp["versao_atual"] or 1
            c.execute("""
            UPDATE competencias 
            SET status = 'FECHADO', fechado_em = ?, fechado_por = ?
            WHERE mes_ano = ?
            """, (now_str, autor_str, mes_ano))
        else:
            versao_atual = 1
            c.execute("""
            INSERT INTO competencias (mes_ano, status, versao_atual, fechado_em, fechado_por)
            VALUES (?, 'FECHADO', 1, ?, ?)
            """, (mes_ano, now_str, autor_str))

        c.execute("SELECT * FROM colaboradores ORDER BY id ASC")
        colaboradores = [dict(r) for r in c.fetchall()]

        espelhos_gerados = []
        for colab in colaboradores:
            cid = colab["id"]
            try:
                tratamento = apurar_tratamento_mensal(cid, mes_ano, {"role": "admin", "colaborador_id": None})
                tot = tratamento["totais"]
            except Exception:
                tot = {
                    "trabalhado_formatado": "00:00",
                    "he_50_formatado": "00:00",
                    "he_100_formatado": "00:00",
                    "noturno_formatado": "00:00",
                    "saldo_banco_minutos": 0
                }

            c.execute("""
            SELECT id FROM espelho_mensal 
            WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
            """, (cid, mes_ano, versao_atual))
            esp_row = c.fetchone()

            if esp_row:
                c.execute("""
                UPDATE espelho_mensal 
                SET total_horas_trabalhadas = ?,
                    total_horas_extras_50 = ?,
                    total_horas_extras_100 = ?,
                    total_adicional_noturno = ?,
                    saldo_mes_minutos = ?,
                    status = 'FECHADO'
                WHERE id = ?
                """, (
                    tot["trabalhado_formatado"],
                    tot["he_50_formatado"],
                    tot["he_100_formatado"],
                    tot["noturno_formatado"],
                    tot["saldo_banco_minutos"],
                    esp_row["id"]
                ))
            else:
                c.execute("""
                INSERT INTO espelho_mensal (
                    colaborador_id, mes_ano, versao,
                    total_horas_trabalhadas, total_horas_extras_50,
                    total_horas_extras_100, total_adicional_noturno,
                    saldo_mes_minutos, assinado_colaborador, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'FECHADO')
                """, (
                    cid, mes_ano, versao_atual,
                    tot["trabalhado_formatado"],
                    tot["he_50_formatado"],
                    tot["he_100_formatado"],
                    tot["noturno_formatado"],
                    tot["saldo_banco_minutos"]
                ))

            espelhos_gerados.append({
                "colaborador_id": cid,
                "nome": colab["nome"],
                "versao": versao_atual,
                "status": "FECHADO"
            })

        conn.commit()
    finally:
        conn.close()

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


def reabrir_competencia_dominio(mes_ano: str, req: Optional[ReabrirCompetenciaRequest], user: dict) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        if not comp:
            raise HTTPException(status_code=404, detail=f"Competência {mes_ano} não encontrada.")

        versao_anterior = comp["versao_atual"] or 1
        nova_versao = versao_anterior + 1
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        autor_str = f"{user.get('colaborador_nome') or user['email']} ({user['role'].upper()})"
        motivo_str = (req.motivo if req and req.motivo else "Reabertura formal para ajustes retroativos")

        c.execute("""
        UPDATE competencias 
        SET status = 'ABERTO', 
            versao_atual = ?, 
            reaberto_em = ?, 
            reaberto_por = ?,
            motivo_reabertura = ?
        WHERE mes_ano = ?
        """, (nova_versao, now_str, autor_str, motivo_str, mes_ano))

        c.execute("SELECT id FROM colaboradores ORDER BY id ASC")
        colaboradores_ids = [r["id"] for r in c.fetchall()]

        for cid in colaboradores_ids:
            c.execute("""
            SELECT id FROM espelho_mensal 
            WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
            """, (cid, mes_ano, nova_versao))
            if not c.fetchone():
                c.execute("""
                INSERT INTO espelho_mensal (
                    colaborador_id, mes_ano, versao, assinado_colaborador, status
                ) VALUES (?, ?, ?, 0, 'ABERTO')
                """, (cid, mes_ano, nova_versao))

        conn.commit()
    finally:
        conn.close()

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


def consultar_competencia_dominio(mes_ano: str) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        c.execute("""
        SELECT e.*, c.nome as colaborador_nome 
        FROM espelho_mensal e
        JOIN colaboradores c ON e.colaborador_id = c.id
        WHERE e.mes_ano = ?
        ORDER BY e.colaborador_id ASC, e.versao ASC
        """, (mes_ano,))
        espelhos = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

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


def assinar_espelho_dominio(req: AssinarEspelhoRequest, request: Request, user: dict) -> dict:
    colab_id = req.colaborador_id or user.get("colaborador_id")
    if not colab_id:
        raise HTTPException(status_code=400, detail="Identificação do colaborador ausente.")

    if user["role"] == "colaborador" and user.get("colaborador_id") != colab_id:
        raise HTTPException(status_code=403, detail="Você só pode assinar o seu próprio espelho de ponto.")

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (req.mes_ano,))
        comp = c.fetchone()
        if not comp or comp["status"] != "FECHADO":
            c.execute("""
            SELECT status, versao FROM espelho_mensal 
            WHERE colaborador_id = ? AND mes_ano = ? 
            ORDER BY versao DESC LIMIT 1
            """, (colab_id, req.mes_ano))
            esp_check = c.fetchone()
            if not esp_check or esp_check["status"] != "FECHADO":
                raise HTTPException(
                    status_code=400,
                    detail="O espelho só pode ser assinado após o fechamento formal da competência."
                )
            versao_alvo = esp_check["versao"] or 1
        else:
            versao_alvo = comp["versao_atual"] or 1

        client_ip = request.client.host if request.client else "127.0.0.1"
        x_forwarded_for = request.headers.get("X-Forwarded-For")
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(",")[0].strip()

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if req.hash_conteudo:
            hash_espelho = req.hash_conteudo
        else:
            raw_to_hash = f"ESPELHO|COLAB:{colab_id}|MES:{req.mes_ano}|VERSAO:{versao_alvo}|TIMESTAMP:{now_str}|IP:{client_ip}"
            hash_espelho = hashlib.sha256(raw_to_hash.encode("utf-8")).hexdigest()

        c.execute("""
        SELECT id FROM espelho_mensal 
        WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
        """, (colab_id, req.mes_ano, versao_alvo))
        existente = c.fetchone()

        if existente:
            c.execute("""
            UPDATE espelho_mensal 
            SET assinado_colaborador = 1,
                data_assinatura = ?,
                ip_assinatura = ?,
                hash_integridade_espelho = ?,
                status = 'FECHADO'
            WHERE id = ?
            """, (now_str, client_ip, hash_espelho, existente["id"]))
        else:
            c.execute("""
            INSERT INTO espelho_mensal (
                colaborador_id, mes_ano, versao, 
                assinado_colaborador, data_assinatura, ip_assinatura, 
                hash_integridade_espelho, status
            ) VALUES (?, ?, ?, 1, ?, ?, ?, 'FECHADO')
            """, (colab_id, req.mes_ano, versao_alvo, now_str, client_ip, hash_espelho))

        conn.commit()
    finally:
        conn.close()

    return {
        "sucesso": True,
        "mensagem": "Espelho de ponto assinado digitalmente pelo colaborador com fé pública!",
        "dados_assinatura": {
            "colaborador_id": colab_id,
            "mes_ano": req.mes_ano,
            "versao": versao_alvo,
            "data_assinatura": now_str,
            "ip_assinatura": client_ip,
            "hash_integridade_espelho": hash_espelho
        }
    }
