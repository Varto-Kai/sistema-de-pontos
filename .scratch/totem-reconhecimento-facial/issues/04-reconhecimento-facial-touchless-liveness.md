# 04: Reconhecimento Facial Touchless Server-Side com Liveness

**What to build:**
Adiciona o fluxo biométrico 100% *touchless* na rota `/totem`. A tela exibe um visor oval animado para enquadramento do rosto do colaborador com detecção local de presença. Ao centralizar o rosto e confirmar vivacidade (*liveness passivo*), o tablet envia o frame para o endpoint `POST /api/totem/reconhecer-e-registrar`. O backend extrai o embedding facial e calcula a distância cosseno contra a base de colaboradores ativos da organização. Se houver match com similaridade $\ge 85\%$, a Marcação é registrada automaticamente com coletor `"05"`, aciona confirmação visual de 3 segundos, aplica um cooldown de 60 segundos para aquele colaborador e reseta para a próxima pessoa. Se o matching falhar, orienta visualmente o botão de fallback por PIN.

**Blocked by:** 01 (Cadastramento Biométrico e PIN), 02 (Gestão da Frota de Totens e Pareamento) e 03 (Coleta por PIN no Totem)

**Status:** ready-for-agent

- [ ] Endpoint `POST /api/totem/reconhecer-e-registrar` autenticado por `X-Totem-Token`, realizando extração vetorial, busca por similaridade cosseno na base ativa da empresa e gravação com score de reconhecimento
- [ ] Regra de mobilidade interfiliais no backend: busca na base corporativa geral
- [ ] Visor oval da câmera no frontend com guia visual animado (cinza aguardando -> ciano identificando -> verde confirmado -> vermelho fallback)
- [ ] Liveness passivo no frontend e isolamento do maior bounding box centralizado (ignorando pessoas atrás na fila)
- [ ] Cooldown anti-duplicidade de 60 segundos por colaborador na interface do totem
- [ ] Transição suave para o fallback por PIN em caso de duas tentativas sem match biométrico
- [ ] Testes automatizados cobrindo reconhecimento com sucesso, score mínimo, rejeição de spoofing e cooldown
