# Tarefas de Implementação e Rastreabilidade (SDD)

**Branch**: `001-tangerino-core-rep-p`  
**Referência de Especificação**: `.specify/spec.md`  
**Referência de Plano**: `.specify/plan.md`

---

## Fase 1: Fundação, Domínio e Criptografia (Portaria 671)
- [x] **TASK-01**: Implementar `backend/database.py` com tabelas SQLite estruturadas (`empresas`, `colaboradores`, `marcacoes`, `ajustes`, `espelho_mensal`).
- [x] **TASK-02**: Implementar `backend/portaria671.py` com o algoritmo oficial de cálculo de Hash SHA-256 encadeado e formatação posicional de linhas Tipo 1, Tipo 7 e Tipo 9.
- [x] **TASK-03**: Escrever testes de unidade determinísticos para a imutabilidade do encadeamento criptográfico.

## Fase 2: Motor de Tratamento (CLT & PTRP)
- [x] **TASK-04**: Implementar `backend/calculation_engine.py` com suporte à tolerância legal da CLT Art. 58 (±10 min diários).
- [x] **TASK-05**: Implementar cálculo de adicional noturno com hora ficta (52m30s) e fator 1.142857 conforme CLT Art. 73.
- [x] **TASK-06**: Implementar segregação de Horas Extras a 50% e 100% (domingos/DSR) e motor de compensação em banco de horas.
- [x] **TASK-07**: Implementar fluxo de ajustes com abono por atestado médico (Art. 473 CLT) e batidas manuais.

## Fase 3: Endpoints REST & Serviços de Integração
- [x] **TASK-08**: Desenvolver endpoints FastAPI em `backend/main.py`:
  - `POST /api/ponto/registrar` com suporte a geofencing e fotos.
  - `GET /api/tratamento/{colaborador_id}/{mes_ano}` com apuração diária e mensal.
  - `POST /api/ajustes` para gestão de inconsistências.
  - `GET /api/export/afd` para entrega do AFD oficial formatado.
  - `GET /api/export/folha/{mes_ano}` com lote de rubricas para folha de pagamento.

## Fase 4: Interface do Usuário (Frontend Multicanal)
- [x] **TASK-09**: Construir `frontend/index.html` e `frontend/app.js` com design em TailwindCSS e as 3 abas operacionais (Registro, Tratamento, Fechamento).
- [x] **TASK-10**: Integrar captura de GPS real e simulação de geocerca (Sede vs Home Office).
- [x] **TASK-11**: Integrar captura de foto / biometria e emissão imediata do Comprovante do Trabalhador.
- [x] **TASK-12**: Implementar visualização do espelho formal e botão de assinatura eletrônica do empregado.

## Fase 5: Dados de Teste & Execução Local
- [x] **TASK-13**: Implementar gerador de dados sintéticos `backend/seed_data.py` cobrindo cenários de horas extras, atrasos, turnos noturnos e atestados médicos.
- [x] **TASK-14**: Criar scripts de execução com 1 clique `run.py` e `run.bat`.
