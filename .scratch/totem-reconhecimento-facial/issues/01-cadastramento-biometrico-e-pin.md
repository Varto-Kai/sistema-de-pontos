# 01: Cadastramento Biométrico Facial e PIN de Ponto no Perfil

**What to build:**
Permite ao DP/RH (no painel administrativo) e ao próprio colaborador (no portal web) cadastrar a foto de referência facial e configurar um PIN Numérico de Ponto confidencial de 4 a 6 dígitos. O backend valida a imagem, extrai o vetor biométrico (embedding) através da porta `BiometriaFacialPort`, persiste os vetores na tabela `colaboradores_biometria_facial` associando ao termo de consentimento LGPD obrigatório, e armazena o hash seguro do PIN na tabela `colaboradores`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Tabela `colaboradores_biometria_facial` criada com `embedding_vetor` (JSONB/array), `foto_referencia_base64`, `score_qualidade_cadastro` e vínculo a `termos_consentimento_lgpd`
- [ ] Coluna `pin_ponto_hash` adicionada na tabela `colaboradores` com métodos seguros de hash/verificação
- [ ] Interface `BiometriaFacialPort` com métodos `extrair_embedding`, `calcular_similaridade` e `validar_liveness`
- [ ] `MockBiometriaAdapter` determinístico e `LocalOnnxBiometriaAdapter` para extração de vetores
- [ ] Endpoints `POST /api/colaboradores/{id}/biometria` e `POST /api/colaboradores/{id}/pin` protegidos por autenticação e validação de consentimento LGPD
- [ ] Seção na interface do perfil do colaborador (`ColaboradoresPage` ou perfil individual) com captura de selfie via webcam / upload de foto e definição de PIN de 4 dígitos
- [ ] Testes unitários e de integração cobrindo cadastro, extração vetorial, hashing de PIN e auditoria LGPD
