# 03: Motor de Apuração CLT v2: Tolerância Estrita (Art. 58), Prorrogação Noturna (Súmula 60) e Meia-Noite

**What to build:**
Refatoração de `CalculationEngine` para conformidade estrita com o Art. 58, § 1º da CLT, Súmula 366 do TST, Súmula 60 do TST e regras de jornada contínua que cruzam a meia-noite. O motor deve aplicar a tolerância legal de até 5 minutos por marcação e até 10 minutos diários somados em módulo. Quando qualquer limite for superado, o desvio deve ser computado integralmente. Para trabalho noturno integral (22:00 às 05:00) prorrogado após as 05:00, o adicional noturno deve incidir sobre as horas prorrogadas. Jornadas iniciadas em um dia e finalizadas no dia seguinte devem ser integralmente computadas no dia de início.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Tolerância CLT Art. 58 e Súmula 366 TST: cálculo dos desvios de cada batida contra o horário contratual. Se cada batida tiver desvio $\le 5$ min e a soma em módulo dos desvios no dia for $\le 10$ min, apura a jornada contratual exata (0 minutos de extra e 0 de atraso).
- [x] Cômputo integral do desvio: se uma marcação tiver desvio $> 5$ min OU a soma em módulo dos desvios no dia ultrapassar 10 min, todo o tempo excedido é computado integralmente (como extra ou como atraso), sem dedução da tolerância.
- [x] Trabalho noturno com hora ficta (fator 60 / 52,5) apurado no período urbano (22:00 às 05:00).
- [x] Prorrogação da jornada noturna (Súmula 60, II do TST): se o colaborador cumpriu a jornada noturna integral (22h às 05h) e continuou trabalhando após as 05:00, o adicional noturno é estendido às horas prorrogadas. Suporte a parâmetro para hora ficta na prorrogação se exigido por CCT/jurídico.
- [x] Jornada que cruza a meia-noite: apuração consolidada vinculada à data do início da jornada (`agrupar_marcacoes_por_jornada` e `apurar_periodo`), sem gerar falta indevida no dia seguinte.
- [x] Testes unitários cobrindo todos os cenários da especificação (Cenários 3.1, 3.2, 3.3, 3.4, 3.5 e 3.8) em `tests/test_ticket_03_calculation_engine_v2.py`.

### Implementação Concluída
1. **Tolerância e Desvios:** Implementado `obter_horarios_previstos` e comparação individual de batidas vs escala prevista com dedução de intervalo pré-assinalado (Art. 74 § 2º CLT).
2. **Cômputo Integral:** Se qualquer batida tiver desvio $> 5$ min ou a soma em módulo $> 10$ min, cômputo integral de atrasos ou horas extras.
3. **Limite diário de HE (Art. 59 CLT):** Geração de ocorrência quando horas extras diárias excederem 120 minutos (2 horas).
4. **Trabalho Noturno e Súmula 60:** Hora ficta (60 / 52,5) no período 22h às 05h e prorrogação automática após as 05h para jornadas noturnas cumpridas integralmente.
5. **Transição de Meia-Noite:** Métodos `agrupar_marcacoes_por_jornada` e `apurar_periodo` consolidando a jornada na data de início e sinalizando repouso pós-noturno no dia seguinte para evitar faltas indevidas.
6. **Integração no Espelho Mensal:** Atualizado endpoint `/api/ponto/espelho-mensal/{colab_id}` em `backend/main.py` para utilizar o agrupamento por jornada.
