from datetime import datetime, timedelta, time, timezone
import math

class CalculationEngine:
    """
    Motor de Cálculo e Tratamento de Ponto (PTRP - Programa de Tratamento de Registro de Ponto)
    em conformidade com a CLT e Portaria MTP nº 671/2021.
    """

    TOLERANCIA_MAX_DIARIA_MINUTOS = 10
    TOLERANCIA_BATIDA_MINUTOS = 5

    @staticmethod
    def obter_etapas_padrao_colaborador(colaborador: dict) -> list[dict]:
        """
        Retorna as 4 etapas contratuais padrão de jornada do colaborador (CLT).
        Centraliza a definição para evitar duplicação entre domínios (ADR-002).
        """
        return [
            {"indice": 1, "nome": "Entrada", "campo_previsto": colaborador.get("horario_entrada") or "08:00"},
            {"indice": 2, "nome": "Saída para Intervalo", "campo_previsto": colaborador.get("horario_saida_intervalo") or "12:00"},
            {"indice": 3, "nome": "Retorno do Intervalo", "campo_previsto": colaborador.get("horario_retorno_intervalo") or "13:00"},
            {"indice": 4, "nome": "Saída Final", "campo_previsto": colaborador.get("horario_saida") or "17:00"},
        ]
    FATOR_HORA_NOTURNA = 60.0 / 52.5 # ~1.142857 (Art. 73 § 1º da CLT)
    LIMITE_HE_DIARIA_MINUTOS = 120 # 2 horas diárias (Art. 59 CLT)
    FUSO_ESTABELECIMENTO = timezone(timedelta(hours=-3))

    @staticmethod
    def parse_iso_datetime(dt_str: str) -> datetime:
        """
        Suporta ISO com ou sem fuso horário.
        Se contiver offset explícito (Z, +00:00, -04:00, etc.), normaliza para o fuso
        do estabelecimento (-03:00) e retorna datetime naive local para cálculos consistentes.
        """
        raw = dt_str.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is not None:
            dt = dt.astimezone(CalculationEngine.FUSO_ESTABELECIMENTO).replace(tzinfo=None)
        return dt

    @staticmethod
    def minutos_entre(dt_inicio: datetime, dt_fim: datetime) -> int:
        """Diferença em minutos inteiros entre duas datas."""
        return int((dt_fim - dt_inicio).total_seconds() / 60)

    @staticmethod
    def obter_horarios_previstos(colaborador: dict, data_str: str) -> list:
        """
        Gera a lista de datetimes previstos para a escala do colaborador na data_str especificada.
        Trata transições de meia-noite automaticamente incrementando o dia civil.
        """
        times_list = []
        if "horarios_previstos" in colaborador and colaborador["horarios_previstos"]:
            times_list = colaborador["horarios_previstos"]
        else:
            entrada = colaborador.get("horario_entrada")
            saida = colaborador.get("horario_saida")
            saida_int = colaborador.get("horario_saida_intervalo")
            retorno_int = colaborador.get("horario_retorno_intervalo")

            if entrada and saida:
                if saida_int and retorno_int:
                    times_list = [entrada, saida_int, retorno_int, saida]
                else:
                    times_list = [entrada, saida]

        dts = []
        base_date = datetime.strptime(data_str, "%Y-%m-%d")
        dia_offset = 0
        prev_t = None

        for item in times_list:
            if isinstance(item, datetime):
                dts.append(item)
                continue
            t_str = str(item)
            t_part = t_str.split("T")[-1][:5]
            h, m = map(int, t_part.split(":"))
            curr_t = time(h, m)
            if prev_t is not None and curr_t < prev_t:
                dia_offset += 1
            dts.append(base_date + timedelta(days=dia_offset, hours=h, minutes=m))
            prev_t = curr_t

        return dts

    @staticmethod
    def calcular_minutos_noturnos(
        dt_inicio: datetime,
        dt_fim: datetime,
        prorrogacao_com_hora_ficta: bool = False,
        jornada_integral_cumprida: bool = None
    ) -> float:
        """
        Calcula os minutos trabalhados entre 22:00 e 05:00 e converte pela hora ficta (52m30s -> 60m).
        Aplica prorrogação de jornada noturna (Súmula 60, II do TST e Art. 73 § 5º da CLT)
        quando a jornada é cumprida integralmente no período noturno e prossegue após as 05:00.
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

        # Minutos noturnos na janela urbana com hora ficta
        minutos_noturnos_computados = total_minutos_noturnos_reais * CalculationEngine.FATOR_HORA_NOTURNA

        # Avaliação de Prorrogação (Súmula 60, II do TST):
        # Cumprida integralmente a jornada no período noturno e prorrogada esta após 05:00
        cumprida_integral = jornada_integral_cumprida
        if cumprida_integral is None:
            # Critério objetivo: iniciou até as 22h05 ou cumpriu período substancial noturno (>= 350 min reais)
            hora_inicio = dt_inicio.time()
            iniciou_no_noturno = (hora_inicio >= time(21, 55) or hora_inicio <= time(5, 5))
            cumprida_integral = (iniciou_no_noturno and total_minutos_noturnos_reais >= 350)

        minutos_prorrogados = 0
        # Verificar se o término da jornada ultrapassa as 05:00 do dia seguinte ao início
        marco_05h = datetime(dt_inicio.year, dt_inicio.month, dt_inicio.day, 5, 0)
        if dt_inicio.hour >= 12: # Iniciou à noite (ex: 22h)
            marco_05h += timedelta(days=1)

        if cumprida_integral and dt_fim > marco_05h:
            # Trecho trabalhado estritamente após as 05:00
            inicio_prorrogacao = max(dt_inicio, marco_05h)
            minutos_prorrogados = max(0, int((dt_fim - inicio_prorrogacao).total_seconds() / 60))

            if prorrogacao_com_hora_ficta:
                minutos_noturnos_computados += minutos_prorrogados * CalculationEngine.FATOR_HORA_NOTURNA
            else:
                minutos_noturnos_computados += minutos_prorrogados

        return minutos_noturnos_computados

    @staticmethod
    def extrair_batidas_dts(marcacoes_dia: list, ajustes_dia: list = None, data_str: str = "") -> list:
        """Extrai e ordena cronologicamente todas as batidas válidas (originais e incluídas por ajuste)."""
        if ajustes_dia is None:
            ajustes_dia = []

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

        for aj in ajustes_dia:
            if aj.get("status") == "APROVADO" and aj.get("tipo_ajuste") == "INCLUSAO_PONTO":
                dt_inc = datetime.fromisoformat(f"{data_str}T{aj['hora_ajuste']}:00")
                batidas_dts.append(dt_inc)

        batidas_dts.sort()
        return batidas_dts

    @staticmethod
    def apurar_dia(
        colaborador: dict,
        data_str: str, # "AAAA-MM-DD"
        marcacoes_dia: list, # lista de strings ISO, dicts ou datetimes
        ajustes_dia: list = None,
        jornada_noturna_anterior: bool = False,
        prorrogacao_com_hora_ficta: bool = False
    ) -> dict:
        """
        Apurar a jornada de um colaborador para um determinado dia.
        Aplica tolerância CLT Art. 58 § 1º e Súmula 366 TST, cômputo integral quando excedido,
        adicional noturno com hora ficta e prorrogação (Súmula 60 TST), HE 50/100, banco de horas, atrasos,
        intervalo intrajornada (Art. 71 CLT) e faltas.
        """
        if ajustes_dia is None:
            ajustes_dia = []

        # Coletar batidas válidas (ordenadas cronologicamente)
        batidas_dts = CalculationEngine.extrair_batidas_dts(marcacoes_dia, ajustes_dia, data_str)

        # FR-023 / Cenário 6.3: Colaborador Isento de Controle de Jornada (Art. 62 da CLT)
        if colaborador.get("isento_ponto"):
            return {
                "data": data_str,
                "isento_controle": True,
                "batidas": [dt.strftime("%H:%M") for dt in batidas_dts],
                "total_trabalhado_minutos": 0,
                "total_previsto_minutos": 0,
                "horas_extras_50_minutos": 0,
                "horas_extras_100_minutos": 0,
                "adicional_noturno_minutos": 0,
                "atrasos_minutos": 0,
                "saldo_banco_minutos": 0,
                "eh_falta": False,
                "tem_atestado": False,
                "intervalo_suprimido_minutos": 0,
                "indenizacao_intervalo_minutos": 0,
                "inconsistencias": []
            }

        jornada_prevista_minutos = colaborador.get("jornada_diaria_minutos", 480)
        dt_dia = datetime.strptime(data_str, "%Y-%m-%d")
        eh_domingo = dt_dia.weekday() == 6
        eh_sabado = dt_dia.weekday() == 5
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
        marcacao_impar = (len(batidas_dts) % 2 != 0)
        if marcacao_impar:
            inconsistencias.append("MARCACAO_IMPAR: Número ímpar de batidas (possível esquecimento de registro)")

        # Obter horários previstos da escala
        horarios_previstos = CalculationEngine.obter_horarios_previstos(colaborador, data_str)

        # Intervalo previsto na escala
        intervalo_previsto = 0
        if len(horarios_previstos) == 4:
            intervalo_previsto = CalculationEngine.minutos_entre(horarios_previstos[1], horarios_previstos[2])
        elif len(horarios_previstos) == 2 and jornada_prevista_minutos > 0:
            span_previsto = CalculationEngine.minutos_entre(horarios_previstos[0], horarios_previstos[1])
            if span_previsto > jornada_prevista_minutos:
                intervalo_previsto = span_previsto - jornada_prevista_minutos

        # Opção jurídica de hora ficta na prorrogação
        ficta_prorrogacao = colaborador.get("prorrogacao_com_hora_ficta", False) or prorrogacao_com_hora_ficta

        # Calcular pares trabalhados e adicional noturno
        minutos_trabalhados = 0
        minutos_noturnos_computados = 0.0

        if len(batidas_dts) == 2 and intervalo_previsto > 0:
            # Registro simplificado com intervalo pré-assinalado (Art. 74 § 2º CLT)
            entrada = batidas_dts[0]
            saida = batidas_dts[1]
            duracao_bruta = CalculationEngine.minutos_entre(entrada, saida)
            duracao = max(0, duracao_bruta - intervalo_previsto)
            minutos_trabalhados = duracao
            minutos_noturnos_computados += CalculationEngine.calcular_minutos_noturnos(
                entrada, saida, prorrogacao_com_hora_ficta=ficta_prorrogacao
            )
        else:
            i = 0
            while i + 1 < len(batidas_dts):
                entrada = batidas_dts[i]
                saida = batidas_dts[i+1]
                duracao = CalculationEngine.minutos_entre(entrada, saida)
                if duracao > 0:
                    minutos_trabalhados += duracao
                    minutos_noturnos_computados += CalculationEngine.calcular_minutos_noturnos(
                        entrada, saida, prorrogacao_com_hora_ficta=ficta_prorrogacao
                    )
                i += 2

        # Verificação de Falta
        eh_falta = False
        dia_folga_noturna = (
            jornada_noturna_anterior
            or colaborador.get("jornada_noturna_anterior", False)
            or colaborador.get("descanso_pos_noturno", False)
        )

        if jornada_prevista_minutos > 0 and len(batidas_dts) == 0:
            if tem_atestado:
                inconsistencias.append("Falta abonada por Atestado Médico")
                minutos_trabalhados = jornada_prevista_minutos
            elif dia_folga_noturna:
                # Dia subsequente a turno que cruzou a meia-noite (Cenário 3.8 / FR-014)
                eh_falta = False
            else:
                eh_falta = True
                inconsistencias.append("Falta não justificada")

        # Tolerância CLT Art. 58 § 1º e Súmula 366 TST:
        # Comparação individual de cada batida contra o horário previsto da escala.
        # Tolerância: até 5 min por marcação E até 10 min somados em módulo no dia.
        tolerancia_batida = colaborador.get("tolerancia_batida_minutos", CalculationEngine.TOLERANCIA_BATIDA_MINUTOS)
        tolerancia_diaria = colaborador.get("tolerancia_diaria_minutos", CalculationEngine.TOLERANCIA_MAX_DIARIA_MINUTOS)

        desvios = []
        if len(horarios_previstos) > 0 and len(batidas_dts) > 0 and not marcacao_impar:
            if len(batidas_dts) == len(horarios_previstos):
                for b_dt, p_dt in zip(batidas_dts, horarios_previstos):
                    desvios.append(CalculationEngine.minutos_entre(p_dt, b_dt))
            elif len(batidas_dts) == 2 and len(horarios_previstos) >= 2:
                # Entrada e saída final
                desvios.append(CalculationEngine.minutos_entre(horarios_previstos[0], batidas_dts[0]))
                desvios.append(CalculationEngine.minutos_entre(horarios_previstos[-1], batidas_dts[1]))
            else:
                desvios.append(minutos_trabalhados - jornada_prevista_minutos)
        elif len(batidas_dts) > 0 and not marcacao_impar:
            desvios.append(minutos_trabalhados - jornada_prevista_minutos)

        excedeu_batida = any(abs(d) > tolerancia_batida for d in desvios)
        soma_modulo_desvios = sum(abs(d) for d in desvios)
        excedeu_diario = soma_modulo_desvios > tolerancia_diaria

        dentro_tolerancia = (
            not marcacao_impar
            and not excedeu_batida
            and not excedeu_diario
            and jornada_prevista_minutos > 0
            and len(batidas_dts) > 0
            and not eh_falta
        )

        horas_extras_50 = 0
        horas_extras_100 = 0
        atraso_minutos = 0

        if marcacao_impar:
            # Seção 4 da Spec: Marcações ímpares sinalizam MARCACAO_IMPAR / INCONSISTENCIA e
            # NÃO geram apuração definitiva de atraso ou débito em banco de horas até regularização.
            minutos_trabalhados_ajustados = minutos_trabalhados
            saldo_dia = 0
        elif dentro_tolerancia:
            # Dentro dos limites legais: apura a jornada prevista exata (sem atrasos e sem extras)
            minutos_trabalhados_ajustados = jornada_prevista_minutos
            saldo_dia = 0
        else:
            # Tolerância excedida: cômputo integral do desvio sem deduções
            diferenca = minutos_trabalhados - jornada_prevista_minutos
            minutos_trabalhados_ajustados = minutos_trabalhados
            saldo_dia = diferenca

            if diferenca > 0:
                if eh_domingo:
                    horas_extras_100 = diferenca
                else:
                    horas_extras_50 = diferenca
            elif diferenca < 0 and not eh_falta:
                atraso_minutos = abs(diferenca)

        # Regra de banco de horas vs folha
        usa_banco = colaborador.get("banco_horas_ativo", 1)
        credito_banco = saldo_dia if (usa_banco and not eh_falta and not marcacao_impar) else 0

        # Alerta legal se as horas extras do dia passarem de 2 horas (Art. 59 da CLT)
        total_extras_dia = (horas_extras_50 + horas_extras_100) if not usa_banco else (saldo_dia if saldo_dia > 0 else 0)
        if total_extras_dia > CalculationEngine.LIMITE_HE_DIARIA_MINUTOS:
            inconsistencias.append(
                f"EXCESSO_HORAS_EXTRAS: {total_extras_dia} minutos extras excedem o limite legal diário de 2 horas (Art. 59 CLT)"
            )

        # Apuração de Intervalo Intrajornada (Art. 71 CLT / Cenário 3.6)
        intervalo_suprimido = 0
        indenizacao_intervalo = 0

        if escala != "12x36" and len(batidas_dts) >= 2 and len(batidas_dts) % 2 == 0 and not eh_falta:
            intervalo_cumprido = 0
            if len(batidas_dts) == 2:
                if intervalo_previsto > 0:
                    intervalo_cumprido = intervalo_previsto
                else:
                    intervalo_cumprido = 0
            else:
                intervalo_cumprido = sum(
                    CalculationEngine.minutos_entre(batidas_dts[i], batidas_dts[i+1])
                    for i in range(1, len(batidas_dts) - 1, 2)
                )

            minimo_obrigatorio = 0
            if minutos_trabalhados > 360: # > 6 horas
                minimo_obrigatorio = 60
            elif minutos_trabalhados > 240: # Entre 4 e 6 horas (Art. 71 § 1º CLT)
                minimo_obrigatorio = 15

            if minimo_obrigatorio > 0 and intervalo_cumprido < minimo_obrigatorio:
                intervalo_suprimido = minimo_obrigatorio - intervalo_cumprido
                indenizacao_intervalo = int(round(intervalo_suprimido * 1.5))
                inconsistencias.append(
                    f"INTERVALO_INSUFICIENTE: {intervalo_suprimido} minutos suprimidos (mínimo de {minimo_obrigatorio} min)"
                )

        return {
            "data": data_str,
            "isento_controle": False,
            "batidas": [dt.strftime("%H:%M") for dt in batidas_dts],
            "total_trabalhado_minutos": minutos_trabalhados_ajustados,
            "total_previsto_minutos": jornada_prevista_minutos,
            "horas_extras_50_minutos": horas_extras_50 if not usa_banco else 0,
            "horas_extras_100_minutos": horas_extras_100 if not usa_banco else 0,
            "adicional_noturno_minutos": int(round(minutos_noturnos_computados)),
            "atrasos_minutos": atraso_minutos if not usa_banco else 0,
            "saldo_banco_minutos": credito_banco,
            "eh_falta": eh_falta,
            "tem_atestado": tem_atestado,
            "intervalo_suprimido_minutos": intervalo_suprimido,
            "indenizacao_intervalo_minutos": indenizacao_intervalo,
            "inconsistencias": inconsistencias
        }

    @staticmethod
    def agrupar_marcacoes_por_jornada(marcacoes: list, colaborador: dict = None) -> dict:
        """
        Agrupa marcações vinculando jornadas que cruzam a meia-noite integralmente ao dia de início (FR-014 / Cenário 3.8).
        Retorna dicionário { 'AAAA-MM-DD': [marcacoes...] }.
        """
        if not marcacoes:
            return {}

        # Normalizar marcações com data_hora datetime
        itens = []
        for m in marcacoes:
            if isinstance(m, str):
                dt = CalculationEngine.parse_iso_datetime(m)
                itens.append({"dt": dt, "raw": m})
            elif isinstance(m, dict):
                dt = CalculationEngine.parse_iso_datetime(m["data_hora_marcacao"])
                itens.append({"dt": dt, "raw": m})
            else:
                itens.append({"dt": m, "raw": m})

        itens.sort(key=lambda x: x["dt"])

        jornadas = {}
        i = 0
        while i < len(itens):
            curr_item = itens[i]
            data_inicio_jornada = curr_item["dt"].strftime("%Y-%m-%d")

            if data_inicio_jornada not in jornadas:
                jornadas[data_inicio_jornada] = []

            jornadas[data_inicio_jornada].append(curr_item["raw"])
            eh_entrada = (len(jornadas[data_inicio_jornada]) % 2 == 1)

            # Se for batida de ENTRADA noturna (iniciada >= 18h),
            # agrupar as batidas subsequentes daquele turno que cruzam a meia-noite (até 12:00 do dia seguinte e dentro de 14h da entrada),
            # suportando tanto turno direto (2 batidas) quanto turno noturno com intervalo na madrugada (4 batidas).
            if eh_entrada and curr_item["dt"].hour >= 18:
                dt_inicio_turno = curr_item["dt"]
                dia_seguinte = dt_inicio_turno.date() + timedelta(days=1)
                j = i + 1
                while j < len(itens) and len(jornadas[data_inicio_jornada]) < 4:
                    cand = itens[j]
                    prev_dt = itens[j - 1]["dt"]
                    diff_desde_inicio = (cand["dt"] - dt_inicio_turno).total_seconds() / 3600.0
                    gap_desde_anterior = (cand["dt"] - prev_dt).total_seconds() / 3600.0

                    # Se precisamos fechar um par aberto (ímpar) ou se é retorno de intervalo curto (<= 2h) na madrugada
                    precisa_fechar_par = (len(jornadas[data_inicio_jornada]) % 2 == 1)
                    eh_intervalo_curto_madrugada = (not precisa_fechar_par and gap_desde_anterior <= 2.5)

                    if (precisa_fechar_par or eh_intervalo_curto_madrugada) and (
                        cand["dt"].date() == dt_inicio_turno.date()
                        or (cand["dt"].date() == dia_seguinte and cand["dt"].hour <= 12 and diff_desde_inicio <= 15)
                    ):
                        jornadas[data_inicio_jornada].append(cand["raw"])
                        j += 1
                    else:
                        break
                i = j
                continue

            i += 1

        return jornadas

    @staticmethod
    def apurar_periodo(
        colaborador: dict,
        data_inicio: str,
        data_fim: str,
        marcacoes: list,
        ajustes: list = None
    ) -> list:
        """
        Apura todo um período para um colaborador, consolidando jornadas que cruzam a meia-noite
        no dia de início, evitando falta indevida no dia seguinte (Cenário 3.8 / FR-014), e verificando
        o descanso interjornada mínimo de 11 horas consecutivas (Art. 66 CLT / Cenário 3.7).
        """
        if ajustes is None:
            ajustes = []

        jornadas_marcacoes = CalculationEngine.agrupar_marcacoes_por_jornada(marcacoes, colaborador)

        # Mapear ajustes por data
        ajustes_por_dia = {}
        for aj in ajustes:
            dt_aj = aj.get("data_ajuste", "")
            if dt_aj:
                ajustes_por_dia.setdefault(dt_aj, []).append(aj)

        dt_ini = datetime.strptime(data_inicio, "%Y-%m-%d")
        dt_end = datetime.strptime(data_fim, "%Y-%m-%d")

        dias_apurados = []
        curr = dt_ini
        turno_madrugada_anterior = False
        ultima_saida_anterior_dt = None

        while curr <= dt_end:
            data_str = curr.strftime("%Y-%m-%d")
            marcacoes_dia = jornadas_marcacoes.get(data_str, [])
            ajustes_dia = ajustes_por_dia.get(data_str, [])

            batidas_dts = CalculationEngine.extrair_batidas_dts(marcacoes_dia, ajustes_dia, data_str)

            # Verificação de Descanso Interjornada (Art. 66 da CLT / Cenário 3.7)
            # Comparar a última batida de saída da jornada anterior com a primeira batida de entrada do dia
            interjornada_inconsistencia = None
            if not colaborador.get("isento_ponto") and ultima_saida_anterior_dt is not None and len(batidas_dts) > 0:
                primeira_entrada_dt = batidas_dts[0]
                descanso_minutos = CalculationEngine.minutos_entre(ultima_saida_anterior_dt, primeira_entrada_dt)
                if 0 <= descanso_minutos < 660:
                    diferenca = 660 - descanso_minutos
                    descanso_horas = descanso_minutos // 60
                    descanso_mins = descanso_minutos % 60
                    interjornada_inconsistencia = (
                        f"INTERJORNADA_INFERIOR_11H: descanso de {descanso_horas}h{descanso_mins:02d}m "
                        f"inferior ao limite legal de 11h (diferença: {diferenca} minutos)"
                    )

            apurado = CalculationEngine.apurar_dia(
                colaborador=colaborador,
                data_str=data_str,
                marcacoes_dia=marcacoes_dia,
                ajustes_dia=ajustes_dia,
                jornada_noturna_anterior=turno_madrugada_anterior
            )

            if interjornada_inconsistencia:
                apurado["inconsistencias"].append(interjornada_inconsistencia)

            dias_apurados.append(apurado)

            # Atualizar última saída para a próxima jornada
            if len(batidas_dts) >= 2 and len(batidas_dts) % 2 == 0:
                ultima_saida_anterior_dt = batidas_dts[-1]
            elif len(batidas_dts) == 0:
                pass # Folga/dia sem registro mantém a saída anterior para aferir descanso
            else:
                ultima_saida_anterior_dt = None

            # Verificar se a jornada deste dia cruzou a meia-noite (terminou na data de amanhã)
            dt_amanha = (curr + timedelta(days=1)).strftime("%Y-%m-%d")
            terminou_no_dia_seguinte = False
            for dt_m in batidas_dts:
                if dt_m.strftime("%Y-%m-%d") == dt_amanha:
                    terminou_no_dia_seguinte = True
                    break

            turno_madrugada_anterior = terminou_no_dia_seguinte
            curr += timedelta(days=1)

        return dias_apurados

    @staticmethod
    def formatar_minutos_para_hhmm(minutos: int) -> str:
        """Formata minutos inteiros para string no padrão [±]HH:MM."""
        sinal = "-" if minutos < 0 else ""
        min_abs = abs(minutos)
        horas = min_abs // 60
        mins = min_abs % 60
        return f"{sinal}{horas:02d}:{mins:02d}"
