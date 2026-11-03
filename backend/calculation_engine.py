from datetime import datetime, timedelta, time
import math

class CalculationEngine:
    """
    Motor de Cálculo e Tratamento de Ponto (PTRP - Programa de Tratamento de Registro de Ponto)
    em conformidade com a CLT e Portaria MTP nº 671/2021.
    """

    TOLERANCIA_MAX_DIARIA_MINUTOS = 10
    TOLERANCIA_BATIDA_MINUTOS = 5
    FATOR_HORA_NOTURNA = 60.0 / 52.5 # ~1.142857 (Art. 73 § 1º da CLT)

    @staticmethod
    def parse_iso_datetime(dt_str: str) -> datetime:
        # Suporta ISO com ou sem fuso
        clean = dt_str.replace("Z", "+00:00")
        if "+" in clean:
            clean = clean.split("+")[0]
        elif clean.count("-") > 2:
            # Tem timezone negativo ex: -03:00
            parts = clean.rsplit("-", 1)
            clean = parts[0]
        return datetime.fromisoformat(clean)

    @staticmethod
    def minutos_entre(dt_inicio: datetime, dt_fim: datetime) -> int:
        return int((dt_fim - dt_inicio).total_seconds() / 60)

    @staticmethod
    def calcular_minutos_noturnos(dt_inicio: datetime, dt_fim: datetime) -> float:
        """
        Calcula os minutos trabalhados entre 22:00 e 05:00 e converte pela hora ficta (52m30s -> 60m).
        """
        total_minutos_noturnos_reais = 0
        curr = dt_inicio
        step = timedelta(minutes=1)

        while curr < dt_fim:
            hora = curr.hour
            # Noturno urbano CLT: 22h às 05h
            if hora >= 22 or hora < 5:
                total_minutos_noturnos_reais += 1
            curr += step

        # Aplica a hora ficta noturna: cada 52.5 minutos reais valem 60 minutos contratuais
        return total_minutos_noturnos_reais * CalculationEngine.FATOR_HORA_NOTURNA

    @staticmethod
    def apurar_dia(
        colaborador: dict,
        data_str: str, # "AAAA-MM-DD"
        marcacoes_dia: list, # lista de strings ISO ou datetimes
        ajustes_dia: list = None
    ) -> dict:
        """
        Apurar a jornada de um colaborador para um determinado dia.
        Aplica tolerância CLT Art. 58, calcula HE 50/100, adicional noturno, atrasos e faltas.
        """
        if ajustes_dia is None:
            ajustes_dia = []

        # Coletar batidas válidas (ordenadas cronologicamente)
        batidas_dts = []
        for m in marcacoes_dia:
            if isinstance(m, str):
                dt = CalculationEngine.parse_iso_datetime(m)
            elif isinstance(m, dict):
                if not m.get("desconsiderada", False):
                    dt = CalculationEngine.parse_iso_datetime(m["data_hora_marcacao"])
                else:
                    continue
            else:
                dt = m
            batidas_dts.append(dt)

        # Adicionar inclusões manuais de ajustes aprovados
        for aj in ajustes_dia:
            if aj.get("status") == "APROVADO" and aj.get("tipo_ajuste") == "INCLUSAO_PONTO":
                dt_inc = datetime.fromisoformat(f"{data_str}T{aj['hora_ajuste']}:00")
                batidas_dts.append(dt_inc)

        batidas_dts.sort()

        jornada_prevista_minutos = colaborador.get("jornada_diaria_minutos", 480)
        eh_domingo = datetime.strptime(data_str, "%Y-%m-%d").weekday() == 6
        eh_sabado = datetime.strptime(data_str, "%Y-%m-%d").weekday() == 5
        escala = colaborador.get("escala_tipo", "5x2")

        # Se for escala 5x2 e fim de semana, jornada prevista é 0
        if escala == "5x2" and (eh_sabado or eh_domingo):
            jornada_prevista_minutos = 0

        # Verificar se tem atestado abonando o dia
        tem_atestado = any(
            aj.get("status") == "APROVADO" and aj.get("tipo_ajuste") == "ABONO_ATESTADO"
            for aj in ajustes_dia
        )

        inconsistencias = []
        if len(batidas_dts) % 2 != 0:
            inconsistencias.append("Número ímpar de batidas (possível esquecimento de registro)")

        # Calcular pares trabalhados
        minutos_trabalhados = 0
        minutos_noturnos_computados = 0.0

        i = 0
        while i + 1 < len(batidas_dts):
            entrada = batidas_dts[i]
            saida = batidas_dts[i+1]
            duracao = CalculationEngine.minutos_entre(entrada, saida)
            if duracao > 0:
                minutos_trabalhados += duracao
                minutos_noturnos_computados += CalculationEngine.calcular_minutos_noturnos(entrada, saida)
            i += 2

        # Verificação de Falta
        eh_falta = False
        if jornada_prevista_minutos > 0 and len(batidas_dts) == 0:
            if tem_atestado:
                inconsistencias.append("Falta abonada por Atestado Médico")
                minutos_trabalhados = jornada_prevista_minutos # Considera cumprida por abono
            else:
                eh_falta = True
                inconsistencias.append("Falta não justificada")

        # Comparação com a jornada prevista aplicando tolerância CLT Art. 58 § 1º
        diferenca = minutos_trabalhados - jornada_prevista_minutos
        horas_extras_50 = 0
        horas_extras_100 = 0
        atraso_minutos = 0

        if abs(diferenca) <= CalculationEngine.TOLERANCIA_MAX_DIARIA_MINUTOS and jornada_prevista_minutos > 0:
            # Dentro da tolerância legal de 10 min: ajusta para a jornada contratual exata
            minutos_trabalhados_ajustados = jornada_prevista_minutos
            saldo_dia = 0
        else:
            minutos_trabalhados_ajustados = minutos_trabalhados
            saldo_dia = diferenca

            if diferenca > 0:
                if eh_domingo:
                    horas_extras_100 = diferenca
                else:
                    horas_extras_50 = diferenca
            elif diferenca < 0 and not eh_falta:
                atraso_minutos = abs(diferenca)

        # Se colaborador tem banco de horas ativo, as horas extras alimentam o banco de horas
        usa_banco = colaborador.get("banco_horas_ativo", 1)
        credito_banco = saldo_dia if (usa_banco and not eh_falta) else 0

        return {
            "data": data_str,
            "batidas": [dt.strftime("%H:%M") for dt in batidas_dts],
            "total_trabalhado_minutos": minutos_trabalhados,
            "total_previsto_minutos": jornada_prevista_minutos,
            "horas_extras_50_minutos": horas_extras_50 if not usa_banco else 0,
            "horas_extras_100_minutos": horas_extras_100 if not usa_banco else 0,
            "adicional_noturno_minutos": int(round(minutos_noturnos_computados)),
            "atrasos_minutos": atraso_minutos if not usa_banco else 0,
            "saldo_banco_minutos": credito_banco,
            "eh_falta": eh_falta,
            "tem_atestado": tem_atestado,
            "inconsistencias": inconsistencias
        }

    @staticmethod
    def formatar_minutos_para_hhmm(minutos: int) -> str:
        sinal = "-" if minutos < 0 else ""
        min_abs = abs(minutos)
        horas = min_abs // 60
        mins = min_abs % 60
        return f"{sinal}{horas:02d}:{mins:02d}"
