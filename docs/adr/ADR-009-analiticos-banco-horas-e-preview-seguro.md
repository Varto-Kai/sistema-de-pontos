# ADR-009: Analíticos de Banco de Horas, Desvios de Jornada e Preview Seguro de Mídias

## Contexto & Decisão
Para suportar governança de passivo trabalhista (CLT Art. 59), acompanhamento retroativo de banco de horas e esteira rápida de aprovação no PTRP, adotamos três padrões arquiteturais:
1. **Fotografia Híbrida de Competências**: Meses encerrados consomem o snapshot imutável do `espelho_mensal` (garantindo fidelidade fiscal sob a Portaria 671/2021), enquanto o mês corrente é calculado dinamicamente pelo `CalculationEngine`.
2. **Preview Desacoplado & Lazy Loading**: Listagens da Central de Pendências retornam apenas metadados leves (`tem_anexo`, `tipo_anexo`, `miniatura_url`), delegando o download das fotos faciais ou comprovantes a endpoints dedicados sob demanda, evitando sobrecarga de payload JSON.
3. **Segregação de Sigilo LGPD (Art. 11)**: Miniaturas de batida facial e comprovantes operacionais são visíveis aos gestores imediatos, mas laudos e atestados com CID permanecem estritamente mascarados, sendo acessíveis apenas ao RH e Medicina do Trabalho.
