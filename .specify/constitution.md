# Constituição do Sistema de Ponto Eletrônico (Tangerino Core)
<!-- Baseado no github.com/github/spec-kit e mattpocock/skills -->

## Princípios Fundamentais (Invioláveis)

### I. Primazia da Especificação (Spec-Driven Development)
O código nunca é a fonte primária da verdade: a especificação (`spec.md`) e os planos de implementação (`plan.md`) definem a verdade de negócio. Qualquer refatoração, alteração de regra de apuração ou novo endpoint deve nascer de uma atualização explícita na especificação.

### II. Rigor Legal e Conformidade Normativa (Portaria MTP nº 671/2021)
O software opera obrigatoriamente sob as definições de **REP-P** (Registrador Eletrônico de Ponto por Programa) e **PTRP** (Programa de Tratamento de Registro de Ponto):
1. **Imutabilidade e Não-Repúdio:** Nenhuma marcação bruta pode ser alterada ou apagada após o registro. Ajustes são entidades separadas que referenciam ou complementam os registros originais.
2. **Encadeamento Criptográfico SHA-256:** Cada Registro do Tipo 7 no AFD deve conter o hash SHA-256 calculado sobre a cadeia de dados do próprio registro somada ao hash do registro anterior (blockchain-like).
3. **Padrão Oficial de Fiscalização:** Exportação nativa e irrestrita do Arquivo Fonte de Dados (**AFD**) e Arquivo Eletrônico de Jornada (**AEJ**).

### III. Tolerância e Cálculos Trabalhistas Estritos (CLT)
1. **Artigo 58, § 1º da CLT:** Limite máximo diário de 10 minutos de variação. Variações líquidas de até ±10 min ajustam-se para a jornada prevista. Variações superiores a 10 min são computadas em seu valor integral.
2. **Artigo 73 da CLT (Hora Ficta Noturna):** Para jornadas entre 22:00 e 05:00, cada hora trabalhada equivale a 52 minutos e 30 segundos (fator $60 / 52.5 \approx 1.142857$) acrescida do percentual de no mínimo 20%.
3. **Horas Extras:** 50% em dias úteis e 100% em domingos e feriados (DSR).

### IV. Testabilidade por Seams Únicos (Matt Pocock Design)
A testabilidade do sistema deve ocorrer no nível mais alto possível (*Highest Seam*). A engine de cálculo (`CalculationEngine`) e a camada de validação criptográfica (`Portaria671AFD`) devem ser puras, determinísticas e desacopladas de I/O de rede ou banco de dados.

### V. Auditoria Transparente de Ajustes
Todo ajuste realizado pelo Gestor ou RH (inclusão manual, desconsideração, atestado médico) exige justificativa textual clara, identificação do operador, data/hora da aprovação e embasamento legal (ex: Art. 473 CLT).

---

**Versão**: 1.0.0 | **Ratificado**: 2026-11-03 | **Status**: Ativo
