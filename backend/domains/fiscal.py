"""
Domínio 4 — Compliance Fiscal (AFD/AEJ Portaria 671) & Exportação de Folha (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de `FiscalRepositoryPort`, `CltRepositoryPort`, `Portaria671AFD`,
`CalculationEngine`, `SecurityEngine` e `DomainError`.
"""
from datetime import date, timedelta
from typing import Optional
from pydantic import BaseModel

from ..core.exceptions import (
    BusinessRuleError,
    UnprocessableDomainError,
)
from ..core.ports import FiscalRepositoryPort, CltRepositoryPort
from ..portaria671 import Portaria671AFD
from ..calculation_engine import CalculationEngine
from ..security import SecurityEngine
from .clt import apurar_tratamento_mensal


# ==========================================
# Contratos de Entrada — Domínio 4 (Fiscal & Folha)
# ==========================================
class ExportarFolhaRequest(BaseModel):
    empresa_id: int = 1
    mes_ano: str
    previa: bool = False


class ExportarFolhaUseCase:
    """Caso de Uso explícito para Exportação de Folha de Pagamento com DIP."""

    def __init__(self, repo: FiscalRepositoryPort, clt_repo: CltRepositoryPort):
        self.repo = repo
        self.clt_repo = clt_repo

    def execute(
        self,
        empresa_id: int,
        mes_ano: str,
        previa: bool,
        user: dict,
        client_ip: str = "127.0.0.1"
    ) -> dict:
        return executar_exportacao_folha_dominio(
            empresa_id=empresa_id,
            mes_ano=mes_ano,
            previa=previa,
            user=user,
            repo=self.repo,
            clt_repo=self.clt_repo,
            client_ip=client_ip
        )


def verificar_integridade_fiscal_dominio(repo: FiscalRepositoryPort) -> dict:
    registros = repo.listar_todas_marcacoes_ordenadas()
    return Portaria671AFD.verificar_integridade_cadeia(registros)


def gerar_afd_fiscal_dominio(
    data_inicio: Optional[str],
    data_fim: Optional[str],
    user: dict,
    repo: FiscalRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Método único de domínio para geração do AFD Portaria 671 (retorna payload puro sem FastAPI Response).
    """
    empresa = repo.obter_empresa_padrao()
    marcacoes = repo.listar_marcacoes_intervalo(data_inicio=data_inicio, data_fim=data_fim)

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="EXPORTACAO_FISCAL",
        tipo_recurso="EXPORTACAO_FISCAL_AFD",
        recurso_id=f"{data_inicio or 'INICIO'}..{data_fim or 'FIM'}",
        detalhes=f"Exportação AFD Portaria 671 ({len(marcacoes)} registros)",
        ip_origem=client_ip
    )

    conteudo_afd = Portaria671AFD.gerar_afd_completo(
        empresa, marcacoes, data_inicio=data_inicio, data_fim=data_fim
    )
    return {
        "conteudo": conteudo_afd,
        "media_type": "text/plain; charset=utf-8",
        "filename": f"AFD_Portaria671_{empresa.get('cnpj', '')}.txt"
    }


def _obter_intervalo_mes(mes_ano: str) -> tuple[str, str]:
    ano, mes = map(int, mes_ano.split("-"))
    if mes == 12:
        ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
    else:
        ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day
    return f"{mes_ano}-01", f"{mes_ano}-{ultimo_dia:02d}"


def gerar_aej_fiscal_dominio(
    mes_ano: Optional[str],
    data_inicio: Optional[str],
    data_fim: Optional[str],
    colaborador_id: Optional[int],
    user: dict,
    repo: FiscalRepositoryPort,
    clt_repo: CltRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    if mes_ano:
        dt_inicio, dt_fim = _obter_intervalo_mes(mes_ano)
    elif data_inicio and data_fim:
        dt_inicio = data_inicio
        dt_fim = data_fim
        mes_ano = dt_inicio[:7]
    else:
        mes_ano = date.today().strftime("%Y-%m")
        dt_inicio, dt_fim = _obter_intervalo_mes(mes_ano)

    periodo = {
        "mes_ano": mes_ano,
        "data_inicio": dt_inicio,
        "data_fim": dt_fim
    }

    empresa = repo.obter_empresa_padrao()
    colaboradores = repo.listar_colaboradores_fiscal(
        role=user["role"],
        usuario_colaborador_id=user.get("colaborador_id"),
        filtro_colaborador_id=colaborador_id
    )
    colaboradores_detalhes = []

    for colab in colaboradores:
        cid = colab["id"]
        horario_contratual = {
            "escala_tipo": colab.get("escala_tipo", "5x2"),
            "jornada_diaria_minutos": colab.get("jornada_diaria_minutos", 480),
            "horario_entrada": colab.get("horario_entrada", "08:00"),
            "horario_saida_intervalo": colab.get("horario_saida_intervalo", "12:00"),
            "horario_retorno_intervalo": colab.get("horario_retorno_intervalo", "13:00"),
            "horario_saida": colab.get("horario_saida", "17:00")
        }

        marcacoes_raw = repo.listar_marcacoes_intervalo(
            data_inicio=dt_inicio, data_fim=dt_fim, colaborador_id=cid
        )
        marcacoes_rep_p = [
            {
                "nsr": m["nsr"],
                "data_hora_marcacao": m["data_hora_marcacao"],
                "tipo_coletor": m["tipo_coletor"],
                "indicador_conexao": m["indicador_conexao"],
                "hash_sha256": m["hash_sha256"]
            }
            for m in marcacoes_raw
        ]

        ajustes_inclusao = repo.listar_ajustes_intervalo(
            colaborador_id=cid, data_inicio=dt_inicio, data_fim=dt_fim, apenas_inclusao=True
        )
        marcacoes_incluidas_ptrp = [
            {
                "id": aj["id"],
                "tipo": "INCLUSAO_GESTOR",
                "tipo_ajuste": aj["tipo_ajuste"],
                "data_ajuste": aj["data_ajuste"],
                "hora_ajuste": aj["hora_ajuste"],
                "autor": aj.get("aprovado_por") or "Gestor Responsável",
                "justificativa": aj["justificativa"],
                "status": aj["status"],
                "data_aprovacao": aj.get("data_aprovacao")
            }
            for aj in ajustes_inclusao
        ]

        ajustes_outros = repo.listar_ajustes_intervalo(
            colaborador_id=cid, data_inicio=dt_inicio, data_fim=dt_fim, apenas_inclusao=False
        )
        ausencias_abonos = [
            {
                "id": aj["id"],
                "tipo_ajuste": aj["tipo_ajuste"],
                "data_ajuste": aj["data_ajuste"],
                "hora_ajuste": aj.get("hora_ajuste") or "00:00",
                "motivo_legal": aj.get("motivo_legal"),
                "justificativa": aj["justificativa"],
                "anexo_nome": aj.get("anexo_nome"),
                "status": aj["status"],
                "autor": aj.get("aprovado_por") or "Gestor Responsável",
                "data_aprovacao": aj.get("data_aprovacao")
            }
            for aj in ajustes_outros
        ]

        try:
            tratamento = apurar_tratamento_mensal(cid, mes_ano, user, repo=clt_repo)
            totais = tratamento["totais"]
        except Exception:
            totais = {
                "trabalhado_minutos": 0,
                "previsto_minutos": 0,
                "he_50_minutos": 0,
                "he_100_minutos": 0,
                "noturno_minutos": 0,
                "atraso_minutos": 0,
                "faltas_dias": 0,
                "saldo_banco_minutos": 0
            }

        colaboradores_detalhes.append({
            "id": colab["id"],
            "nome": colab["nome"],
            "cpf": colab["cpf"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "matricula": colab["matricula"],
            "cargo": colab["cargo"],
            "departamento": colab["departamento"],
            "horario_contratual": horario_contratual,
            "marcacoes_rep_p": marcacoes_rep_p,
            "marcacoes_incluidas_ptrp": marcacoes_incluidas_ptrp,
            "ausencias_abonos": ausencias_abonos,
            "totais_apurados": totais
        })

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="EXPORTACAO_FISCAL",
        tipo_recurso="EXPORTACAO_FISCAL_AEJ",
        recurso_id=mes_ano,
        detalhes=f"Exportação AEJ Portaria 671 para competência {mes_ano}",
        ip_origem=client_ip
    )

    return Portaria671AFD.gerar_estrutura_aej(empresa, colaboradores_detalhes, periodo)


def executar_exportacao_folha_dominio(
    empresa_id: int,
    mes_ano: str,
    previa: bool,
    user: dict,
    repo: FiscalRepositoryPort,
    clt_repo: CltRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    comp = repo.obter_competencia(mes_ano)
    esta_fechada = bool(comp and comp.get("status") == "FECHADO")
    versao_comp = (comp.get("versao_atual") or 1) if comp else 1

    if not esta_fechada and not previa:
        raise BusinessRuleError(
            "Competência aberta. Exportações oficiais só são permitidas para competências fechadas. Utilize previa=true para simulação."
        )

    empresa = repo.buscar_empresa_por_id(empresa_id)
    rubricas_map = repo.listar_rubricas_empresa(empresa["id"])
    colaboradores = repo.listar_colaboradores_fiscal(
        role=user["role"],
        usuario_colaborador_id=user.get("colaborador_id"),
        empresa_id=empresa["id"]
    )

    eventos_exportados = []
    eventos_sem_rubrica = set()

    for colab in colaboradores:
        tratamento = apurar_tratamento_mensal(colab["id"], mes_ano, user, repo=clt_repo)
        tot = tratamento["totais"]

        mapa_valores = [
            ("HORAS_NORMAIS", tot["trabalhado_minutos"]),
            ("HORAS_EXTRAS_50", tot["he_50_minutos"]),
            ("HORAS_EXTRAS_100", tot["he_100_minutos"]),
            ("ADICIONAL_NOTURNO", tot["noturno_minutos"]),
            ("ATRASOS", tot["atraso_minutos"]),
            ("FALTAS", tot["faltas_dias"] * (colab.get("jornada_diaria_minutos") or 480)),
            ("BANCO_HORAS", abs(tot["saldo_banco_minutos"]))
        ]

        for tipo_ev, val_min in mapa_valores:
            if val_min > 0:
                if tipo_ev not in rubricas_map:
                    eventos_sem_rubrica.add(tipo_ev)
                else:
                    rub = rubricas_map[tipo_ev]
                    eventos_exportados.append({
                        "colaborador_id": colab["id"],
                        "matricula": colab["matricula"],
                        "colaborador_nome": colab["nome"],
                        "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
                        "tipo_evento": tipo_ev,
                        "codigo_rubrica": rub["codigo_rubrica"],
                        "descricao_rubrica": rub["descricao"],
                        "valor_minutos": val_min,
                        "horas_formatadas": CalculationEngine.formatar_minutos_para_hhmm(val_min),
                        "horas_decimais": round(val_min / 60.0, 2)
                    })

    if eventos_sem_rubrica:
        faltantes_str = ", ".join(sorted(eventos_sem_rubrica))
        raise UnprocessableDomainError(
            f"Eventos sem rubrica configurada: {faltantes_str}. Cadastre as rubricas antes de exportar."
        )

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="EXPORTACAO_FOLHA",
        tipo_recurso="EXPORTACAO_FOLHA_PAGAMENTO",
        recurso_id=mes_ano,
        detalhes=f"Exportação de folha {'PRÉVIA' if previa or not esta_fechada else 'OFICIAL'} da competência {mes_ano} ({len(eventos_exportados)} eventos)",
        ip_origem=client_ip
    )

    oficial = bool(esta_fechada and not previa)
    return {
        "oficial": oficial,
        "aviso": None if oficial else "PRÉVIA PROVISÓRIA - COMPETÊNCIA ABERTA OU SIMULAÇÃO NÃO OFICIAL",
        "competencia": mes_ano,
        "versao": versao_comp,
        "empresa": {
            "id": empresa["id"],
            "razao_social": empresa["razao_social"],
            "cnpj": empresa["cnpj"]
        },
        "quantidade_eventos": len(eventos_exportados),
        "eventos": eventos_exportados
    }


def exportar_folha_legado_dominio(
    mes_ano: str,
    user: dict,
    repo: FiscalRepositoryPort,
    clt_repo: CltRepositoryPort
) -> dict:
    colaboradores = repo.listar_colaboradores_fiscal(
        role=user["role"],
        usuario_colaborador_id=user.get("colaborador_id")
    )

    linhas_folha = []
    for colab in colaboradores:
        tratamento = apurar_tratamento_mensal(colab["id"], mes_ano, user, repo=clt_repo)
        tot = tratamento["totais"]

        linhas_folha.append({
            "matricula": colab["matricula"],
            "colaborador": colab["nome"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "competencia": mes_ano,
            "rubricas": [
                {"codigo": "001", "descricao": "Horas Normais Trabalhadas", "horas": tot["trabalhado_formatado"], "minutos": tot["trabalhado_minutos"]},
                {"codigo": "050", "descricao": "Horas Extras 50%", "horas": tot["he_50_formatado"], "minutos": tot["he_50_minutos"]},
                {"codigo": "100", "descricao": "Horas Extras 100% (Domingo/Feriado)", "horas": tot["he_100_formatado"], "minutos": tot["he_100_minutos"]},
                {"codigo": "200", "descricao": "Adicional Noturno (com hora ficta)", "horas": tot["noturno_formatado"], "minutos": tot["noturno_minutos"]},
                {"codigo": "301", "descricao": "Desconto de Atrasos / Saídas Antecipadas", "horas": tot["atraso_formatado"], "minutos": tot["atraso_minutos"]},
                {"codigo": "302", "descricao": "Desconto de Faltas Integrais", "horas": f"{tot['faltas_dias'] * 8}:00", "minutos": tot["faltas_dias"] * 480},
                {"codigo": "400", "descricao": "Crédito/Débito Banco de Horas", "horas": tot["saldo_banco_formatado"], "minutos": tot["saldo_banco_minutos"]}
            ]
        })

    return {
        "competencia": mes_ano,
        "formato": "Layout Padrão Integração Folha / eSocial",
        "quantidade_colaboradores": len(linhas_folha),
        "registros": linhas_folha
    }
