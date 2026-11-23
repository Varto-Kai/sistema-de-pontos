# Unificação do Acesso ao Banco e Gravação Prioritária da Batida de Ponto

* **Autor:** Varto-Kai
* **Status:** Em implementação (Issue #139)
* **Data:** 2026-11-23

---

## Visão Geral

Este documento define o desenho para reorganizar a forma como o sistema Kairós conversa com o banco de dados e para blindar a função principal do produto: **garantir que o trabalhador registre o seu ponto em plena conformidade com a lei (Portaria MTP nº 671/2021)**.

A mudança será entregue em **três etapas independentes**: (1) criar uma base única de acesso ao banco para o sistema, scripts locais e testes; (2) retirar comandos de banco de dentro das regras de negócio, concentrando a organização de filas somente na camada de banco; e (3) priorizar a gravação do registro oficial na batida de ponto, com atualização isolada das telas de consulta, retomada automática em caso de falha ou queda e registro seguro de erros fora do banco.

## O Problema

Hoje o sistema enfrenta três riscos operacionais ligados à forma como grava e lê dados:

1. **Acessos ao banco espalhados e inconsistentes:** mais de cem pontos do código abrem e fecham conexões por conta própria. O controle central que já existe hoje ignora erros em silêncio ao desfazer uma operação, e o gravador do histórico oficial chega a confirmar dados antes da hora mesmo usando uma conexão compartilhada.
2. **Comandos de banco misturados às regras de negócio:** partes sensíveis do sistema (como gerar a numeração sequencial obrigatória do ponto — NSR — e impedir que o último administrador seja desativado) hoje chamam comandos internos de banco diretamente de dentro das regras de negócio, o que dificulta a manutenção e cria diferenças perigosas entre o banco usado nos testes locais e o banco de produção.
3. **Risco à batida de ponto em falhas de telas auxiliares:** hoje não há separação segura entre gravar o registro oficial (que vale para a lei) e atualizar as tabelas usadas nas telas de consulta. Se uma tabela auxiliar falhar ou travar, existe o risco de cancelar a batida do trabalhador — ou de deixar o histórico oficial e o espelho de ponto desencontrados sem recuperação automática e sem um relatório de erro confiável.

## Objetivos

* **Proteção máxima à batida de ponto (Portaria 671/2021):** gravar e confirmar primeiro o registro oficial do ponto, sem nunca cancelar a batida por erro em tabelas auxiliares de consulta, mantendo a coleta 100% livre e irrestrita.
* **Ponto visível na hora e recuperável após quedas:** tentar atualizar as tabelas de consulta imediatamente após confirmar o registro oficial (de forma isolada) e garantir retomada automática a partir do próprio banco caso essa segunda parte falhe ou o servidor reinicie.
* **Tratamento claro de falhas na gravação oficial:** se a gravação oficial realmente falhar, mostrar ao trabalhador `"Algo deu errado. Tente novamente."` junto com um código curto de referência e salvar um relatório interno fora do banco (sem dados sensíveis, respeitando a LGPD), sem risco de duplicar o ponto na nova tentativa.
* **Base única de acesso ao banco:** substituir os acessos avulsos nos repositórios, scripts locais e testes por um controle central único, funcionando localmente sem precisar instalar banco externo e validado no banco de produção antes de publicar.
* **Regras de negócio limpas:** retirar comandos de controle de banco das regras de negócio e manter travas separadas na camada de banco para a fila do ponto (NSR) e para a proteção do último administrador.
* **Entrega segura em 3 etapas:** separar organização interna (Etapa 1), limpeza das regras de negócio (Etapa 2) e novo fluxo prioritário da batida de ponto (Etapa 3) para validar cada passo de forma isolada.
