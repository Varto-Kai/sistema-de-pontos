# 01: Resolução Dinâmica de Endpoint e Modal de Manutenção com Gesto Administrativo (GitHub #134)

**What to build:** Permitir que o aplicativo do Totem resolva dinamicamente a URL base do backend (`apiUrl` persistida no storage local), apresente uma tela de configuração de servidor caso não esteja definida no primeiro boot, e disponibilize uma modal de manutenção administrativa (ajuste de IP, status de rede, teste de conexão, forçar sync offline) acionada por 5 toques rápidos no canto superior direito + PIN de administrador.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Utilitário canônico de resolução de endpoint (`getApiBaseUrl`, `setApiBaseUrl`) integrado ao cliente HTTP do Totem
- [ ] Tela/modal de setup inicial de endpoint caso o app esteja rodando em contexto nativo/Android sem endpoint configurado
- [ ] Gesto administrativo de 5 toques no canto superior direito com desafio de PIN de admin para abrir o painel de manutenção
- [ ] Testes unitários ou de integração validando a resolução de endpoint e comportamento do gesto/manutenção
