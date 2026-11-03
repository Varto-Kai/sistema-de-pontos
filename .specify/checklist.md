# Checklist de Conformidade e Auditoria (SDD)

## 1. Conformidade com a Portaria MTP nº 671/2021
- [x] O sistema opera como REP-P (Registrador por Programa) sem necessidade de bobina de papel física.
- [x] Toda marcação bruta recebe um NSR (Número Sequencial de Registro) estritamente crescente e inalterável.
- [x] O Hash SHA-256 é calculado de forma encadeada (`Hash_i = SHA256(Dados + Hash_{i-1})`).
- [x] O comprovante de registro é emitido imediatamente com os campos do Art. 79 da Portaria 671.
- [x] O arquivo oficial AFD (.txt) é gerado com cabeçalho Tipo 1, registros Tipo 7 e trailer Tipo 9.
- [x] O PTRP (Tratamento de Ponto) preserva os dados originais brutos e registra os ajustes de forma auditável.

## 2. Conformidade Trabalhista (CLT)
- [x] Tolerância diária de até 10 minutos (Artigo 58, § 1º da CLT) aplicada antes de gerar extras ou atrasos.
- [x] Horas extras separadas em 50% (dias úteis) e 100% (domingos e feriados).
- [x] Turno noturno urbano (22h às 05h) apurado com hora ficta de 52m30s (fator $60 / 52.5$) e adicional noturno legal (Art. 73 CLT).
- [x] Gestão de Banco de Horas com créditos e débitos apurados em minutos.
- [x] Justificativas legais vinculadas aos ajustes (Art. 473 CLT / Atestados Médicos).

## 3. Práticas de Spec-Driven Development (SDD)
- [x] Constituição do projeto estabelecida em `.specify/constitution.md`.
- [x] Especificação funcional completa com histórias de usuário P1/P2/P3 em `.specify/spec.md`.
- [x] Plano técnico com seams de teste desacoplados em `.specify/plan.md`.
- [x] Rastreabilidade de tarefas em `.specify/tasks.md`.
