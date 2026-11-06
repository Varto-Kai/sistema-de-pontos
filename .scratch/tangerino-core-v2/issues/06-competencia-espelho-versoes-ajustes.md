# 06: Ciclo de Vida da Competência Mensal, Versões do Espelho e Ajustes do Gestor

**What to build:**
Gerenciamento de competências mensais (aberta, em fechamento, fechada), assinatura eletrônica do espelho de ponto pelo colaborador e controle de versões imutáveis para reabertura de competência. Suporte ao fluxo completo de ajustes: o colaborador pode solicitar inclusão de batida, desconsideração de marcação ou abono com justificativa obrigatória e anexo; o gestor pode aprovar ou rejeitar; qualquer tentativa de ajuste em competência fechada é bloqueada a menos que ocorra uma reabertura formal gerando uma nova versão do espelho (preservando o histórico anterior).

**Blocked by:** 05: Verificação de Integridade Criptográfica e Geração Fiscal de AFD e AEJ

**Status:** resolved

- [x] Tabela e controle de versões de espelhos e competências (`competencias` ou versão em `espelho_mensal`). A reabertura de uma competência fecha a versão atual e incrementa a versão (ex: v1 -> v2), mantendo o histórico inalterado.
- [x] Assinatura eletrônica do espelho pelo colaborador com data/hora, identificação, IP e hash SHA-256 do conteúdo do espelho no momento da assinatura.
- [x] Solicitação de ajuste pelo colaborador com justificativa obrigatória e anexo opcional, gravando estado `PENDENTE`.
- [x] Endpoints de decisão do gestor (`/api/ajustes/{id}/aprovar`, `/api/ajustes/{id}/rejeitar`), registrando autor, carimbo de data/hora e motivo.
- [x] Bloqueio de ajustes em competências no estado `FECHADO` sem processo de reabertura prévio.
- [x] Testes cobrindo fluxo de solicitação, aprovação de ajuste, fechamento de competência, assinatura e reabertura com versionamento.

