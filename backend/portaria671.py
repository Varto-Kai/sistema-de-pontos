import hashlib
from datetime import datetime

class Portaria671AFD:
    """
    Implementação oficial do Arquivo Fonte de Dados (AFD) para REP-P
    (Registrador Eletrônico de Ponto por Programa) conforme Portaria MTP nº 671/2021, Anexo V,
    e Arquivo Eletrônico de Jornada (AEJ) conforme Anexo VI.
    """

    GENESIS_HASH = "0" * 64

    @staticmethod
    def calcular_hash_registro_tipo_7(
        nsr: int,
        data_hora_marcacao_iso: str,
        cpf: str,
        data_hora_gravacao_iso: str,
        tipo_coletor: str,
        indicador_conexao: str,
        hash_anterior: str
    ) -> str:
        """
        Calcula o hash SHA-256 encadeado do registro tipo 7.
        Hash = SHA256(NSR_9d + '7' + DH_Marcacao_24c + CPF_12c + DH_Gravacao_24c + Coletor_2c + Conexao_1c + HashAnterior_64c)
        """
        nsr_str = f"{nsr:09d}"
        cpf_clean = "".join([c for c in cpf if c.isdigit()]).zfill(12)
        tipo_coletor_str = f"{int(tipo_coletor):02d}"
        conexao_str = str(indicador_conexao)
        hash_prev = hash_anterior if hash_anterior else Portaria671AFD.GENESIS_HASH

        # Formatação exata do payload conforme padrão técnico
        payload = f"{nsr_str}7{data_hora_marcacao_iso[:24]:<24}{cpf_clean:<12}{data_hora_gravacao_iso[:24]:<24}{tipo_coletor_str}{conexao_str}{hash_prev}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    @staticmethod
    def calcular_hash_anexo_v_oficial(
        nsr: int,
        data_hora_marcacao_iso: str,
        cpf: str,
        data_hora_gravacao_iso: str,
        tipo_coletor: str,
        indicador_conexao: str
    ) -> str:
        """
        Calcula o hash SHA-256 oficial estrito do Anexo V da Portaria MTP nº 671/2021:
        Hash = SHA256(posições 001 a 073 do Registro Tipo 7: NSR_9d + '7' + DH_Marcacao_24c + CPF_12c + DH_Gravacao_24c + Coletor_2c + Conexao_1c)
        Utilizado para verificação de conformidade fiscal pura pelo auditor do Ministério do Trabalho.
        """
        nsr_str = f"{nsr:09d}"
        cpf_clean = "".join([c for c in cpf if c.isdigit()]).zfill(12)
        tipo_coletor_str = f"{int(tipo_coletor):02d}"
        conexao_str = str(indicador_conexao)
        payload = f"{nsr_str}7{data_hora_marcacao_iso[:24]:<24}{cpf_clean:<12}{data_hora_gravacao_iso[:24]:<24}{tipo_coletor_str}{conexao_str}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    @staticmethod
    def formatar_linha_tipo_7(
        nsr: int,
        data_hora_marcacao_iso: str,
        cpf: str,
        data_hora_gravacao_iso: str,
        tipo_coletor: str,
        indicador_conexao: str,
        hash_sha256: str
    ) -> str:
        """
        Formata linha posicional exata do Registro Tipo 7 para o arquivo .AFD:
        Tam 137 caracteres:
        001-009: NSR (9N)
        010-010: Tipo '7' (1A)
        011-034: Data/Hora Marcação (24DH) AAAA-MM-DDThh:mm:00ZZZZZ
        035-046: CPF Empregado (12N)
        047-070: Data/Hora Gravação (24DH)
        071-072: Tipo Coletor (2N) 01=App, 02=Web, 03=Desktop, 04=REP
        073-073: Indicador Conexão (1N) 0=Online, 1=Offline
        074-137: Hash SHA-256 (64A)
        """
        nsr_str = f"{nsr:09d}"
        cpf_clean = "".join([c for c in cpf if c.isdigit()]).zfill(12)
        dh_marcacao = f"{data_hora_marcacao_iso[:24]:<24}"
        dh_gravacao = f"{data_hora_gravacao_iso[:24]:<24}"
        coletor = f"{int(tipo_coletor):02d}"
        conexao = str(indicador_conexao)
        h_str = f"{hash_sha256:<64}"

        return f"{nsr_str}7{dh_marcacao}{cpf_clean}{dh_gravacao}{coletor}{conexao}{h_str}"

    @staticmethod
    def verificar_integridade_cadeia(conn_or_marcacoes) -> dict:
        """
        Audita e valida a integridade criptográfica da cadeia de registros do REP-P (FR-018 / Portaria 671).
        Aceita uma lista pura de registros em memória (Clean Architecture) ou uma conexão DB-API.
        Regra imutável: JAMAIS corrige ou remove registros automaticamente. Apenas audita e alerta.
        Valida:
        1. Sequência estrita do NSR sem lacunas e sem duplicações (NSR_{i+1} = NSR_i + 1).
        2. Recálculo do digest SHA-256 de cada batida usando calcular_hash_registro_tipo_7.
        3. Encadeamento estrito do hash_anterior com hash_sha256 do registro anterior (ou GENESIS_HASH).
        """
        if isinstance(conn_or_marcacoes, list):
            rows = [dict(r) for r in conn_or_marcacoes]
        elif hasattr(conn_or_marcacoes, "exec_driver_sql"):
            rows = [dict(r) for r in conn_or_marcacoes.exec_driver_sql("SELECT * FROM marcacoes ORDER BY nsr ASC").mappings().all()]
        else:
            raise TypeError("verificar_integridade_cadeia espera uma lista de marcações ou uma conexão SQLAlchemy.")

        if not rows:
            return {
                "status": "INTEGRO",
                "total_marcacoes": 0,
                "primeiro_nsr_afetado": None,
                "inconsistencias": []
            }

        inconsistencias = []
        primeiro_nsr_afetado = None
        prev_nsr = 0
        prev_hash = Portaria671AFD.GENESIS_HASH

        for idx, m in enumerate(rows):
            nsr = m["nsr"]

            # 1. Validação de Sequência de NSR
            if idx == 0:
                if nsr != 1:
                    inconsistencias.append(f"Lacuna inicial de NSR: esperado 1, encontrado {nsr}")
                    if primeiro_nsr_afetado is None:
                        primeiro_nsr_afetado = nsr
            else:
                expected_nsr = prev_nsr + 1
                if nsr != expected_nsr:
                    inconsistencias.append(f"Quebra de sequência no NSR: esperado {expected_nsr}, encontrado {nsr}")
                    if primeiro_nsr_afetado is None:
                        primeiro_nsr_afetado = nsr

            # 2. Validação de Encadeamento de Hashes
            if idx == 0:
                if m["hash_anterior"] != Portaria671AFD.GENESIS_HASH:
                    inconsistencias.append(
                        f"Hash anterior do primeiro registro (NSR {nsr}) inválido: esperado {Portaria671AFD.GENESIS_HASH}, encontrado {m['hash_anterior']}"
                    )
                    if primeiro_nsr_afetado is None:
                        primeiro_nsr_afetado = nsr
            else:
                if m["hash_anterior"] != prev_hash:
                    inconsistencias.append(
                        f"Quebra de encadeamento no NSR {nsr}: hash_anterior ({m['hash_anterior']}) não confere com hash_sha256 do registro anterior NSR {prev_nsr} ({prev_hash})"
                    )
                    if primeiro_nsr_afetado is None:
                        primeiro_nsr_afetado = nsr

            # 3. Recálculo do Digest SHA-256
            calc_hash = Portaria671AFD.calcular_hash_registro_tipo_7(
                nsr=m["nsr"],
                data_hora_marcacao_iso=m["data_hora_marcacao"],
                cpf=m["cpf"],
                data_hora_gravacao_iso=m["data_hora_gravacao"],
                tipo_coletor=m["tipo_coletor"],
                indicador_conexao=m["indicador_conexao"],
                hash_anterior=m["hash_anterior"]
            )
            if calc_hash != m["hash_sha256"]:
                inconsistencias.append(
                    f"Adulteração detectada no NSR {nsr}: hash recalculado ({calc_hash}) não confere com hash gravado ({m['hash_sha256']})"
                )
                if primeiro_nsr_afetado is None:
                    primeiro_nsr_afetado = nsr

            prev_nsr = nsr
            prev_hash = m["hash_sha256"]

        return {
            "status": "INTEGRO" if len(inconsistencias) == 0 else "INCONSISTENTE",
            "total_marcacoes": len(rows),
            "primeiro_nsr_afetado": primeiro_nsr_afetado,
            "inconsistencias": inconsistencias
        }

    @staticmethod
    def gerar_afd_completo(empresa: dict, marcacoes: list, data_inicio: str = None, data_fim: str = None) -> str:
        """
        Gera o arquivo texto (.AFD) completo com cabeçalho Tipo 1, registros Tipo 7 e trailer Tipo 9.
        Portaria MTP nº 671/2021 Anexo V.
        """
        linhas = []

        def _formatar_dmy(data_str: str, default_dmy: str) -> str:
            if not data_str:
                return default_dmy
            try:
                dt_clean = data_str[:10]
                return datetime.strptime(dt_clean, "%Y-%m-%d").strftime("%d%m%Y")
            except Exception:
                return default_dmy

        # Registro Tipo 1: Cabeçalho
        cnpj_clean = "".join([c for c in empresa.get("cnpj", "") if c.isdigit()]).zfill(14)
        razao = empresa.get("razao_social", "EMPRESA EXEMPLO")[:150].ljust(150)
        num_registro_rep_p = "REPP-998877665544".ljust(17) # Registro do software no MTE
        hoje_dmy = datetime.now().strftime("%d%m%Y")
        hora_hm = datetime.now().strftime("%H%M")

        default_ini = marcacoes[0]["data_hora_marcacao"][:10] if marcacoes else hoje_dmy
        default_fim = marcacoes[-1]["data_hora_marcacao"][:10] if marcacoes else hoje_dmy
        dt_ini_dmy = _formatar_dmy(data_inicio, _formatar_dmy(default_ini, hoje_dmy))
        dt_fim_dmy = _formatar_dmy(data_fim, _formatar_dmy(default_fim, hoje_dmy))

        # Cabeçalho padrão: NSR 000000000 + Tipo 1 + Tipo Empregador 1 (CNPJ) + CNPJ 14 + CEI 14 (zeros) + Razão 150 + RegREP 17 + DtIni 8 + DtFim 8 + DtGer 8 + HrGer 4
        cabecalho = f"00000000011{cnpj_clean}{'0'*14}{razao}{num_registro_rep_p}{dt_ini_dmy}{dt_fim_dmy}{hoje_dmy}{hora_hm}"
        linhas.append(cabecalho)

        ultimo_hash = Portaria671AFD.GENESIS_HASH
        count_tipo_7 = 0

        for m in marcacoes:
            linha_7 = Portaria671AFD.formatar_linha_tipo_7(
                nsr=m["nsr"],
                data_hora_marcacao_iso=m["data_hora_marcacao"],
                cpf=m["cpf"],
                data_hora_gravacao_iso=m["data_hora_gravacao"],
                tipo_coletor=m["tipo_coletor"],
                indicador_conexao=m["indicador_conexao"],
                hash_sha256=m["hash_sha256"]
            )
            linhas.append(linha_7)
            ultimo_hash = m["hash_sha256"]
            count_tipo_7 += 1

        # Registro Tipo 9: Trailer
        count_str = f"{count_tipo_7:09d}"
        trailer = f"9999999999{count_str}{ultimo_hash:<64}"
        linhas.append(trailer)

        return "\r\n".join(linhas) + "\r\n"

    @staticmethod
    def gerar_estrutura_aej(empresa: dict, colaboradores_detalhes: list, periodo: dict) -> dict:
        """
        Gera a estrutura oficial do Arquivo Eletrônico de Jornada (AEJ) conforme Portaria MTP nº 671/2021 Anexo VI.
        """
        return {
            "versao_layout": "Portaria 671/2021 Anexo VI",
            "data_hora_geracao": datetime.now().isoformat(),
            "periodo": periodo,
            "empregador": {
                "razao_social": empresa.get("razao_social"),
                "cnpj": empresa.get("cnpj"),
                "local_trabalho": empresa.get("local_trabalho"),
                "cnae": empresa.get("cnae")
            },
            "colaboradores": colaboradores_detalhes
        }
