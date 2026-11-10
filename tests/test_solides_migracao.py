"""
Suíte de Testes Unitários e de Integração — Motor de Migração Solides Ponto (ETL).

Valida:
1. Decodificação resiliente de CSV em `utf-8-sig` e `cp1252` (Windows-1252 com acentuação PT-BR).
2. Extração nativa de planilhas `.xlsx` via `openpyxl`.
3. Mapeamento flexível de sinônimos de cabeçalhos do Solides/Tangerino.
4. Validação algorítmica de CPF (Módulo 11 da Receita Federal) e isolamento de linhas inconsistentes.
5. Persistência de `colaboradores.email`, `empresas` e `jornadas` via `SqlMigracaoRepository`.
"""
import io
import openpyxl
import pytest

from backend.core.exceptions import MigracaoFormatoInvalidoError
from backend.database import get_db_connection, init_db
from backend.domains.migracao import (
    mapear_escala_solides,
    processar_arquivo_solides,
    validar_cpf_modulo11,
)
from backend.repositories import SqlIdentidadeRepository, SqlMigracaoRepository
from reset_ambiente import reset_ambiente


@pytest.fixture(autouse=True)
def _restaurar_banco_apos_teste():
    yield
    reset_ambiente()


def _gerar_cpf_valido(nove_digitos: str) -> str:
    """Utilitário de teste para gerar CPF matematicamente válido pelo Módulo 11."""
    nums = [int(d) for d in nove_digitos]
    s1 = sum(nums[i] * (10 - i) for i in range(9))
    r1 = (s1 * 10) % 11
    dv1 = 0 if r1 == 10 else r1
    nums.append(dv1)
    s2 = sum(nums[i] * (11 - i) for i in range(10))
    r2 = (s2 * 10) % 11
    dv2 = 0 if r2 == 10 else r2
    nums.append(dv2)
    return "".join(str(d) for d in nums)


def test_validar_cpf_modulo11():
    cpf_ok = _gerar_cpf_valido("529982247")
    assert validar_cpf_modulo11(cpf_ok) == cpf_ok
    # Sequências repetidas devem ser rejeitadas
    assert validar_cpf_modulo11("111.111.111-11") is None
    assert validar_cpf_modulo11("00000000000") is None
    # Dígito verificador adulterado
    cpf_invalido = cpf_ok[:-1] + ("0" if cpf_ok[-1] != "0" else "1")
    assert validar_cpf_modulo11(cpf_invalido) is None


def test_mapeamento_escalas_solides():
    esc_12x36 = mapear_escala_solides("Plantão 12x36 Noturno")
    assert esc_12x36["escala_tipo"] == "12x36"
    assert esc_12x36["jornada_diaria_minutos"] == 720

    esc_6x1 = mapear_escala_solides("Escala 6x1 Operacional")
    assert esc_6x1["escala_tipo"] == "6x1"
    assert esc_6x1["jornada_diaria_minutos"] == 440

    esc_padrao = mapear_escala_solides("Comercial 08:30 às 17:30")
    assert esc_padrao["escala_tipo"] == "5x2"
    assert esc_padrao["horario_entrada"] == "08:30"
    assert esc_padrao["horario_saida"] == "17:30"


def test_migracao_csv_cp1252_e_isolamento_inconsistencias():
    reset_ambiente()
    init_db()

    cpf1 = _gerar_cpf_valido("123456789")
    cpf2 = _gerar_cpf_valido("987654321")

    csv_text = (
        "Nome Completo;CPF;PIS/PASEP;E-mail Corporativo;Cargo;Matrícula;Escala de Trabalho;Razão Social;CNPJ\n"
        f"João da Conceição;{cpf1};12033445566;joao.conceicao@solides.com.br;Analista Fiscal;SOL-101;Comercial 08:00 às 17:00;Solides Tech LTDA;12.345.678/0001-99\n"
        "Linha Com CPF Invalido;111.111.111-11;12099999999;invalido@solides.com.br;Auxiliar;SOL-102;5x2;Solides Tech LTDA;12.345.678/0001-99\n"
        f"Maria Assunção;{cpf2};12077889900;maria.assuncao@solides.com.br;Coordenadora de DP;SOL-103;12x36;Solides Tech LTDA;12.345.678/0001-99\n"
    )
    # Codifica explicitamente em Windows-1252 (cp1252)
    cp1252_bytes = csv_text.encode("cp1252")

    migracao_repo = SqlMigracaoRepository()
    identidade_repo = SqlIdentidadeRepository()

    relatorio = processar_arquivo_solides(
        file_bytes=cp1252_bytes,
        nome_arquivo="exportacao_solides_cp1252.csv",
        migracao_repo=migracao_repo,
        identidade_repo=identidade_repo,
        admin_user_id=1,
    )

    assert relatorio["sucesso"] is True
    assert relatorio["total_linhas"] == 3
    assert relatorio["validos"] == 2
    assert relatorio["inseridos"] == 2
    assert relatorio["ignorados"] == 1
    assert len(relatorio["inconsistencias"]) == 1
    assert relatorio["inconsistencias"][0]["linha"] == 3
    assert "Módulo 11" in relatorio["inconsistencias"][0]["motivo"]

    # Verifica se o e-mail e acentuação foram preservados em `colaboradores`
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT nome, email, matricula FROM colaboradores WHERE matricula = 'SOL-101'")
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row["nome"] == "João da Conceição"
    assert row["email"] == "joao.conceicao@solides.com.br"


def test_migracao_xlsx_openpyxl():
    reset_ambiente()
    init_db()

    cpf_xlsx = _gerar_cpf_valido("445566778")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Funcionário", "Documento CPF", "NIT", "Email", "Função", "Código", "Horário"])
    ws.append(
        [
            "Beatriz Mendonça",
            cpf_xlsx,
            "17011223344",
            "beatriz.mendonca@empresa.com.br",
            "Engenheira de Dados",
            "XLSX-01",
            "Escala 6x1",
        ]
    )

    buf = io.BytesIO()
    wb.save(buf)
    xlsx_bytes = buf.getvalue()

    relatorio = processar_arquivo_solides(
        file_bytes=xlsx_bytes,
        nome_arquivo="colaboradores_solides.xlsx",
        migracao_repo=SqlMigracaoRepository(),
        identidade_repo=SqlIdentidadeRepository(),
        admin_user_id=1,
    )

    assert relatorio["sucesso"] is True
    assert relatorio["validos"] == 1
    assert relatorio["inseridos"] == 1
    assert len(relatorio["colaborador_ids"]) == 1

    colab = SqlIdentidadeRepository().buscar_colaborador_por_id(relatorio["colaborador_ids"][0])
    assert colab is not None
    assert colab["nome"] == "Beatriz Mendonça"
    assert colab["email"] == "beatriz.mendonca@empresa.com.br"


def test_rejeita_extensao_nao_suportada():
    with pytest.raises(MigracaoFormatoInvalidoError) as exc_info:
        processar_arquivo_solides(
            file_bytes=b"conteudo invalido",
            nome_arquivo="relatorio.pdf",
            migracao_repo=SqlMigracaoRepository(),
            identidade_repo=SqlIdentidadeRepository(),
        )
    assert exc_info.value.status_code == 422
