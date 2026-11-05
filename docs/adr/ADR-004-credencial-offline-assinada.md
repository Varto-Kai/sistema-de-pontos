# ADR 004: Credencial Offline Assinada (HMAC-SHA256) e Mitigação de Senha em Claro no Navegador

**Status:** accepted  
**Data:** 2026-11-05

## Contexto & Problema
A Portaria MTP nº 671/2021 e a especificação da Feature 005 exigem confirmação inequívoca de presença (não-repúdio) para o registro de jornada eletrônica. Na implementação inicial da sincronização offline (`/api/ponto/sincronizar`), cada batida enfileirada no navegador (`localStorage`) carregava o campo `senha` em texto claro para que o backend pudesse validar `SecurityEngine.verify_password` no momento do reenvio em lote. Essa abordagem expunha a credencial do usuário caso o dispositivo fosse inspecionado via DevTools ou sofresse ataques de scripts locais, além de causar falhas cruzadas caso outro colaborador utilizasse o mesmo navegador após logout.

## Decisão Arquitetural
Adotamos o padrão de **Credencial Offline Assinada com Derivação de Segredo Inviolável (HMAC-SHA256)**:
1. **Fase Online (Provisionamento Seguro):** Durante a sessão autenticada, o cliente solicita `POST /api/ponto/credencial-offline` informando sua senha e `device_id`. O backend valida a senha, revoga credenciais prévias do mesmo dispositivo e emite um registro em `credenciais_offline` com validade de 72 horas.
2. **Derivação Determinística Sem Armazenar o Segredo Puro no Backend:** O segredo compartilhado de assinatura é calculado pelo backend via `HMAC(SECRET_KEY, "offline:{credencial_id}:{colaborador_id}:{device_id}")`. O banco armazena apenas metadados de ciclo de vida (id, colaborador_id, device_id, expira_em, revogada).
3. **Cifragem Local no Cliente (WebCrypto):** O frontend deriva uma chave de criptografia a partir da senha informada pelo usuário via PBKDF2 (SHA-256, 310.000 iterações) e cifra o segredo recebido com AES-GCM (256 bits). A senha nunca é gravada em disco ou `localStorage`.
4. **Fase Offline (Assinatura Local):** Ao bater ponto offline, o usuário digita a senha. O frontend tenta decifrar o segredo local com AES-GCM. Se a senha estiver errada, a decifragem falha imediatamente (feedback local de senha incorreta). Se correta, o frontend assina a mensagem canônica da batida via HMAC-SHA256. A fila offline armazena apenas a batida, o `credencial_offline_id` e a `assinatura_offline`.
5. **Fase de Sincronização (Backend):** O endpoint `/api/ponto/sincronizar` verifica se a batida possui `credencial_offline_id` e `assinatura_offline`. O backend localiza a credencial válida, recalcula o segredo determinístico e valida o HMAC com `compare_digest` em tempo constante.
6. **Retrocompatibilidade Controlada:** Para assegurar que suítes de testes existentes continuem íntegras sem quebras destrutivas, o backend aceita alternativamente o campo legado `senha`, mas o frontend novo emite estritamente batidas assinadas.

## Consequências & Mitigações
- **Segurança em Repouso:** Nenhuma senha trafega ou permanece gravada em `localStorage`.
- **Não-Repúdio Garantido:** Cada batida offline é criptograficamente vinculada ao colaborador, ao dispositivo autorizado e aos dados da marcação (horário, marcador monotônico e idempotência).
- **Isolamento de Sessão:** A fila de batidas é particionada por colaborador (`kairos_offline_queue:v2:{colaborador_id}`), impedindo sincronização cruzada após troca de usuário.

