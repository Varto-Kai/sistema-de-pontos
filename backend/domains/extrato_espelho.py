"""
Domínio de Emissão e Exportação do Extrato Completo do Espelho de Ponto.
Conformidade estrita com a Portaria MTP nº 671/2021 (Art. 84) e CLT.

Suporta geração de relatórios de alta precisão em:
- PDF Oficial (com cabeçalho corporativo, dados cadastrais, detalhamento diário,
  quadro de totais e carimbo de assinatura eletrônica com cadeia SHA-256)
- XLSX (Planilha Excel formatada para análise contábil e de RH)
- CSV Estruturado (formato interoperável compatível com sistemas legados e Excel BR)
"""
import csv
import io
from datetime import datetime
from typing import Optional

from ..calculation_engine import CalculationEngine

# ReportLab para geração de PDF
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
)

# Openpyxl para geração de Excel
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def format_data_br(iso_str: str) -> str:
    """Converte 'AAAA-MM-DD' em 'DD/MM/AAAA' com tolerância a formatos estendidos."""
    if not iso_str:
        return ""
    partes = iso_str[:10].split("-")
    if len(partes) == 3:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return iso_str


def gerar_extrato_pdf(dados: dict, empresa: dict) -> bytes:
    """
    Gera o PDF oficial do Extrato do Espelho de Ponto Eletrônico (REP-P / PTRP)
    em conformidade com o Art. 84 da Portaria MTP nº 671/2021.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=20,
        rightMargin=20,
        topMargin=20,
        bottomMargin=20
    )

    styles = getSampleStyleSheet()

    # Estilos customizados alinhados à identidade Kairós (Deep Oceanic Cyan / Slate)
    sub_header_style = ParagraphStyle(
        'SubHeader',
        parent=styles['Normal'],
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor('#334155'),
        fontName='Helvetica'
    )
    title_bold = ParagraphStyle(
        'TitleBold',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=10.5,
        textColor=colors.HexColor('#0F172A'),
        fontName='Helvetica-Bold'
    )
    cell_style = ParagraphStyle(
        'Cell',
        parent=styles['Normal'],
        fontSize=6.8,
        leading=8.2,
        textColor=colors.HexColor('#1E293B'),
        fontName='Helvetica'
    )
    cell_center = ParagraphStyle(
        'CellCenter',
        parent=cell_style,
        alignment=1
    )
    cell_bold = ParagraphStyle(
        'CellBold',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#0F172A')
    )
    cell_negative = ParagraphStyle(
        'CellNeg',
        parent=cell_style,
        textColor=colors.HexColor('#BE123C'),
        fontName='Helvetica-Bold'
    )
    th_style = ParagraphStyle(
        'Th',
        parent=cell_style,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        fontSize=6.8,
        leading=8.2,
        alignment=1
    )

    colab = dados.get("colaborador", {})
    totais = dados.get("totais", {})
    periodo = dados.get("periodo", {})
    d_ini = format_data_br(periodo.get("data_inicio", ""))
    d_fim = format_data_br(periodo.get("data_fim", ""))
    periodo_texto = f"{d_ini} a {d_fim}" if d_ini and d_fim else dados.get("mes_ano", "")

    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    story = []

    # 1. Cabeçalho Corporativo & Identificação do Documento
    razao = empresa.get("razao_social") or "EMPRESA CONTRATANTE"
    cnpj = empresa.get("cnpj") or "00.000.000/0001-00"
    local = empresa.get("local_trabalho") or "Estabelecimento Principal"

    header_left = (
        f"<b>{razao}</b><br/>"
        f"CNPJ: {cnpj} · {local}<br/>"
        f"Sistema Eletrônico de Registro e Tratamento de Ponto (REP-P / PTRP)"
    )
    header_right = (
        f"<b>EXTRATO DO ESPELHO DE PONTO ELETRÔNICO</b><br/>"
        f"Conformidade com a Portaria MTP nº 671/2021 (Art. 84) e CLT<br/>"
        f"Emissão oficial em: {now_str}"
    )

    t_header = Table(
        [[Paragraph(header_left, sub_header_style), Paragraph(header_right, sub_header_style)]],
        colWidths=[450, 351]
    )
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('LINEBELOW', (0,0), (-1,-1), 1.2, colors.HexColor('#17352A')),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 5))

    # 2. Dados Cadastrais do Trabalhador
    info_data = [
        [
            Paragraph(f"<b>Colaborador:</b> {colab.get('nome', '')}", cell_style),
            Paragraph(f"<b>Matrícula:</b> {colab.get('matricula', '')}", cell_style),
            Paragraph(f"<b>CPF:</b> {colab.get('cpf_mascarado', '')}", cell_style),
            Paragraph(f"<b>Cargo:</b> {colab.get('cargo', '')}", cell_style),
        ],
        [
            Paragraph(f"<b>Departamento:</b> {colab.get('departamento', '')}", cell_style),
            Paragraph(f"<b>Escala:</b> {colab.get('escala_tipo', '')}", cell_style),
            Paragraph(f"<b>Período de Apuração:</b> {periodo_texto}", cell_style),
            Paragraph(f"<b>Status Folha:</b> {dados.get('status_assinatura', 'EM ABERTO')} (v{dados.get('versao', 1)})", cell_style),
        ]
    ]
    t_info = Table(info_data, colWidths=[220, 150, 180, 251])
    t_info.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F4F1EA')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#C9C2B0')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#DFDACD')),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_info)
    story.append(Spacer(1, 6))

    # 3. Tabela Diária Analítica de Marcações e Apuração
    table_headers = [
        "Data", "Dia", "Marcações Registradas",
        "Trabalhado", "Previsto", "Saldo Dia",
        "H.E. 50%", "H.E. 100%", "Noturno", "Atrasos", "Ocorrências / Alertas"
    ]
    # Larguras totais: 50+40+180+50+50+46+45+45+45+45+205 = 801 pt (Margens: 20 + 801 + 20 = 841 pt)
    col_widths = [50, 40, 180, 50, 50, 46, 45, 45, 45, 45, 205]

    th_cells = [Paragraph(f"<b>{h}</b>", th_style) for h in table_headers]
    rows = [th_cells]

    dias = dados.get("dias", [])
    for d in dias:
        dt_fmt = format_data_br(d.get("data", ""))
        dia_sem = (d.get("dia_semana", "")[:3]).capitalize()
        marcacoes_list = d.get("marcacoes") or d.get("batidas") or []

        if marcacoes_list:
            marc_str = "   ".join(marcacoes_list)
        else:
            marc_str = "Folga / DSR" if not d.get("eh_dia_util") else "Sem registro"

        trab = d.get("total_trabalhado_formatado", "00:00")
        prev = d.get("total_previsto_formatado", "00:00")
        saldo = d.get("saldo_banco_formatado", "00:00")
        he50 = d.get("horas_extras_50_formatado", "00:00")
        he100 = d.get("horas_extras_100_formatado", "00:00")
        noturno = d.get("adicional_noturno_formatado", "00:00")
        atraso = CalculationEngine.formatar_minutos_para_hhmm(d.get("atrasos_minutos", 0))

        # Ocorrências e alertas
        ocorr_list = list(d.get("ocorrencias") or [])
        if d.get("alerta_auditoria") and d["alerta_auditoria"] not in ocorr_list:
            ocorr_list.append(d["alerta_auditoria"])
        ocorr_str = "; ".join(ocorr_list) if ocorr_list else "-"

        saldo_style = cell_negative if saldo.startswith("-") else cell_style

        rows.append([
            Paragraph(dt_fmt, cell_center),
            Paragraph(dia_sem, cell_center),
            Paragraph(marc_str, cell_bold if marcacoes_list else cell_style),
            Paragraph(trab, cell_center),
            Paragraph(prev, cell_center),
            Paragraph(saldo, saldo_style),
            Paragraph(he50, cell_center),
            Paragraph(he100, cell_center),
            Paragraph(noturno, cell_center),
            Paragraph(atraso, cell_center),
            Paragraph(ocorr_str, cell_style),
        ])

    t_dias = Table(rows, colWidths=col_widths, repeatRows=1)
    t_dias.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#17352A')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1.8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.8),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#C9C2B0')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#FBFAF6')]),
    ]))
    story.append(t_dias)
    story.append(Spacer(1, 6))

    # 4. Quadro Resumo de Apuração / Totais
    saldo_tot = totais.get("saldo_banco_formatado", "00:00")
    tot_data = [
        [
            Paragraph(f"<b>Horas Trabalhadas:</b> {totais.get('trabalhado_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Horas Previstas:</b> {totais.get('previsto_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Saldo Banco:</b> <font color='{'#BE123C' if saldo_tot.startswith('-') else '#15803D'}'><b>{saldo_tot}</b></font>", cell_style),
            Paragraph(f"<b>Horas Extras 50%:</b> {totais.get('he_50_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Horas Extras 100%:</b> {totais.get('he_100_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Adic. Noturno:</b> {totais.get('noturno_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Atrasos Acumulados:</b> {totais.get('atraso_formatado', '00:00')}", cell_style),
            Paragraph(f"<b>Faltas:</b> {totais.get('faltas_dias', 0)} dia(s)", cell_style),
        ]
    ]
    t_tot = Table(tot_data, colWidths=[105, 105, 100, 100, 100, 95, 105, 91])
    t_tot.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F4F1EA')),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor('#17352A')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#DFDACD')),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_tot)
    story.append(Spacer(1, 6))

    # 5. Carimbo de Autenticidade, Assinatura Eletrônica e Declaração MTP 671/2021
    status_ass = dados.get("status_assinatura", "AGUARDANDO_COLABORADOR")
    assinado_colab = dados.get("assinado", False)
    hash_colab = dados.get("hash_integridade") or "-"
    dt_ass_colab = dados.get("data_assinatura") or "Pendente"
    ip_colab = dados.get("ip_assinatura") or "-"

    assinado_gest = dados.get("assinado_gestor", False)
    hash_gest = dados.get("hash_contra_assinatura") or "-"
    dt_ass_gest = dados.get("data_assinatura_gestor") or "Pendente"

    sig_left = (
        f"<b>AUTENTICAÇÃO FISCAL DIGITAL (PORTARIA MTP Nº 671/2021)</b><br/>"
        f"<b>Status:</b> {status_ass} · <b>Versão:</b> v{dados.get('versao', 1)}<br/>"
        f"<b>Assinatura Colaborador:</b> {dt_ass_colab} (IP: {ip_colab})<br/>"
        f"<b>Hash SHA-256 Espelho:</b> <font name='Courier' size='5.5'>{hash_colab}</font><br/>"
        f"<b>Contra-Assinatura Gestor:</b> {dt_ass_gest}<br/>"
        f"<b>Hash SHA-256 Gestor:</b> <font name='Courier' size='5.5'>{hash_gest}</font>"
    )

    sig_right = (
        f"<b>DECLARAÇÃO DE CIÊNCIA E RECONHECIMENTO DE JORNADA</b><br/>"
        f"Declaro para os devidos fins que as informações constantes neste espelho correspondem "
        f"integralmente à jornada de trabalho por mim executada no período indicado.<br/><br/>"
        f"_______________________________________________&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;_______________________________________________<br/>"
        f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Assinatura do Colaborador"
        f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Assinatura da Empresa / Gestor"
    )

    t_sig = Table(
        [[Paragraph(sig_left, cell_style), Paragraph(sig_right, cell_style)]],
        colWidths=[420, 381]
    )
    t_sig.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#FBFAF6')),
        ('BOX', (0,0), (-1,-1), 0.9, colors.HexColor('#C2410C')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))

    story.append(KeepTogether([t_sig]))

    doc.build(story)
    pdf_bytes = buf.getvalue()
    buf.close()
    return pdf_bytes


def gerar_extrato_xlsx(dados: dict, empresa: dict) -> bytes:
    """
    Gera a Planilha Excel (XLSX) formatada do Extrato do Espelho de Ponto.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Espelho de Ponto"

    # Configuração de grade e estilos (Papel & Selo)
    cor_azul = "17352A"
    cor_azul_escuro = "14150F"
    cor_fundo_cinza = "FBFAF6"
    cor_borda = "DFDACD"

    fill_header = PatternFill(start_color=cor_azul, end_color=cor_azul, fill_type="solid")
    fill_sub = PatternFill(start_color="F4F1EA", end_color="F4F1EA", fill_type="solid")
    fill_alt = PatternFill(start_color=cor_fundo_cinza, end_color=cor_fundo_cinza, fill_type="solid")

    font_title = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    font_header = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_normal = Font(name="Calibri", size=10, color="1E293B")
    font_mono = Font(name="Consolas", size=9, color="334155")
    font_negativo = Font(name="Calibri", size=10, bold=True, color="BE123C")

    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")

    thin_border = Border(
        left=Side(style='thin', color=cor_borda),
        right=Side(style='thin', color=cor_borda),
        top=Side(style='thin', color=cor_borda),
        bottom=Side(style='thin', color=cor_borda)
    )

    colab = dados.get("colaborador", {})
    totais = dados.get("totais", {})
    periodo = dados.get("periodo", {})
    d_ini = format_data_br(periodo.get("data_inicio", ""))
    d_fim = format_data_br(periodo.get("data_fim", ""))
    periodo_texto = f"{d_ini} a {d_fim}" if d_ini and d_fim else dados.get("mes_ano", "")

    # Linha 1: Título Geral
    ws.merge_cells("A1:K1")
    ws["A1"] = "EXTRATO DO ESPELHO DE PONTO ELETRÔNICO (REP-P / PTRP)"
    ws["A1"].font = font_title
    ws["A1"].fill = PatternFill(start_color=cor_azul_escuro, end_color=cor_azul_escuro, fill_type="solid")
    ws["A1"].alignment = align_center
    ws.row_dimensions[1].height = 28

    # Linha 2: Empresa & Emissão
    razao = empresa.get("razao_social") or "EMPRESA CONTRATANTE"
    cnpj = empresa.get("cnpj") or "00.000.000/0001-00"
    emissao_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    ws.merge_cells("A2:K2")
    ws["A2"] = f"Empresa: {razao} | CNPJ: {cnpj} | Emissão: {emissao_str} | Portaria MTP nº 671/2021"
    ws["A2"].font = font_mono
    ws["A2"].alignment = align_center
    ws.row_dimensions[2].height = 18

    # Linhas 4 e 5: Dados do Colaborador
    ws["A4"] = "Colaborador:"
    ws["B4"] = colab.get("nome", "")
    ws["D4"] = "Matrícula:"
    ws["E4"] = colab.get("matricula", "")
    ws["G4"] = "CPF:"
    ws["H4"] = colab.get("cpf_mascarado", "")
    ws["J4"] = "Cargo:"
    ws["K4"] = colab.get("cargo", "")

    ws["A5"] = "Departamento:"
    ws["B5"] = colab.get("departamento", "")
    ws["D5"] = "Escala:"
    ws["E5"] = colab.get("escala_tipo", "")
    ws["G5"] = "Período:"
    ws["H5"] = periodo_texto
    ws["J5"] = "Status:"
    ws["K5"] = f"{dados.get('status_assinatura', 'EM ABERTO')} (v{dados.get('versao', 1)})"

    for r in range(4, 6):
        ws.row_dimensions[r].height = 18
        for col_idx in range(1, 12):
            cell = ws.cell(row=r, column=col_idx)
            cell.border = thin_border
            if col_idx in [1, 4, 7, 10]:
                cell.font = font_bold
                cell.fill = fill_alt
            else:
                cell.font = font_normal

    # Linha 7: Cabeçalhos da Tabela Diária
    headers = [
        "Data", "Dia", "Marcações Registradas",
        "Trabalhado", "Previsto", "Saldo Dia",
        "H.E. 50%", "H.E. 100%", "Noturno", "Atrasos", "Ocorrências / Alertas"
    ]
    ws.row_dimensions[7].height = 22
    for c_idx, h_text in enumerate(headers, start=1):
        c = ws.cell(row=7, column=c_idx, value=h_text)
        c.font = font_header
        c.fill = fill_header
        c.alignment = align_center
        c.border = thin_border

    # Linhas 8 em diante: Dados Diários
    cur_row = 8
    dias = dados.get("dias", [])
    for d in dias:
        dt_fmt = format_data_br(d.get("data", ""))
        dia_sem = (d.get("dia_semana", "")[:3]).capitalize()
        marcacoes_list = d.get("marcacoes") or d.get("batidas") or []
        marc_str = "   ".join(marcacoes_list) if marcacoes_list else ("Folga / DSR" if not d.get("eh_dia_util") else "Sem registro")

        trab = d.get("total_trabalhado_formatado", "00:00")
        prev = d.get("total_previsto_formatado", "00:00")
        saldo = d.get("saldo_banco_formatado", "00:00")
        he50 = d.get("horas_extras_50_formatado", "00:00")
        he100 = d.get("horas_extras_100_formatado", "00:00")
        noturno = d.get("adicional_noturno_formatado", "00:00")
        atraso = CalculationEngine.formatar_minutos_para_hhmm(d.get("atrasos_minutos", 0))

        ocorr_list = list(d.get("ocorrencias") or [])
        if d.get("alerta_auditoria") and d["alerta_auditoria"] not in ocorr_list:
            ocorr_list.append(d["alerta_auditoria"])
        ocorr_str = "; ".join(ocorr_list) if ocorr_list else "-"

        vals = [dt_fmt, dia_sem, marc_str, trab, prev, saldo, he50, he100, noturno, atraso, ocorr_str]

        ws.row_dimensions[cur_row].height = 18
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=cur_row, column=col_idx, value=val)
            cell.border = thin_border
            cell.font = font_negativo if (col_idx == 6 and str(val).startswith("-")) else font_normal
            cell.alignment = align_left if col_idx in [3, 11] else align_center
            if cur_row % 2 == 1:
                cell.fill = fill_alt

        cur_row += 1

    # Linha de Totais
    ws.row_dimensions[cur_row].height = 22
    ws.cell(row=cur_row, column=1, value="TOTAIS").font = font_bold
    ws.cell(row=cur_row, column=1).alignment = align_center
    ws.cell(row=cur_row, column=1).fill = fill_sub
    ws.cell(row=cur_row, column=1).border = thin_border

    ws.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=3)

    totais_map = {
        4: totais.get("trabalhado_formatado", "00:00"),
        5: totais.get("previsto_formatado", "00:00"),
        6: totais.get("saldo_banco_formatado", "00:00"),
        7: totais.get("he_50_formatado", "00:00"),
        8: totais.get("he_100_formatado", "00:00"),
        9: totais.get("noturno_formatado", "00:00"),
        10: totais.get("atraso_formatado", "00:00"),
        11: f"Faltas: {totais.get('faltas_dias', 0)} dia(s)"
    }
    for col_idx, val in totais_map.items():
        cell = ws.cell(row=cur_row, column=col_idx, value=val)
        cell.font = font_negativo if (col_idx == 6 and str(val).startswith("-")) else font_bold
        cell.alignment = align_center
        cell.fill = fill_sub
        cell.border = thin_border

    cur_row += 2

    # Bloco Fiscal de Assinatura & Integridade
    ws.cell(row=cur_row, column=1, value="CADEIA DE AUTENTICAÇÃO E CONFORMIDADE FISCAL (Portaria MTP nº 671/2021)").font = font_bold
    cur_row += 1

    status_ass = dados.get("status_assinatura", "AGUARDANDO_COLABORADOR")
    hash_colab = dados.get("hash_integridade") or "-"
    dt_ass_colab = dados.get("data_assinatura") or "Pendente"
    ip_colab = dados.get("ip_assinatura") or "-"
    hash_gest = dados.get("hash_contra_assinatura") or "-"
    dt_ass_gest = dados.get("data_assinatura_gestor") or "Pendente"

    ws.cell(row=cur_row, column=1, value=f"Status: {status_ass} (v{dados.get('versao', 1)})").font = font_normal
    cur_row += 1
    ws.cell(row=cur_row, column=1, value=f"Assinatura Colaborador: {dt_ass_colab} | IP: {ip_colab}").font = font_normal
    cur_row += 1
    ws.cell(row=cur_row, column=1, value=f"Hash SHA-256 Espelho: {hash_colab}").font = font_mono
    cur_row += 1
    ws.cell(row=cur_row, column=1, value=f"Contra-Assinatura Gestor: {dt_ass_gest} | Hash Gestor: {hash_gest}").font = font_mono

    # Auto-ajuste de larguras de colunas
    larguras = {1: 12, 2: 8, 3: 32, 4: 14, 5: 14, 6: 14, 7: 12, 8: 12, 9: 12, 10: 12, 11: 35}
    for col_idx, w in larguras.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    buf = io.BytesIO()
    wb.save(buf)
    xlsx_bytes = buf.getvalue()
    buf.close()
    return xlsx_bytes


def gerar_extrato_csv(dados: dict, empresa: dict) -> str:
    """
    Gera o extrato completo em formato CSV estruturado (delimitador ';' e codificação compatível com Excel BR).
    """
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';', lineterminator='\n')

    colab = dados.get("colaborador", {})
    totais = dados.get("totais", {})
    periodo = dados.get("periodo", {})
    d_ini = format_data_br(periodo.get("data_inicio", ""))
    d_fim = format_data_br(periodo.get("data_fim", ""))
    periodo_texto = f"{d_ini} a {d_fim}" if d_ini and d_fim else dados.get("mes_ano", "")

    # Cabeçalho Informativo
    writer.writerow(["# EXTRATO DO ESPELHO DE PONTO ELETRONICO - REP-P / PTRP"])
    writer.writerow(["# Portaria MTP nº 671/2021 (Art. 84) e CLT"])
    writer.writerow(["# Empresa", empresa.get("razao_social", ""), "CNPJ", empresa.get("cnpj", "")])
    writer.writerow(["# Colaborador", colab.get("nome", ""), "Matricula", colab.get("matricula", ""), "CPF", colab.get("cpf_mascarado", "")])
    writer.writerow(["# Cargo", colab.get("cargo", ""), "Departamento", colab.get("departamento", ""), "Escala", colab.get("escala_tipo", "")])
    writer.writerow(["# Periodo", periodo_texto, "Status", dados.get("status_assinatura", "EM ABERTO"), "Versao", f"v{dados.get('versao', 1)}"])
    writer.writerow([])

    # Cabeçalhos de Colunas
    headers = [
        "Data", "Dia_Semana", "Marcacoes",
        "Horas_Trabalhadas", "Horas_Previstas", "Saldo_Dia",
        "Horas_Extras_50", "Horas_Extras_100", "Adicional_Noturno", "Atrasos", "Ocorrencias_Alertas"
    ]
    writer.writerow(headers)

    dias = dados.get("dias", [])
    for d in dias:
        dt_fmt = format_data_br(d.get("data", ""))
        dia_sem = d.get("dia_semana", "")
        marcacoes_list = d.get("marcacoes") or d.get("batidas") or []
        marc_str = " ".join(marcacoes_list) if marcacoes_list else ("Folga/DSR" if not d.get("eh_dia_util") else "Sem_Registro")

        trab = d.get("total_trabalhado_formatado", "00:00")
        prev = d.get("total_previsto_formatado", "00:00")
        saldo = d.get("saldo_banco_formatado", "00:00")
        he50 = d.get("horas_extras_50_formatado", "00:00")
        he100 = d.get("horas_extras_100_formatado", "00:00")
        noturno = d.get("adicional_noturno_formatado", "00:00")
        atraso = CalculationEngine.formatar_minutos_para_hhmm(d.get("atrasos_minutos", 0))

        ocorr_list = list(d.get("ocorrencias") or [])
        if d.get("alerta_auditoria") and d["alerta_auditoria"] not in ocorr_list:
            ocorr_list.append(d["alerta_auditoria"])
        ocorr_str = " | ".join(ocorr_list) if ocorr_list else "-"

        writer.writerow([
            dt_fmt, dia_sem, marc_str, trab, prev, saldo, he50, he100, noturno, atraso, ocorr_str
        ])

    writer.writerow([])
    writer.writerow(["# TOTAIS DO PERIODO"])
    writer.writerow([
        "Horas_Trabalhadas", totais.get("trabalhado_formatado", "00:00"),
        "Horas_Previstas", totais.get("previsto_formatado", "00:00"),
        "Saldo_Banco", totais.get("saldo_banco_formatado", "00:00"),
        "HE_50", totais.get("he_50_formatado", "00:00"),
        "HE_100", totais.get("he_100_formatado", "00:00"),
        "Noturno", totais.get("noturno_formatado", "00:00"),
        "Atrasos", totais.get("atraso_formatado", "00:00"),
        "Faltas_Dias", totais.get("faltas_dias", 0)
    ])
    writer.writerow([])
    writer.writerow(["# AUTENTICACAO DIGITAL SHA-256"])
    writer.writerow(["Hash_Espelho", dados.get("hash_integridade") or "-"])
    writer.writerow(["Data_Assinatura_Colaborador", dados.get("data_assinatura") or "-"])
    writer.writerow(["IP_Assinatura_Colaborador", dados.get("ip_assinatura") or "-"])
    writer.writerow(["Hash_Contra_Assinatura_Gestor", dados.get("hash_contra_assinatura") or "-"])
    writer.writerow(["Data_Contra_Assinatura_Gestor", dados.get("data_assinatura_gestor") or "-"])

    return output.getvalue()
