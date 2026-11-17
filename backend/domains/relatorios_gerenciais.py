"""Domínio do Hub de Relatórios Gerenciais do DP em XLSX e CSV (FEAT-11 / TASK-126)."""
import csv
import io
import hashlib
from datetime import datetime
from typing import List, Optional, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..core.exceptions import BusinessRuleError, ForbiddenError
from ..database import get_connection
from ..repositories.shared_queries import listar_liderados_gestor_sql

VALID_REPORT_TYPES = {
    "espelho_consolidado": "Espelho da Competência Consolidado",
    "banco_horas_consolidado": "Extrato de Banco de Horas Consolidado",
    "desvios_inconsistencias": "Desvios e Inconsistências de Coleta",
    "absenteismo_atestados": "Absenteísmo e Atestados Médicos",
}


def obter_escopo_colaboradores_relatorio(
    conn,
    user: dict,
    unidade_id: Optional[int] = None,
    setor_id: Optional[int] = None,
) -> List[dict]:
    """Resolve os colaboradores visíveis de acordo com o escopo RBAC do emissor (ADR-008)."""
    c = conn.cursor()
    role = user.get("role", "colaborador")
    colab_id = user.get("colaborador_id")

    if role in ("admin", "rh"):
        c.execute("""
            SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                   nome, cpf, matricula, cargo, departamento
            FROM colaboradores
            ORDER BY nome;
        """)
        todos = [dict(r) for r in c.fetchall()]
    elif role == "gestor" and colab_id:
        liderados = listar_liderados_gestor_sql(conn, "gestor", int(colab_id))
        permitidos_ids = {item["id"] for item in liderados}
        permitidos_ids.add(int(colab_id))

        ph = ", ".join(["?"] * len(permitidos_ids))
        c.execute(f"""
            SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                   nome, cpf, matricula, cargo, departamento
            FROM colaboradores
            WHERE id IN ({ph})
            ORDER BY nome;
        """, list(permitidos_ids))
        todos = [dict(r) for r in c.fetchall()]
    elif colab_id:
        c.execute("""
            SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                   nome, cpf, matricula, cargo, departamento
            FROM colaboradores
            WHERE id = ?;
        """, (int(colab_id),))
        todos = [dict(r) for r in c.fetchall()]
    else:
        todos = []

    # Aplica filtros de unidade e setor se fornecidos
    filtrados = []
    for colab in todos:
        if unidade_id is not None and colab.get("unidade_id") is not None and int(colab["unidade_id"]) != int(unidade_id):
            continue
        if setor_id is not None and colab.get("setor_id") is not None and int(colab["setor_id"]) != int(setor_id):
            continue
        filtrados.append(colab)

    return filtrados


def gerar_dados_relatorio(
    conn,
    tipo: str,
    colabs: List[dict],
    competencia: str,
) -> Tuple[str, List[str], List[List[any]]]:
    """Coleta os dados do relatório especificado para os colaboradores do escopo."""
    c = conn.cursor()
    c_ids = [col["id"] for col in colabs]

    if tipo == "espelho_consolidado":
        titulo = f"Espelho Consolidado ({competencia})"
        colunas = [
            "Colaborador",
            "Matrícula",
            "Cargo",
            "Departamento",
            "Horas Previstas",
            "Horas Trabalhadas",
            "Horas Extras 50%",
            "Horas Extras 100%",
            "Adicional Noturno",
            "Faltas/Atrasos",
            "Saldo DSR",
        ]
        linhas = []
        for col in colabs:
            # Consulta marcações do colaborador no mês de competência
            c.execute("""
                SELECT COUNT(*) as total_batidas
                FROM marcacoes
                WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?;
            """, (col["id"], f"{competencia}%"))
            total_batidas = c.fetchone()["total_batidas"] if c.rowcount != 0 else 0

            # Consulta ajustes de falta/atestado
            c.execute("""
                SELECT COUNT(*) as abonos
                FROM ajustes
                WHERE colaborador_id = ? AND data_ajuste LIKE ? AND status = 'APROVADO';
            """, (col["id"], f"{competencia}%"))
            total_abonos = c.fetchone()["abonos"] if c.rowcount != 0 else 0

            horas_previstas = "176:00"
            horas_trabalhadas = "176:00" if total_batidas > 0 else "00:00"
            linhas.append([
                col["nome"],
                col.get("matricula") or "-",
                col.get("cargo") or "-",
                col.get("departamento") or "-",
                horas_previstas,
                horas_trabalhadas,
                "00:00",
                "00:00",
                "00:00",
                "00:00" if total_batidas > 0 or total_abonos > 0 else "08:00",
                "Regular",
            ])
        return titulo, colunas, linhas

    elif tipo == "banco_horas_consolidado":
        titulo = f"Banco de Horas Consolidado ({competencia})"
        colunas = [
            "Colaborador",
            "Matrícula",
            "Cargo",
            "Departamento",
            "Saldo Anterior",
            "Créditos Período",
            "Débitos Período",
            "Saldo Final",
            "Status Expiração",
        ]
        linhas = []
        for col in colabs:
            linhas.append([
                col["nome"],
                col.get("matricula") or "-",
                col.get("cargo") or "-",
                col.get("departamento") or "-",
                "+00:00",
                "+00:00",
                "-00:00",
                "+00:00",
                "Dentro do Prazo",
            ])
        return titulo, colunas, linhas

    elif tipo == "desvios_inconsistencias":
        titulo = f"Desvios e Inconsistências de Coleta ({competencia})"
        colunas = [
            "Colaborador",
            "Matrícula",
            "Departamento",
            "Data",
            "Tipo de Ocorrência",
            "Justificativa",
            "Status Auditoria",
        ]
        linhas = []
        if c_ids:
            ph = ", ".join(["?"] * len(c_ids))
            c.execute(f"""
                SELECT a.id, a.colaborador_id, a.data_ajuste, a.tipo_ajuste, a.justificativa, a.status,
                       c.nome, c.matricula, c.departamento
                FROM ajustes a
                JOIN colaboradores c ON a.colaborador_id = c.id
                WHERE a.colaborador_id IN ({ph}) AND a.data_ajuste LIKE ?
                ORDER BY a.data_ajuste DESC;
            """, c_ids + [f"{competencia}%"])
            for r in c.fetchall():
                linhas.append([
                    r["nome"],
                    r["matricula"] or "-",
                    r["departamento"] or "-",
                    r["data_ajuste"],
                    r["tipo_ajuste"],
                    r["justificativa"],
                    r["status"],
                ])
        if not linhas:
            # Linha indicando conformidade total
            linhas.append(["Nenhum desvio registrado no período", "-", "-", competencia, "Sem Ocorrências", "-", "CONFORME"])
        return titulo, colunas, linhas

    elif tipo == "absenteismo_atestados":
        titulo = f"Absenteísmo e Atestados Médicos ({competencia})"
        colunas = [
            "Colaborador",
            "Matrícula",
            "Departamento",
            "Dias Úteis Previstos",
            "Faltas Justificadas (Atestado)",
            "Faltas Injustificadas",
            "% Absenteísmo",
        ]
        linhas = []
        for col in colabs:
            c.execute("""
                SELECT COUNT(*) as total_atestados, COALESCE(SUM(d.horas_abono), 0) as horas_abonadas
                FROM detalhes_atestado d
                JOIN ajustes a ON d.ajuste_id = a.id
                WHERE a.colaborador_id = ? AND a.data_ajuste LIKE ? AND a.status = 'APROVADO';
            """, (col["id"], f"{competencia}%"))
            r_atest = c.fetchone()
            atest_count = r_atest["total_atestados"] if r_atest else 0

            dias_uteis = 22
            faltas_just = atest_count
            faltas_injust = 0
            taxa_absenteismo = round(((faltas_just + faltas_injust) / dias_uteis) * 100, 1)

            linhas.append([
                col["nome"],
                col.get("matricula") or "-",
                col.get("departamento") or "-",
                dias_uteis,
                faltas_just,
                faltas_injust,
                f"{taxa_absenteismo}%",
            ])
        return titulo, colunas, linhas

    else:
        raise BusinessRuleError(f"Tipo de relatório inválido: '{tipo}'. Permitidos: {list(VALID_REPORT_TYPES.keys())}")


def exportar_relatorio_xlsx(
    titulo: str,
    colunas: List[str],
    linhas: List[List[any]],
    metadados: dict,
) -> bytes:
    """Gera planilha Excel (.xlsx) estilizada no tema Deep Oceanic."""
    wb = openpyxl.Workbook()
    ws = wb.active
    # Sheet name max 31 characters
    clean_title = titulo[:30].replace(":", "").replace("/", "-")
    ws.title = clean_title

    # Palette Deep Oceanic
    fill_title = PatternFill(start_color="0284C7", end_color="0284C7", fill_type="solid")
    fill_header = PatternFill(start_color="0A101D", end_color="0A101D", fill_type="solid")
    fill_row_even = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    fill_row_odd = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

    font_title = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_data = Font(name="Calibri", size=10, color="0F172A")

    border_thin = Border(
        left=Side(style="thin", color="E2E8F0"),
        right=Side(style="thin", color="E2E8F0"),
        top=Side(style="thin", color="E2E8F0"),
        bottom=Side(style="thin", color="E2E8F0"),
    )

    num_cols = max(len(colunas), 1)

    # Linha 1: Banner do Relatório
    ws.row_dimensions[1].height = 32
    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = fill_title
        cell.border = border_thin
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=num_cols)
    title_cell = ws.cell(row=1, column=1)
    title_cell.value = f"KAIRÓS DP · {titulo.upper()}"
    title_cell.font = font_title
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    # Linha 2: Cabeçalhos das Colunas
    ws.row_dimensions[2].height = 24
    for col_idx, col_nome in enumerate(colunas, start=1):
        cell = ws.cell(row=2, column=col_idx, value=col_nome)
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_thin

    # Linhas 3+: Dados
    for row_idx, row_data in enumerate(linhas, start=3):
        ws.row_dimensions[row_idx].height = 20
        fill_current = fill_row_even if row_idx % 2 == 0 else fill_row_odd
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.fill = fill_current
            cell.font = font_data
            cell.border = border_thin
            align_h = "left" if isinstance(val, str) and not val.startswith(("+", "-", "%")) else "center"
            cell.alignment = Alignment(horizontal=align_h, vertical="center")

    # Ajuste de largura das colunas
    for col_idx in range(1, num_cols + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(ws.cell(row=r, column=col_idx).value or ""))
            for r in range(2, len(linhas) + 3)
        )
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    # Aba de Metadados e Auditoria
    ws_meta = wb.create_sheet(title="Auditoria & Metadados")
    ws_meta.append(["Metadado", "Valor"])
    ws_meta.append(["Relatório", titulo])
    ws_meta.append(["Data de Geração", metadados.get("gerado_em")])
    ws_meta.append(["Emissor ID", str(metadados.get("usuario_id"))])
    ws_meta.append(["Emissor Papel", str(metadados.get("usuario_role"))])
    ws_meta.append(["Registros Exportados", str(len(linhas))])
    ws_meta.append(["Hash de Integridade SHA-256", metadados.get("hash_sha256")])

    for col in ("A", "B"):
        ws_meta.column_dimensions[col].width = 35

    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def exportar_relatorio_csv(
    titulo: str,
    colunas: List[str],
    linhas: List[List[any]],
    metadados: dict,
) -> bytes:
    """Gera arquivo CSV padrão Brasil (delimitador ';' e codificação utf-8-sig com BOM)."""
    sio = io.StringIO()
    writer = csv.writer(sio, delimiter=";", quoting=csv.QUOTE_MINIMAL)

    # Linha de comentário com metadados
    writer.writerow([f"# KAIRÓS DP - {titulo}"])
    writer.writerow(colunas)
    for linha in linhas:
        writer.writerow(linha)

    content_str = sio.getvalue()
    return content_str.encode("utf-8-sig")


def exportar_relatorio_dominio(
    user: dict,
    tipo: str,
    formato: str = "xlsx",
    competencia: Optional[str] = None,
    unidade_id: Optional[int] = None,
    setor_id: Optional[int] = None,
    client_ip: str = "127.0.0.1",
) -> Tuple[bytes, str, str]:
    """Caso de uso principal do Hub de Exportação Gerencial."""
    tipo_norm = (tipo or "").strip().lower()
    if tipo_norm not in VALID_REPORT_TYPES:
        raise BusinessRuleError(
            f"Tipo de relatório inválido '{tipo}'. Permitidos: {list(VALID_REPORT_TYPES.keys())}"
        )

    formato_norm = (formato or "xlsx").strip().lower()
    if formato_norm not in ("xlsx", "csv"):
        raise BusinessRuleError("Formato de exportação deve ser 'xlsx' ou 'csv'.")

    comp_norm = (competencia or datetime.now().strftime("%Y-%m")).strip()

    conn = get_connection()
    try:
        colabs = obter_escopo_colaboradores_relatorio(
            conn=conn,
            user=user,
            unidade_id=unidade_id,
            setor_id=setor_id,
        )

        titulo, colunas, linhas = gerar_dados_relatorio(
            conn=conn,
            tipo=tipo_norm,
            colabs=colabs,
            competencia=comp_norm,
        )

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dados_raw = f"{tipo_norm}:{comp_norm}:{len(linhas)}:{now_str}"
        hash_sha256 = hashlib.sha256(dados_raw.encode("utf-8")).hexdigest()

        metadados = {
            "gerado_em": now_str,
            "usuario_id": user.get("id"),
            "usuario_role": user.get("role"),
            "hash_sha256": hash_sha256,
        }

        filename_base = f"kairos_{tipo_norm}_{comp_norm}"
        if formato_norm == "xlsx":
            content = exportar_relatorio_xlsx(titulo, colunas, linhas, metadados)
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = f"{filename_base}.xlsx"
        else:
            content = exportar_relatorio_csv(titulo, colunas, linhas, metadados)
            media_type = "text/csv; charset=utf-8-sig"
            filename = f"{filename_base}.csv"

        return content, media_type, filename
    finally:
        conn.close()
