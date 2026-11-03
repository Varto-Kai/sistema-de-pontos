# Checklist de Requisitos: Feature 005 - Tela de Bater Ponto Minimalista

- [x] **CH-001 (Minimalismo da Tela):** Tela de bater ponto restrita estritamente aos 5 elementos: Login, Senha, Data, Relógio em Tempo Real e Botão "Registrar".
- [x] **CH-002 (Ocultação de Comprovantes):** Proibido exibir comprovantes de registro na tela de bater ponto.
- [x] **CH-003 (Ocultação de Marcações Recentes):** Proibido exibir listas ou tabelas de marcações brutas recentes na tela de bater ponto.
- [x] **CH-004 (Confirmação de Senha):** Validação de senha no momento do registro de ponto via backend para autenticidade e não-repúdio.
- [x] **CH-005 (Bloqueio Universal de Acesso Cruzado):** Backend rejeita qualquer tentativa de bater ponto para outro colaborador (`colaborador_id != user["colaborador_id"]`) com HTTP 403 Forbidden.
- [x] **CH-006 (Integração com Tolerância de 5 Minutos):** Integração mantida com a Feature 004 (limite de 4 batidas e justificativa para desvio > 5 min).
