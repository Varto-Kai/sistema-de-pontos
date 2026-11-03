# Plano de Implementação Técnico (SDD): Tangerino Core

**Branch**: `001-tangerino-core-rep-p`  
**Referência de Especificação**: `.specify/spec.md`  
**Padrão Arquitetural**: Modular Monolith com Seam Testável Desacoplado

---

## 1. Arquitetura do Sistema e Seams de Teste (Highest Seam Design)

Seguindo o princípio de *Highest Seam Possible* de Matt Pocock, o sistema é dividido em três camadas desacopladas:

```
[ Camada Web / REST API ] (FastAPI)
         │
         ▼
[ Camada de Regras e Seams Puros ]
   ├── Portaria671AFD: Encadeamento Criptográfico SHA-256 (Determinístico)
   └── CalculationEngine: Motor de Apuração CLT Art. 58/73 (Sem I/O)
         │
         ▼
[ Camada de Persistência ] (SQLite / SQLite3 Conexão Segura)
```

### Seam 1: `CalculationEngine.apurar_dia(colaborador, data_str, marcacoes_dia, ajustes_dia)`
- **Propósito:** Módulo puro e sem dependência de banco de dados para cálculo de tolerâncias da CLT (Art. 58), horas extras (50% e 100%), adicional noturno com conversão da hora ficta (52m30s) e compensação de banco de horas.
- **Entrada:** Dicionários com regras da escala, lista de marcações ISO e lista de ajustes.
- **Saída:** Dicionário estruturado com minutos trabalhados, extras, noturnas e ocorrências.

### Seam 2: `Portaria671AFD.calcular_hash_registro_tipo_7(...)`
- **Propósito:** Cálculo do hash encadeado SHA-256 do Registro Tipo 7.
- **Entrada:** NSR, DataHoraMarcacao, CPF, DataHoraGravacao, TipoColetor, Conexao, HashAnterior.
- **Saída:** String hexadecimal de 64 caracteres garantindo não-repúdio.

---

## 2. Contratos de API REST

| Método | Endpoint | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/ponto/registrar` | Registra a batida de ponto com GPS, foto e hash SHA-256. |
| `GET` | `/api/marcacoes` | Retorna o extrato de marcações brutas ordenado por NSR. |
| `GET` | `/api/tratamento/{colaborador_id}/{mes_ano}` | Retorna a apuração completa da competência mensal. |
| `POST` | `/api/ajustes` | Registra ajuste do gestor (inclusão, abono de atestado ou desconsideração). |
| `POST` | `/api/espelho/assinar` | Registra a assinatura digital do colaborador no espelho. |
| `GET` | `/api/export/afd` | Gera e faz o download do arquivo texto AFD oficial (Portaria 671). |
| `GET` | `/api/export/folha/{mes_ano}` | Exporta o lote de rubricas consolidadas para integração de folha. |

---

## 3. Esquema de Dados (Data Schema)

1. **`empresas`**: Dados cadastrais da empresa empregadora, CNPJ, localização da sede e raio de geofencing em metros.
2. **`colaboradores`**: Vínculo empregatício, CPF, matrícula, tipo de escala (`5x2`, `6x1`, `12x36`), jornada diária em minutos e saldo do banco de horas.
3. **`marcacoes`**: Registros imutáveis com `nsr`, `cpf`, timestamps ISO-8601, `tipo_coletor` (`01` a `05`), `indicador_conexao` (`0` ou `1`), coordenadas GPS, hash SHA-256 e `hash_anterior`.
4. **`ajustes`**: Ocorrências tratadas pelo gestor com justificativa, motivo legal (Art. 473 CLT / CID), identificador de quem aprovou e data/hora.
5. **`espelho_mensal`**: Consolidação mensal fechada com flag e carimbo de data/hora da assinatura digital.
