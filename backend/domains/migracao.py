"""
Domínio de Migração Cadastral — Motor ETL Resiliente do Solides Ponto (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL/SQLite).
Depende exclusivamente de abstrações (`MigracaoRepositoryPort`, `IdentidadeRepositoryPort`)
e exceções de domínio (`MigracaoFormatoInvalidoError`).
"""
import io
import re
import csv
import json
import unicodedata
from datetime import datetime, timezone
from typing import Optional, List, Dict, Tuple, Any
try:
    import openpyxl
except ImportError:
    openpyxl = None

from ..core.exceptions import MigracaoFormatoInvalidoError
from ..core.ports import MigracaoRepositoryPort, IdentidadeRepositoryPort


# ==========================================
# Dicionário Flexível de Sinônimos de Colunas (Solides Ponto / Tangerino)
# ==========================================
SINONIMOS_COLUNAS: Dict[str, List[str]] = {
    "nome": [
        "nome",
        "nome completo",
        "nome_completo",
        "colaborador",
        "nome do colaborador",
        "nome_colaborador",
        "funcionario",
        "nome do funcionario",
        "empregado",
    ],
    "cpf": [
        "cpf",
        "nr_cpf",
        "num_cpf",
        "numero cpf",
        "numero do cpf",
        "cpf_colaborador",
        "cpf do colaborador",
        "documento",
        "documento cpf",
    ],
    "email": [
        "email",
        "e-mail",
        "e_mail",
        "email corporativo",
        "e-mail corporativo",
        "email_corporativo",
        "endereco eletronico",
        "correio eletronico",
    ],
    "pis": [
        "pis",
        "nis",
        "nit",
        "pasep",
        "pis/pasep",
        "pis_pasep",
        "nr_pis",
        "numero pis",
        "numero do pis",
    ],
    "matricula": [
        "matricula",
        "nr_matricula",
        "numero matricula",
        "codigo",
        "cod_colaborador",
        "id_interno",
        "cracha",
    ],
    "cargo": [
        "cargo",
        "funcao",
        "ds_cargo",
        "nome do cargo",
        "ocupacao",
        "posicao",
    ],
    "departamento": [
        "departamento",
        "setor",
        "area",
        "lotacao",
        "centro de custo",
        "centro_custo",
        "equipe",
        "unidade",
    ],
    "escala": [
        "escala",
        "escala_tipo",
        "tipo de escala",
        "jornada",
        "turno",
        "horario",
        "quadro de horario",
        "regime_jornada",
    ],
    "horario_entrada": [
        "horario_entrada",
        "entrada",
        "hora entrada",
        "entrada_1",
    ],
    "horario_saida": [
        "horario_saida",
        "saida",
        "hora saida",
        "saida_2",
    ],
}

COLUNAS_OBRIGATORIAS = ("nome", "cpf", "email")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_REGEX = re.compile(r"\b([01]\d|2[0-3]):([0-5]\d)\b")


def _normalizar_chave_texto(texto: str) -> str:
    if not texto:
        return ""
    s = str(texto).strip().lower()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[\s_\-]+", " ", s).strip()
    return s


def mapear_cabecalhos(headers: List[str]) -> Dict[str, str]:
    """
    Mapeia os cabeçalhos originais da planilha para as chaves canônicas do domínio.
    Retorna dict `{ campo_canonico: cabecalho_original }`.
    Lança `MigracaoFormatoInvalidoError` (HTTP 422) se faltar alguma coluna obrigatória.
    """
    mapa: Dict[str, str] = {}
    headers_norm = {_normalizar_chave_texto(h): h for h in headers if h is not None and str(h).strip()}

    for campo_canonico, lista_sinonimos in SINONIMOS_COLUNAS.items():
        for sinonimo in lista_sinonimos:
            sin_norm = _normalizar_chave_texto(sinonimo)
            if sin_norm in headers_norm:
                mapa[campo_canonico] = headers_norm[sin_norm]
                break

    faltantes = [col for col in COLUNAS_OBRIGATORIAS if col not in mapa]
    if faltantes:
        raise MigracaoFormatoInvalidoError(
            f"Planilha inválida: colunas obrigatórias ausentes ({', '.join(faltantes)}). "
            f"Cabeçalhos encontrados: {list(headers)}"
        )

    return mapa


def validar_cpf_modulo11(cpf_raw: Any) -> Optional[str]:
    """
    Higieniza e valida o CPF utilizando o algoritmo oficial de Módulo 11 da Receita Federal.
    Retorna a string de 11 dígitos se válido, ou `None` se inválido.
    """
    if cpf_raw is None:
        return None
    digitos = "".join(c for c in str(cpf_raw) if c.isdigit())
    if len(digitos) != 11:
        return None
    # Rejeita sequências repetidas (ex: 00000000000, 11111111111)
    if len(set(digitos)) == 1:
        return None

    # Cálculo do 1º dígito verificador
    soma1 = sum(int(digitos[i]) * (10 - i) for i in range(9))
    resto1 = (soma1 * 10) % 11
    dv1 = 0 if resto1 == 10 else resto1
    if dv1 != int(digitos[9]):
        return None

    # Cálculo do 2º dígito verificador
    soma2 = sum(int(digitos[i]) * (11 - i) for i in range(10))
    resto2 = (soma2 * 10) % 11
    dv2 = 0 if resto2 == 10 else resto2
    if dv2 != int(digitos[10]):
        return None

    return digitos


def higienizar_pis(pis_raw: Any) -> Optional[str]:
    if pis_raw is None:
        return None
    digitos = "".join(c for c in str(pis_raw) if c.isdigit())
    if not digitos:
        return None
    if len(digitos) != 11:
        return None
    return digitos


def mapear_escala_solides(
    escala_raw: Optional[str],
    entrada_raw: Optional[str] = None,
    saida_raw: Optional[str] = None
) -> dict:
    """
    Converte descrições de escala/jornada do Solides Ponto nos parâmetros contratuais do Kairós.
    """
    texto = str(escala_raw or "5x2").strip()
    texto_upper = texto.upper()

    if "12X36" in texto_upper or "12 X 36" in texto_upper:
        escala_tipo = "12x36"
        jornada_minutos = 720
    elif "6X1" in texto_upper or "6 X 1" in texto_upper:
        escala_tipo = "6x1"
        jornada_minutos = 440
    else:
        escala_tipo = "5x2"
        jornada_minutos = 480

    horarios = TIME_REGEX.findall(texto)
    horarios_fmt = [f"{h}:{m}" for h, m in horarios]

    if len(horarios_fmt) >= 4:
        h_ent, h_sai_int, h_ret_int, h_sai = horarios_fmt[:4]
    elif len(horarios_fmt) == 2:
        h_ent, h_sai = horarios_fmt[0], horarios_fmt[1]
        h_sai_int = "00:00" if escala_tipo == "12x36" else "12:00"
        h_ret_int = "01:00" if escala_tipo == "12x36" else "13:00"
    else:
        if escala_tipo == "12x36":
            h_ent, h_sai_int, h_ret_int, h_sai = "19:00", "00:00", "01:00", "07:00"
        else:
            h_ent, h_sai_int, h_ret_int, h_sai = "08:00", "12:00", "13:00", "17:00"

    if entrada_raw and TIME_REGEX.search(str(entrada_raw)):
        m = TIME_REGEX.search(str(entrada_raw))
        if m:
            h_ent = f"{m.group(1)}:{m.group(2)}"
    if saida_raw and TIME_REGEX.search(str(saida_raw)):
        m = TIME_REGEX.search(str(saida_raw))
        if m:
            h_sai = f"{m.group(1)}:{m.group(2)}"

    return {
        "escala_tipo": escala_tipo,
        "jornada_diaria_minutos": jornada_minutos,
        "horario_entrada": h_ent,
        "horario_saida_intervalo": h_sai_int,
        "horario_retorno_intervalo": h_ret_int,
        "horario_saida": h_sai,
    }


def decodificar_csv_bytes(file_bytes: bytes) -> str:
    """
    Detecta automaticamente a codificação de arquivos CSV exportados do Solides / Excel Windows:
    tenta `utf-8-sig`, `utf-8`, `cp1252` e `iso-8859-1`.
    """
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "iso-8859-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise MigracaoFormatoInvalidoError("Não foi possível decodificar o arquivo CSV. Verifique a codificação do arquivo.")


def extrair_linhas_planilha(file_bytes: bytes, nome_arquivo: str) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Extrai cabeçalhos e linhas de dados tanto de arquivos `.xlsx` (via `openpyxl`) quanto `.csv`.
    """
    if not file_bytes:
        raise MigracaoFormatoInvalidoError("O arquivo enviado está vazio.")

    nome_lower = (nome_arquivo or "").strip().lower()
    if nome_lower.endswith(".xlsx") or file_bytes[:4] == b"PK\x03\x04":
        if openpyxl is None:
            raise MigracaoFormatoInvalidoError("A biblioteca 'openpyxl' é necessária para processar planilhas Excel (.xlsx).")
        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
            ws = wb.active
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                raise MigracaoFormatoInvalidoError("A planilha XLSX não contém linhas.")
            headers = [str(h).strip() if h is not None else "" for h in rows[0]]
            dados: List[Dict[str, Any]] = []
            for r in rows[1:]:
                if not any(cell is not None and str(cell).strip() for cell in r):
                    continue
                row_dict = {headers[i]: (r[i] if i < len(r) else None) for i in range(len(headers)) if headers[i]}
                dados.append(row_dict)
            return headers, dados
        except MigracaoFormatoInvalidoError:
            raise
        except Exception as exc:
            raise MigracaoFormatoInvalidoError(f"Falha ao ler arquivo Excel XLSX: {exc}")

    texto = decodificar_csv_bytes(file_bytes)
    linhas_texto = [ln for ln in texto.splitlines() if ln.strip()]
    if not linhas_texto:
        raise MigracaoFormatoInvalidoError("O arquivo CSV não contém dados.")

    primeira_linha = linhas_texto[0]
    delimiter = ";" if primeira_linha.count(";") >= primeira_linha.count(",") else ","
    reader = csv.DictReader(io.StringIO("\n".join(linhas_texto)), delimiter=delimiter)
    headers = [h.strip() for h in (reader.fieldnames or []) if h]
    if not headers:
        raise MigracaoFormatoInvalidoError("Cabeçalhos não identificados no arquivo CSV.")

    dados_csv: List[Dict[str, Any]] = []
    for row in reader:
        cleaned = {k.strip(): v for k, v in row.items() if k}
        if not any(v is not None and str(v).strip() for v in cleaned.values()):
            continue
        dados_csv.append(cleaned)

    return headers, dados_csv


def processar_arquivo_solides(
    file_bytes: bytes,
    nome_arquivo: str,
    migracao_repo: MigracaoRepositoryPort,
    identidade_repo: IdentidadeRepositoryPort,
    admin_user_id: Optional[int] = None,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Caso de Uso de Migração Cadastral do Solides Ponto:
    1. Extrai linhas de CSV (multi-encoding) ou XLSX (`openpyxl`);
    2. Mapeia sinônimos de colunas;
    3. Higieniza e valida CPF (Módulo 11), PIS e e-mail corporativo;
    4. Executa upsert em lote dos registros válidos e isola inconsistências por linha;
    5. Registra status em `configuracoes_sistema` e log em `auditoria_lgpd`.
    """
    headers, linhas = extrair_linhas_planilha(file_bytes, nome_arquivo)
    mapa = mapear_cabecalhos(headers)

    colaboradores_validos: List[dict] = []
    inconsistencias: List[dict] = []
    cpfs_vistos = set()

    for idx, row in enumerate(linhas, start=2):  # Linha 1 = cabeçalho
        nome_raw = row.get(mapa["nome"])
        cpf_raw = row.get(mapa["cpf"])
        email_raw = row.get(mapa["email"])

        nome = str(nome_raw).strip() if nome_raw is not None else ""
        if not nome or len(nome) < 2:
            inconsistencias.append({"linha": idx, "motivo": "Nome do colaborador ausente ou inválido."})
            continue

        cpf_valido = validar_cpf_modulo11(cpf_raw)
        if not cpf_valido:
            inconsistencias.append({
                "linha": idx,
                "nome": nome,
                "motivo": f"CPF inválido segundo algoritmo Módulo 11: '{cpf_raw}'."
            })
            continue

        if cpf_valido in cpfs_vistos:
            inconsistencias.append({
                "linha": idx,
                "nome": nome,
                "motivo": f"CPF duplicado na própria planilha: '{cpf_valido}'."
            })
            continue

        email = str(email_raw).strip().lower() if email_raw is not None else ""
        if not email or not EMAIL_REGEX.match(email):
            inconsistencias.append({
                "linha": idx,
                "nome": nome,
                "motivo": f"E-mail corporativo ausente ou formato inválido: '{email_raw}'."
            })
            continue

        pis_raw = row.get(mapa["pis"]) if "pis" in mapa else None
        pis_limpo = higienizar_pis(pis_raw)
        if pis_raw and str(pis_raw).strip() and not pis_limpo:
            inconsistencias.append({
                "linha": idx,
                "nome": nome,
                "motivo": f"PIS com formato inválido (esperado 11 dígitos): '{pis_raw}'."
            })
            continue

        matricula_raw = row.get(mapa["matricula"]) if "matricula" in mapa else None
        matricula = str(matricula_raw).strip() if matricula_raw is not None and str(matricula_raw).strip() else f"MAT-{cpf_valido[-6:]}"

        cargo_raw = row.get(mapa["cargo"]) if "cargo" in mapa else None
        cargo = str(cargo_raw).strip() if cargo_raw is not None and str(cargo_raw).strip() else "Colaborador"

        depto_raw = row.get(mapa["departamento"]) if "departamento" in mapa else None
        departamento = str(depto_raw).strip() if depto_raw is not None and str(depto_raw).strip() else "Operações"

        escala_raw = row.get(mapa["escala"]) if "escala" in mapa else None
        ent_raw = row.get(mapa["horario_entrada"]) if "horario_entrada" in mapa else None
        sai_raw = row.get(mapa["horario_saida"]) if "horario_saida" in mapa else None
        dados_escala = mapear_escala_solides(escala_raw, ent_raw, sai_raw)

        cpfs_vistos.add(cpf_valido)
        colaboradores_validos.append({
            "nome": nome,
            "cpf": cpf_valido,
            "pis": pis_limpo,
            "matricula": matricula,
            "email": email,
            "cargo": cargo,
            "departamento": departamento,
            **dados_escala,
        })

    resultado_upsert = {"inseridos": 0, "atualizados": 0, "total_importados": 0, "colaborador_ids": []}
    if colaboradores_validos:
        resultado_upsert = migracao_repo.upsert_colaboradores_em_lote(colaboradores_validos)

    total_linhas = len(linhas)
    importados = resultado_upsert["total_importados"]
    status_migracao = "CONCLUIDA" if (importados > 0 and len(inconsistencias) == 0) else ("PARCIAL" if importados > 0 else "FALHA")
    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    identidade_repo.salvar_configuracao("solides_migracao_status", status_migracao)
    identidade_repo.salvar_configuracao("solides_migracao_timestamp", now_utc_str)

    identidade_repo.registrar_auditoria_lgpd(
        usuario_id=admin_user_id,
        acao="MIGRACAO_SOLIDES_PONTO",
        tipo_recurso="colaboradores",
        recurso_id=nome_arquivo,
        detalhes=json.dumps({
            "arquivo": nome_arquivo,
            "total_linhas": total_linhas,
            "importados": importados,
            "inseridos": resultado_upsert["inseridos"],
            "atualizados": resultado_upsert["atualizados"],
            "inconsistencias": len(inconsistencias),
            "status": status_migracao,
        }),
        ip_origem=client_ip
    )

    return {
        "sucesso": importados > 0 or total_linhas == 0,
        "arquivo": nome_arquivo,
        "total_linhas": total_linhas,
        "validos": importados,
        "importados": importados,
        "inseridos": resultado_upsert["inseridos"],
        "atualizados": resultado_upsert["atualizados"],
        "ignorados": len(inconsistencias),
        "colaborador_ids": resultado_upsert["colaborador_ids"],
        "inconsistencias": inconsistencias,
        "status": status_migracao,
        "executado_em": now_utc_str,
    }
