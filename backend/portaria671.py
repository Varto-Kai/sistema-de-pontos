import hashlib
from datetime import datetime

class Portaria671AFD:
    """
    Implementação oficial do Arquivo Fonte de Dados (AFD) para REP-P
    (Registrador Eletrônico de Ponto por Programa) conforme Portaria MTP nº 671/2021, Anexo V.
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
    def gerar_afd_completo(empresa: dict, marcacoes: list) -> str:
        """
        Gera o arquivo texto (.AFD) completo com cabeçalho Tipo 1, registros Tipo 7 e trailer Tipo 9.
        """
        linhas = []

        # Registro Tipo 1: Cabeçalho
        cnpj_clean = "".join([c for c in empresa.get("cnpj", "") if c.isdigit()]).zfill(14)
        razao = empresa.get("razao_social", "EMPRESA EXEMPLO")[:150].ljust(150)
        num_registro_rep_p = "REPP-998877665544".ljust(17) # Registro do software no MTE
        hoje_dmy = datetime.now().strftime("%d%m%Y")
        hora_hm = datetime.now().strftime("%H%M")
        
        # Cabeçalho padrão: NSR 000000000 + Tipo 1 + Tipo Empregador 1 (CNPJ) + CNPJ 14 + CEI 14 (zeros) + Razão 150 + RegREP 17 + DtIni 8 + DtFim 8 + DtGer 8 + HrGer 4
        cabecalho = f"00000000011{cnpj_clean}{'0'*14}{razao}{num_registro_rep_p}{hoje_dmy}{hoje_dmy}{hoje_dmy}{hora_hm}"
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
