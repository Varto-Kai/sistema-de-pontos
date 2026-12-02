# Plano Técnico de Implementação: Limite de 4 Batidas & Tolerância de 5 Minutos

> **Feature ID:** `004-limite-4-pontos-tolerancia-5min`  
> **Status:** Etapa 4 do Ciclo SDD (Plano Técnico)  
> **Arquitetura Base:** Monólito Modular (ADR-002)

---

## 1. Fluxo de Dados e Sequência de Validação

```mermaid
sequenceDiagram
    autonumber
    actor C as Colaborador
    participant UI as Frontend (Bater Ponto)
    participant API as FastAPI Router (/api/ponto)
    participant DB as SQLite / PostgreSQL
    participant G as Bloco 1 Gestor (Pendências)

    C->>UI: Acessa aba 'Bater Ponto'
    UI->>API: GET /api/ponto/status-dia/{colaborador_id}
    API->>DB: Contar batidas válidas hoje
    API-->>UI: Retorna qtd_hoje (0 a 4) e próxima batida esperada

    alt qtd_hoje >= 4
        UI->>C: Desabilita botão com selo "Jornada Concluída (4/4)"
    else qtd_hoje < 4
        UI->>UI: Calcula desvio em relação ao horário previsto
        alt Desvio > 5 minutos
            UI->>C: Exibe Alerta Amarelo e exige campo de Justificativa
        else Desvio <= 5 minutos
            UI->>C: Libera botão de confirmação direta
        end
        C->>UI: Clica em 'Confirmar Registro de Ponto'
        UI->>API: POST /api/ponto/registrar {..., justificativa}
        API->>DB: Validar qtd < 4 e se desvio > 5 exige justificativa
        API->>DB: Gravar Registro Tipo 7 com NSR e SHA-256 encadeado
        opt Desvio > 5 minutos
            API->>DB: INSERT INTO ajustes (status='PENDENTE', tipo='INCLUSAO_PONTO', marcacao_id)
            API-->>G: Disponibiliza no Bloco 1 do Gestor para Aprovação
        end
        API-->>UI: Retorna comprovante emitido com sucesso
    end
```

---

## 2. Modificações de Backend

### 2.1. Model `RegistroPontoRequest` em `backend/main.py`
```python
class RegistroPontoRequest(BaseModel):
    colaborador_id: Optional[int] = None
    tipo_coletor: str = "02"
    indicador_conexao: str = "0"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    precisao_gps: Optional[float] = 10.0
    foto_base64: Optional[str] = None
    data_hora_custom: Optional[str] = None
    justificativa: Optional[str] = None # Novo: Justificativa quando desvio > 5 min
```

### 2.2. Lógica de Validação no `POST /api/ponto/registrar`
1. Obter a data corrente (servidor autoritativo): `data_hoje = dt_marcacao[:10]`.
2. Contar marcações válidas (`desconsiderada = 0`) para o colaborador hoje.
3. Se `qtd >= 4`: lançar `HTTPException(400, "Limite diário de 4 batidas atingido.")`.
4. Mapear índice da batida (`0` a `3`) com os campos do colaborador:
   - 0: `horario_entrada` (default "08:00")
   - 1: `horario_saida_intervalo` (default "12:00")
   - 2: `horario_retorno_intervalo` (default "14:00")
   - 3: `horario_saida` (default "18:00")
5. Calcular desvio absoluto $\Delta = |\text{hora\_batida} - \text{hora\_prevista}|$ em minutos.
6. Se $\Delta > 5$:
   - Se `req.justificativa` vazia: lançar `HTTPException(422, "Justificativa obrigatória para desvios superiores a 5 minutos.")`.
   - Ao gravar a batida, criar automaticamente pendência em `ajustes`:
     `status = 'PENDENTE'`, `tipo_ajuste = 'INCLUSAO_PONTO'`, `justificativa = req.justificativa`.

### 2.3. Endpoint `GET /api/ponto/status-dia/{colaborador_id}`
Retorna estado em tempo real:
```json
{
  "colaborador_id": 1,
  "data": "2026-11-03",
  "batidas_realizadas": 2,
  "limite_atingido": false,
  "proxima_batida": {
    "ordem": 3,
    "etapa": "Retorno do Intervalo",
    "horario_previsto": "14:00"
  },
  "historico_hoje": ["07:58", "12:02"]
}
```

---

## 3. Modificações de Frontend

### 3.1. Em `frontend/index.html` (Aba `aba-registro`):
- Indicador visual das 4 etapas diárias:
  - `[1. Entrada]` `[2. Saída Intervalo]` `[3. Retorno Intervalo]` `[4. Saída Final]` com status visual dinâmico.
- Bloco `#card-justificativa-ponto`:
  - Exibido automaticamente quando o horário divergir mais de 5 minutos do previsto para a etapa atual.
  - Textarea obrigatório: *"Informe o motivo da divergência (ex: atendimento externo, trânsito, compensação de horas)"*.
- Botão `#btn-confirmar-ponto`:
  - Se 4 batidas já efetuadas: Desabilitado com texto *"Jornada Diária Concluída (4/4)"*.

---

## 4. Estratégia de Testes Automatizados

Criar `tests/test_ponto_limite_tolerancia.py` cobrindo:
1. Sequenciamento determinístico das 4 batidas com desvio $\le 5$ min (registra direto sem pendência).
2. Registro com desvio $> 5$ min sem justificativa (rejeita com HTTP 422).
3. Registro com desvio $> 5$ min com justificativa (grava ponto e cria pendência no Bloco 1 do Gestor com HTTP 200).
4. Tentativa de 5ª batida no mesmo dia (rejeita com HTTP 400).
