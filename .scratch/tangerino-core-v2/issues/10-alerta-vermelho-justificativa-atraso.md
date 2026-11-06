# TASK-049: Alerta em Vermelho e Pop-up de Justificativa Obrigatória para Marcação em Atraso

Status: resolved
GitHub Issue: #51

## Descrição
Ao marcar ponto fora do horário estipulado (ex: 08:00 com tolerância de 5 min da CLT), o sistema não exibia o aviso de justificativa obrigatória nem o pop-up correspondente, registrando o ponto diretamente sem solicitar justificativa.

Conforme a especificação do usuário e SDD (`specs/004-limite-4-pontos-tolerancia-5min/spec.md`):
- O sistema exibe um aviso em vermelho dizendo:
  `"marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior"`
- O sistema exibe tela / pop-up / modal de justificativa obrigatória (`#modal-justificativa-atraso`) ao tentar bater ponto fora do horário previsto (+ 5 min de tolerância).
- A justificativa preenchida é salva na marcação e encaminhada como pendência para o Bloco 1 do Gestor imediato (`ajustes` com status `PENDENTE`).
- Batidas fora da tolerância sem justificativa são validadas com HTTP 422 Unprocessable Entity e bloqueadas no frontend.

## Critérios de Aceite Validados
1. O endpoint `/api/ponto/status-dia/{colaborador_id}` calcula `desvio_minutos: int` e `aviso_atraso` com base na tolerância de 5 minutos do horário previsto (08:00).
2. Na interface, ao detectar desvio > 5 min, é exibido em vermelho o card e aviso:
   `"marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior"`
3. É exibido o pop-up modal de justificativa obrigatória (`#modal-justificativa-atraso`) impedindo a submissão até que o colaborador informe a justificativa.
4. O backend valida a presença da justificativa para batidas com desvio superior a 5 minutos (`HTTP 422`).
5. Ao registrar com justificativa, um registro é criado na tabela `ajustes` com status `PENDENTE` vinculado à marcação.
6. A suíte completa com 78 testes automatizados (unitários, integração e Playwright E2E) foi executada com 100% de sucesso.
