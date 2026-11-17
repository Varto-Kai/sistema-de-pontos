# 01: Preview de Fotos e Anexos com Sigilo LGPD na Esteira de Aprovação Rápida

**What to build:**
Na Central de Pendências (`/pendencias`) e no resumo de liderança da PTRP (`/ptrp`), exibir miniaturas visuais inline (thumbnails de 40x40px) para fotos de biometria facial de marcações e comprovantes anexos a solicitações de ajuste. Ao passar o mouse, exibir um popover flutuante com preview ampliado imediato; ao clicar na miniatura, abrir um modal de Lightbox com zoom de alta resolução e detalhes do registro. Garantir cumprimento estrito do Art. 11 da LGPD, mascarando laudos médicos e códigos CID de atestados para o perfil gestor comum (exibindo apenas abono de dias/horas homologado), enquanto usuários com perfil admin/RH e o próprio titular possuem acesso completo ao anexo.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Endpoint `/api/pendencias` retorna metadados leves de mídia (`tem_anexo: bool`, `tipo_anexo: "FOTO_FACIAL" | "COMPROVANTE" | "NENHUM"`, `miniatura_url: str | null`).
- [ ] Endpoint `/api/marcacoes/{id}/comprovante-visual` e `/api/atestados/{id}/anexo` integrados para entrega segura de mídia sob demanda (lazy loading).
- [ ] Regra de sigilo médico LGPD Art. 11 validada: atestados médicos com CID e arquivo ocultos para gestor sem perfil médico/RH.
- [ ] Componente visual de miniatura inline (40x40px) com badge semântico (azul para batida facial, esmeralda para comprovante).
- [ ] Popover flutuante no hover e modal Lightbox com zoom no clique renderizados com tema claro e escuro Deep Oceanic Cyan.
- [ ] Testes automatizados cobrindo contrato de dados, segregação de perfil e renderização de preview.
