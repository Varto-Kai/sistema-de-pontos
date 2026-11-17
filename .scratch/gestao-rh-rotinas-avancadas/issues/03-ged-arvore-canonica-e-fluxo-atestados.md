# 03: TASK-125 - Árvore Canônica no GED & Fluxo Unificado de Auditoria de Atestados

**GitHub:** #128

**What to build:**
Padronizar a organização documental no GED de forma canônica por Unidade > Setor > Colaborador > Subpastas fixas, eliminando pastas arbitrárias. Unificar o upload em "Meus Documentos": ao escolher "Atestado Médico", abrir o formulário do PTRP e despachar para `POST /api/atestados` com status `PENDENTE`, garantindo que faltas jamais sejam abonadas automaticamente sem a homologação formal exclusiva do DP/RH sob sigilo LGPD Art. 11.

**Blocked by:** 01 (TASK-123)

**Status:** ready-for-agent

- [ ] DDL em `backend/database.py` adicionando `status_auditoria` em `documentos_prontuario`.
- [ ] Projeção de árvore canônica `GET /api/documentos/arvore` e bloqueio de criação arbitrária de pastas em `backend/domains/documentos.py`.
- [ ] Restrição estrita de homologação médica para o papel `admin` / `rh` e mascaramento de CID e anexo clínico para supervisores em `backend/domains/atestados.py`.
- [ ] Modal unificado dinâmico em `MeusDocumentosPage.tsx` e visualizador de árvore estruturada em `ProntuarioDigitalPage.tsx`.
- [ ] Testes automatizados em `tests/test_ged_arvore_e_atestados.py`.
