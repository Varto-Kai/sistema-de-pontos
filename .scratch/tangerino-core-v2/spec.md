# Especificação Tangerino Core v2

Esta funcionalidade implementa a especificação completa localizada em:
- [`.specify/spec.md`](../../.specify/spec.md)

Os tickets de implementação estão na pasta `issues/`.

### Status Geral da Implementação: 100% CONCLUÍDO (53/53 testes aprovados)

- [x] **01-atomic-nsr-idempotency-rep-p**: NSR atômico, idempotência e adequação ao REP-P (Art. 79 Portaria 671)
- [x] **02-offline-sync-monotonic-clock-drift**: Sincronização offline, marcador monotônico e detecção de clock drift > 5 min
- [x] **03-calculation-engine-clt-tolerance-sumula-60**: Tolerância legal estrita CLT Art. 58 e Súmula 366 TST em módulo, cômputo integral, prorrogação Súmula 60 TST e meia-noite
- [x] **04-calculation-engine-intervalos-e-ocorrencias**: Intervalo intrajornada suprimido com acréscimo de 50%, descanso interjornada < 11h e limite de 2h extras diárias
- [x] **05-integrity-verifier-afd-aej**: Verificação de integridade da cadeia de NSR e SHA-256, geração de AFD (Anexo V) e AEJ (Anexo VI)
- [x] **06-competencia-espelho-versoes-ajustes**: Fechamento/reabertura formal de competência, versionamento imutável de espelhos, assinatura digital e fluxo formal de ajustes
- [x] **07-antifraud-telemetry-isencao-clt-lgpd**: Antifraude passivo (mock location, novo dispositivo), isenção Art. 62 da CLT e trilha LGPD para dados de saúde/fiscais
- [x] **08-payroll-export-rubricas**: Exportação consolidada para folha de pagamento, parametrização de rubricas da empresa e bloqueio de competência aberta
