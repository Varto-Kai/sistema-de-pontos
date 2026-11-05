# ADR 003: Clean Architecture Concêntrica com DIP via `typing.Protocol` e Exceções de Domínio

**Status:** accepted  
**Data:** 2026-11-05

Os casos de uso (`backend/domains/`) estavam acoplados diretamente ao `fastapi.HTTPException` e à conexão concreta de banco (`get_connection()`), impedindo testes de unidade puros em memória e violando a Regra da Dependência. Decidimos isolar as camadas internas (**Entities** e **Use Cases**) de qualquer biblioteca web ou de banco de dados usando **Inversão de Dependência (DIP)** baseada em `typing.Protocol` (Ports estruturais) injetadas pelos **Interface Adapters** (`backend/repositories/` e `backend/routers/`), enquanto erros de negócio são sinalizados exclusivamente por exceções puras (`backend/core/exceptions.py`) traduzidas por um handler global no FastAPI. Mantivemos intocados os motores puros já consolidados (`CalculationEngine`, `SecurityEngine` e `Portaria671AFD`), evitando wrappers pass-through desnecessários.

