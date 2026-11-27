# 07: Antifraude Passivo, Isenção de Ponto (Art. 62) e Trilha de Auditoria LGPD

**What to build:**
Sinalização passiva de evidências antifraude e trabalho externo no registro de ponto, sem impedir o colaborador de registrar sua presença (conforme Art. 79 da Portaria 671). O sistema deve identificar e registrar alertas de auditoria como `LOCALIZACAO_SUSPEITA` (mock location detectado), `DISPOSITIVO_NOVO` (aparelho não previamente vinculado) e persistir distância da sede. Implementar suporte a colaboradores isentos de controle de ponto (Art. 62, I, II e III da CLT), dispensando apuração e coleta de geolocalização. Trilha de auditoria imutável registrando leitura de dados de saúde (CID em atestados médicos) e toda exportação de relatórios fiscais.

**Blocked by:** 01: Atomocidade de NSR, Idempotência e Remoção de Restrições Indevidas no REP-P

**Status:** resolved

- [x] Campo na marcação e lógica no endpoint para sinalizar `LOCALIZACAO_SUSPEITA` e `DISPOSITIVO_NOVO` como alertas de auditoria para o gestor sem rejeitar a batida.
- [x] Atributo `regime_trabalho` ou flag `isento_ponto` no colaborador (Art. 62 da CLT): se isento, o sistema não coleta coordenadas GPS nem apura horas normais/extras/faltas.
- [x] Tabela e rotina de trilha de auditoria (`auditoria_acesso_lgpd` / `auditoria_lgpd`) registrando quem acessou dados de saúde sensíveis (CID de atestado) e quando.
- [x] Registro de auditoria disparado em toda exportação de arquivo fiscal (AFD / AEJ).
- [x] Testes automatizados validando o registro passivo das suspeitas de fraude e a exclusão de apuração para colaboradores isentos.
