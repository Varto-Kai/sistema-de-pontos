# Checklist de Requisitos: Limite de 4 Pontos & Tolerância de 5 Minutos

> **Feature ID:** `004-limite-4-pontos-tolerancia-5min`  
> **Status:** Etapa 2 (Especificação) & Etapa 3 (Clarificação Concluída)

---

## 1. Verificação de Requisitos Funcionais

- [x] `RF-001`: Mapeamento sequencial determinístico (1ª=Entrada, 2ª=Almoço Ida, 3ª=Almoço Volta, 4ª=Saída).
- [x] `RF-002`: Cálculo de desvio com janela de tolerância de ±5 minutos.
- [x] `RF-003`: Exibição de aviso e campo de justificativa obrigatória quando desvio > 5 min.
- [x] `RF-004`: Geração de pendência na tabela `ajustes` alimentando o Bloco 1 do Gestor.
- [x] `RF-005`: Bloqueio estrito no frontend e backend para a 5ª batida diária.
- [x] `RF-006`: Metadados de status de jornada diária (batidas realizadas, próxima esperada).

---

## 2. Casos de Borda e Segurança

- [x] `EC-001`: Rejeição HTTP 400 da 5ª batida no backend.
- [x] `EC-002`: Rejeição HTTP 422 de batida divergente sem justificativa preenchida.
- [x] `EC-003`: Reinicialização correta da contagem a cada virada de dia (00:00).
