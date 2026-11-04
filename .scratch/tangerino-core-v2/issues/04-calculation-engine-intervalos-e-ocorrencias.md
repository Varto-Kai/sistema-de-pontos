# 04: Motor de Ocorrências CLT: Intervalos Intrajornada, Interjornada de 11h e Limite de Horas Extras

**What to build:**
Expansão do motor de apuração e ocorrências (`CalculationEngine`) para identificar violações das pausas obrigatórias da CLT e excesso de sobrejornada. O motor deve detectar intervalo intrajornada suprimido em jornadas superiores a 6 horas (Art. 71, § 4º da CLT), calculando o tempo suprimido com acréscimo legal de 50%, detectar descanso interjornada inferior a 11 horas consecutivas entre duas jornadas sucessivas (Art. 66 da CLT) com a diferença apurada, e emitir ocorrência quando as horas extras do dia ultrapassarem 2 horas diárias (Art. 59 da CLT).

**Blocked by:** 03: Motor de Apuração CLT v2: Tolerância Estrita (Art. 58), Prorrogação Noturna (Súmula 60) e Meia-Noite

**Status:** resolved

- [x] Detecção de intervalo intrajornada insuficiente: quando a jornada cumprida for $> 6$ horas e o intervalo for inferior a 1 hora (ou 15 min para jornadas entre 4h e 6h), gerar a ocorrência `INTERVALO_INSUFICIENTE` apontando os minutos suprimidos.
- [x] Apuração indenizatória do intervalo suprimido com adicional de 50% conforme Art. 71, § 4º da CLT.
- [x] Detecção de descanso interjornada inferior a 11 horas entre a última saída de um dia e a primeira entrada do dia seguinte, gerando ocorrência `INTERJORNADA_INFERIOR_11H` com a quantidade de minutos faltantes.
- [x] Ocorrência de excesso de sobrejornada quando o total de horas extras diárias exceder 120 minutos (2 horas), conforme Art. 59 da CLT (`EXCESSO_HORAS_EXTRAS`).
- [x] Testes unitários validando os cenários 3.6 e 3.7 da especificação e o cômputo das rubricas e ocorrências.

