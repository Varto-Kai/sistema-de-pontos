"""Schema inicial completo do Kairos (34 tabelas PostgreSQL 16+)

Revision ID: 0001_schema_inicial
Revises:
Create Date: 2026-11-27
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0001_schema_inicial"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Empresas (Empregador - Registro Tipo 1 AFD)
    op.execute("""
    CREATE TABLE IF NOT EXISTS empresas (
        id SERIAL PRIMARY KEY,
        razao_social TEXT NOT NULL,
        cnpj TEXT NOT NULL UNIQUE,
        cnae TEXT,
        local_trabalho TEXT,
        lat_sede DOUBLE PRECISION,
        lng_sede DOUBLE PRECISION,
        raio_tolerancia_metros DOUBLE PRECISION DEFAULT 200.0
    );
    """)

    # 2. Colaboradores e Escalas Contratuais
    op.execute("""
    CREATE TABLE IF NOT EXISTS colaboradores (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL,
        gestor_id INTEGER,
        nome TEXT NOT NULL,
        cpf TEXT NOT NULL UNIQUE,
        pis TEXT,
        matricula TEXT NOT NULL UNIQUE,
        email TEXT,
        cargo TEXT NOT NULL,
        departamento TEXT NOT NULL,
        escala_tipo TEXT DEFAULT '5x2',
        jornada_diaria_minutos INTEGER DEFAULT 480,
        horario_entrada TEXT DEFAULT '08:00',
        horario_saida_intervalo TEXT DEFAULT '12:00',
        horario_retorno_intervalo TEXT DEFAULT '13:00',
        horario_saida TEXT DEFAULT '17:00',
        tolerancia_diaria_minutos INTEGER DEFAULT 10,
        banco_horas_ativo INTEGER DEFAULT 1,
        saldo_banco_minutos INTEGER DEFAULT 0,
        isento_ponto INTEGER DEFAULT 0,
        genero VARCHAR(1),
        regra_escala_dominical TEXT DEFAULT 'AUTO',
        data_admissao TEXT,
        data_nascimento TEXT,
        telefone TEXT,
        status_contratual TEXT DEFAULT 'ATIVO',
        data_desligamento TEXT,
        salario_base DOUBLE PRECISION,
        tipo_contrato TEXT DEFAULT 'CLT',
        pin_ponto_hash TEXT,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_email ON colaboradores(email);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_status ON colaboradores(status_contratual);")

    # 3. Usuários e Credenciais (RBAC & Autenticação)
    op.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER UNIQUE,
        email TEXT NOT NULL UNIQUE,
        senha_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        ativo INTEGER DEFAULT 1,
        termo_lgpd_aceito INTEGER DEFAULT 0,
        termo_lgpd_data TEXT,
        token_version INTEGER NOT NULL DEFAULT 1,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # 4. Logs de Consentimento LGPD
    op.execute("""
    CREATE TABLE IF NOT EXISTS termos_consentimento_lgpd (
        id SERIAL PRIMARY KEY,
        usuario_id INTEGER NOT NULL,
        versao_termo TEXT NOT NULL,
        conteudo_resumo TEXT NOT NULL,
        ip_origem TEXT,
        aceito_em TEXT NOT NULL,
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
    );
    """)

    # 5. Marcações Brutas (REP-P)
    op.execute("""
    CREATE TABLE IF NOT EXISTS marcacoes (
        id SERIAL PRIMARY KEY,
        nsr INTEGER NOT NULL UNIQUE,
        colaborador_id INTEGER NOT NULL,
        cpf TEXT NOT NULL,
        data_hora_marcacao TEXT NOT NULL,
        data_hora_gravacao TEXT NOT NULL,
        tipo_coletor TEXT NOT NULL,
        indicador_conexao TEXT NOT NULL,
        latitude DOUBLE PRECISION,
        longitude DOUBLE PRECISION,
        precisao_gps DOUBLE PRECISION,
        distancia_sede_metros DOUBLE PRECISION,
        foto_base64 TEXT,
        reconhecimento_facial_score DOUBLE PRECISION,
        hash_sha256 TEXT NOT NULL,
        hash_anterior TEXT NOT NULL,
        idempotency_key TEXT,
        alerta_auditoria TEXT,
        marcador_monotonico TEXT,
        device_id TEXT,
        desconsiderada INTEGER DEFAULT 0,
        motivo_desconsideracao TEXT,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # 6. Ajustes e Tratamento de Ponto (PTRP)
    op.execute("""
    CREATE TABLE IF NOT EXISTS ajustes (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        data_ajuste TEXT NOT NULL,
        hora_ajuste TEXT NOT NULL DEFAULT '00:00',
        tipo_ajuste TEXT NOT NULL,
        marcacao_id INTEGER,
        justificativa TEXT NOT NULL,
        motivo_legal TEXT DEFAULT 'Artigo 473 CLT / Solicitação de Ajuste',
        anexo_nome TEXT,
        status TEXT DEFAULT 'PENDENTE',
        aprovado_por TEXT,
        aprovador_usuario_id INTEGER,
        justificativa_decisao TEXT,
        data_aprovacao TEXT,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # 7. Espelho Mensal
    op.execute("""
    CREATE TABLE IF NOT EXISTS espelho_mensal (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        mes_ano TEXT NOT NULL,
        versao INTEGER DEFAULT 1,
        total_horas_trabalhadas TEXT,
        total_horas_extras_50 TEXT,
        total_horas_extras_100 TEXT,
        total_adicional_noturno TEXT,
        saldo_mes_minutos INTEGER DEFAULT 0,
        assinado_colaborador INTEGER DEFAULT 0,
        data_assinatura TEXT,
        ip_assinatura TEXT,
        hash_integridade_espelho TEXT,
        assinado_gestor INTEGER DEFAULT 0,
        gestor_usuario_id INTEGER,
        data_assinatura_gestor TEXT,
        ip_assinatura_gestor TEXT,
        hash_contra_assinatura TEXT,
        status_assinatura TEXT DEFAULT 'AGUARDANDO_COLABORADOR',
        motivo_contestacao TEXT,
        status TEXT DEFAULT 'ABERTO',
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # 8. Competências
    op.execute("""
    CREATE TABLE IF NOT EXISTS competencias (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        mes_ano TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL DEFAULT 'ABERTO',
        versao_atual INTEGER NOT NULL DEFAULT 1,
        fechado_por TEXT,
        fechado_em TEXT,
        reaberto_por TEXT,
        reaberto_em TEXT,
        motivo_reabertura TEXT
    );
    """)

    # 9. Auditoria LGPD e Fiscal
    op.execute("""
    CREATE TABLE IF NOT EXISTS auditoria_lgpd (
        id SERIAL PRIMARY KEY,
        usuario_id INTEGER,
        acao TEXT NOT NULL,
        tipo_recurso TEXT NOT NULL,
        recurso_id TEXT,
        ip_origem TEXT,
        detalhes TEXT,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
    );
    """)

    # 10. Rubricas de Folha
    op.execute("""
    CREATE TABLE IF NOT EXISTS rubricas_folha (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL,
        tipo_evento TEXT NOT NULL,
        codigo_rubrica TEXT NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)

    # 11. Credenciais Offline Assinadas
    op.execute("""
    CREATE TABLE IF NOT EXISTS credenciais_offline (
        id TEXT PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        device_id TEXT NOT NULL,
        emitida_em TEXT NOT NULL,
        expira_em TEXT NOT NULL,
        revogada INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # 12. Convites de Usuário
    op.execute("""
    CREATE TABLE IF NOT EXISTS convites_usuario (
        id SERIAL PRIMARY KEY,
        token_hash TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'gestor', 'colaborador')),
        colaborador_id INTEGER NULL,
        expira_em TEXT NOT NULL,
        criado_em TEXT NOT NULL,
        usado_em TEXT NULL,
        revogado INTEGER NOT NULL DEFAULT 0,
        criado_por_usuario_id INTEGER NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE SET NULL,
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_convites_email_status ON convites_usuario(email, revogado, usado_em);")

    # 13. Tokens de Recuperação de Senha
    op.execute("""
    CREATE TABLE IF NOT EXISTS tokens_recuperacao_senha (
        id SERIAL PRIMARY KEY,
        usuario_id INTEGER NOT NULL,
        email TEXT NOT NULL,
        token_hash TEXT NOT NULL UNIQUE,
        expira_em TEXT NOT NULL,
        criado_em TEXT NOT NULL,
        usado_em TEXT NULL,
        revogado INTEGER NOT NULL DEFAULT 0,
        ip_solicitacao TEXT,
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_reset_senha_email_status ON tokens_recuperacao_senha(email, revogado, usado_em);")

    # 14. Configurações e Metadados do Sistema
    op.execute("""
    CREATE TABLE IF NOT EXISTS configuracoes_sistema (
        chave TEXT PRIMARY KEY,
        valor TEXT NOT NULL,
        atualizado_em TEXT NOT NULL
    );
    """)

    # 15. Lotes de Convite
    op.execute("""
    CREATE TABLE IF NOT EXISTS lotes_convite (
        id TEXT PRIMARY KEY,
        total INTEGER NOT NULL,
        enviados INTEGER NOT NULL DEFAULT 0,
        falhas INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'processando' CHECK(status IN ('processando', 'concluido', 'falha')),
        criado_em TEXT NOT NULL,
        criado_por INTEGER NOT NULL,
        FOREIGN KEY(criado_por) REFERENCES usuarios(id) ON DELETE CASCADE
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_lotes_convite_status ON lotes_convite(status, criado_em);")

    # 16. Turnos de Trabalho
    op.execute("""
    CREATE TABLE IF NOT EXISTS turnos_trabalho (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL,
        nome TEXT NOT NULL,
        horario_inicio TEXT NOT NULL,
        horario_fim TEXT NOT NULL,
        duracao_minutos INTEGER NOT NULL DEFAULT 480,
        intervalo_minutos INTEGER NOT NULL DEFAULT 60,
        quorum_minimo INTEGER NOT NULL DEFAULT 4,
        cor_identificadora TEXT DEFAULT '#17352A',
        ativo INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_turnos_empresa_ativo ON turnos_trabalho(empresa_id, ativo);")

    # 17. Solicitações de Escala (CQRS Read Model)
    op.execute("""
    CREATE TABLE IF NOT EXISTS solicitacoes_escala (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        tipo_solicitacao TEXT NOT NULL CHECK(tipo_solicitacao IN (
            'FOLGA_DOMINGO', 'TROCA_TURNO', 'COBERTURA_EMERGENCIAL', 'FOLGA_COMPENSATORIA', 'FOLGA', 'PERMUTA', 'DISPENSA'
        )),
        data_solicitada TEXT NOT NULL,
        turno_solicitado_id INTEGER NOT NULL,
        motivo TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDENTE' CHECK(status IN ('PENDENTE', 'APROVADO', 'RECUSADO', 'CANCELADO')),
        substituto_id INTEGER NULL,
        data_folga_compensatoria TEXT NULL,
        stream_version INTEGER NOT NULL DEFAULT 1,
        aprovado_por_usuario_id INTEGER NULL,
        aprovado_em TEXT NULL,
        justificativa_decisao TEXT NULL,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
        FOREIGN KEY(substituto_id) REFERENCES colaboradores(id) ON DELETE SET NULL,
        FOREIGN KEY(turno_solicitado_id) REFERENCES turnos_trabalho(id) ON DELETE RESTRICT,
        FOREIGN KEY(aprovado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_solicitacoes_status ON solicitacoes_escala(status, data_solicitada);")

    # 18. Escalas Planejadas Diárias (CQRS Read Model)
    op.execute("""
    CREATE TABLE IF NOT EXISTS escalas_planejadas (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        turno_id INTEGER NOT NULL,
        data TEXT NOT NULL,
        inicio_previsto TEXT NOT NULL,
        fim_previsto TEXT NOT NULL,
        tipo_dia TEXT NOT NULL CHECK(tipo_dia IN (
            'TRABALHO', 'DSR_DOMINGO', 'FOLGA_COMPENSATORIA', 'FOLGA_SABADO_COMPENSADA', 'FERIADO', 'FOLGA_CONCEDIDA', 'FOLGA_SEMANAL', 'FOLGA_DOMINICAL'
        )),
        origem_escala TEXT NOT NULL DEFAULT 'GRADE_REGULAR',
        solicitacao_origem_id INTEGER NULL,
        stream_version INTEGER NOT NULL DEFAULT 1,
        publicada INTEGER NOT NULL DEFAULT 1,
        atualizado_em TEXT NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
        FOREIGN KEY(turno_id) REFERENCES turnos_trabalho(id) ON DELETE RESTRICT,
        FOREIGN KEY(solicitacao_origem_id) REFERENCES solicitacoes_escala(id) ON DELETE SET NULL,
        CONSTRAINT uq_escala_colab_data UNIQUE (colaborador_id, data)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_escalas_data_turno ON escalas_planejadas(data, turno_id);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_escalas_colab_data ON escalas_planejadas(colaborador_id, data);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_escalas_solicitacao_origem ON escalas_planejadas(solicitacao_origem_id);")

    # 19. Documentos do Prontuário (GED Base)
    op.execute("""
    CREATE TABLE IF NOT EXISTS documentos_prontuario (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        colaborador_id INTEGER,
        categoria TEXT NOT NULL,
        titulo TEXT NOT NULL,
        arquivo_caminho TEXT NOT NULL,
        arquivo_nome TEXT NOT NULL,
        arquivo_mime TEXT NOT NULL,
        arquivo_bytes INTEGER NOT NULL,
        hash_sha256 TEXT NOT NULL,
        visivel_colaborador INTEGER DEFAULT 0,
        criado_por_usuario_id INTEGER,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_colab ON documentos_prontuario(colaborador_id, categoria);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_empresa ON documentos_prontuario(empresa_id);")

    # 20. Detalhes de Atestado
    op.execute("""
    CREATE TABLE IF NOT EXISTS detalhes_atestado (
        id SERIAL PRIMARY KEY,
        ajuste_id INTEGER NOT NULL UNIQUE,
        data_inicio TEXT NOT NULL,
        data_fim TEXT NOT NULL,
        horas_abono INTEGER DEFAULT 0,
        cid TEXT,
        nome_medico TEXT,
        crm_medico TEXT,
        arquivo_id INTEGER,
        FOREIGN KEY(ajuste_id) REFERENCES ajustes(id),
        FOREIGN KEY(arquivo_id) REFERENCES documentos_prontuario(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_detalhes_atestado_datas ON detalhes_atestado(data_inicio, data_fim);")

    # 21. Inconsistências de Coleta
    op.execute("""
    CREATE TABLE IF NOT EXISTS inconsistencias_coleta (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        data TEXT NOT NULL,
        tipo_inconsistencia TEXT NOT NULL,
        descricao TEXT,
        status TEXT NOT NULL DEFAULT 'ABERTA',
        resolvido_em TEXT,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_inconsistencias_status_data ON inconsistencias_coleta(status, data);")

    # 22. Períodos Aquisitivos (Férias CLT)
    op.execute("""
    CREATE TABLE IF NOT EXISTS periodos_aquisitivos (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        inicio_periodo TEXT NOT NULL,
        fim_periodo TEXT NOT NULL,
        dias_direito INTEGER NOT NULL DEFAULT 30,
        dias_gozados INTEGER NOT NULL DEFAULT 0,
        dias_vendidos INTEGER NOT NULL DEFAULT 0,
        data_limite_concessao TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'EM_AQUISICAO',
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_periodos_aquisitivos_colab ON periodos_aquisitivos(colaborador_id, status);")

    # 23. Solicitações de Férias
    op.execute("""
    CREATE TABLE IF NOT EXISTS solicitacoes_ferias (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL,
        periodo_aquisitivo_id INTEGER NOT NULL,
        data_inicio TEXT NOT NULL,
        data_fim TEXT NOT NULL,
        dias_solicitados INTEGER NOT NULL,
        abono_pecuniario INTEGER NOT NULL DEFAULT 0,
        dias_abono INTEGER NOT NULL DEFAULT 0,
        adiantamento_13 INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'PENDENTE_GESTOR',
        aprovado_por_usuario_id INTEGER,
        justificativa_decisao TEXT,
        alerta_dobro_clt INTEGER NOT NULL DEFAULT 0,
        criado_em TEXT NOT NULL,
        decidido_em TEXT,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id),
        FOREIGN KEY(periodo_aquisitivo_id) REFERENCES periodos_aquisitivos(id),
        FOREIGN KEY(aprovado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_solicitacoes_ferias_colab_status ON solicitacoes_ferias(colaborador_id, status);")

    # 24. Processos de Admissão Digital
    op.execute("""
    CREATE TABLE IF NOT EXISTS processos_admissao (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        token_hash TEXT UNIQUE NOT NULL,
        nome_candidato TEXT NOT NULL,
        email_candidato TEXT NOT NULL,
        cargo TEXT NOT NULL,
        departamento TEXT NOT NULL DEFAULT 'Geral',
        gestor_id INTEGER,
        salario_proposto DOUBLE PRECISION,
        tipo_contrato TEXT NOT NULL DEFAULT 'CLT',
        escala_tipo TEXT NOT NULL DEFAULT '5x2',
        data_inicio_prevista TEXT NOT NULL,
        dados_preenchidos_json TEXT,
        documentos_enviados_json TEXT,
        status TEXT NOT NULL DEFAULT 'AGUARDANDO_CANDIDATO',
        colaborador_id INTEGER,
        criado_por_usuario_id INTEGER,
        expira_em TEXT NOT NULL,
        criado_em TEXT NOT NULL,
        submetido_em TEXT,
        efetivado_em TEXT,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_processos_admissao_token_hash ON processos_admissao(token_hash);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_processos_admissao_status ON processos_admissao(status);")

    # 25. Event Store (Event Sourcing & CQRS)
    op.execute("""
    CREATE TABLE IF NOT EXISTS event_store (
        id SERIAL PRIMARY KEY,
        stream_id VARCHAR(128) NOT NULL,
        aggregate_type VARCHAR(64) NOT NULL,
        aggregate_id VARCHAR(64) NOT NULL,
        version INTEGER NOT NULL,
        event_type VARCHAR(128) NOT NULL,
        payload JSONB NOT NULL,
        metadata JSONB NOT NULL,
        ocorrido_em TIMESTAMP NOT NULL,
        registrado_em TIMESTAMP NOT NULL,
        CONSTRAINT uq_event_store_stream_version UNIQUE (stream_id, version)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_event_store_stream ON event_store(stream_id, version);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_event_store_timeline ON event_store(aggregate_type, aggregate_id, ocorrido_em);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_event_store_tipo ON event_store(event_type, registrado_em);")

    # 26. Aggregate Snapshots
    op.execute("""
    CREATE TABLE IF NOT EXISTS aggregate_snapshots (
        stream_id VARCHAR(128) NOT NULL,
        version INTEGER NOT NULL,
        aggregate_type VARCHAR(64) NOT NULL,
        state_payload JSONB NOT NULL,
        criado_em TIMESTAMP NOT NULL,
        PRIMARY KEY (stream_id, version)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_snapshots_latest ON aggregate_snapshots(stream_id, version DESC);")

    # 27. GED Configurações de Pastas
    op.execute("""
    CREATE TABLE IF NOT EXISTS ged_configuracoes_pastas (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        slug VARCHAR(64) NOT NULL,
        nome VARCHAR(128) NOT NULL,
        descricao TEXT,
        sigilo_nivel VARCHAR(32) NOT NULL DEFAULT 'GERAL',
        retencao_anos INTEGER NOT NULL DEFAULT 5,
        criptografar_em_repouso INTEGER NOT NULL DEFAULT 0,
        criado_em TIMESTAMP NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        CONSTRAINT uq_ged_pasta_slug UNIQUE (empresa_id, slug)
    );
    """)

    # 28. GED Templates
    op.execute("""
    CREATE TABLE IF NOT EXISTS ged_templates (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        slug VARCHAR(64) NOT NULL,
        titulo VARCHAR(128) NOT NULL,
        categoria VARCHAR(64) NOT NULL,
        descricao TEXT,
        conteudo_html TEXT NOT NULL,
        variaveis_requeridas JSONB NOT NULL DEFAULT '[]',
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_por_usuario_id INTEGER,
        criado_em TIMESTAMP NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id),
        CONSTRAINT uq_ged_template_slug UNIQUE (empresa_id, slug)
    );
    """)

    # 29. GED Envelopes Read Model
    op.execute("""
    CREATE TABLE IF NOT EXISTS ged_envelopes_read_model (
        id SERIAL PRIMARY KEY,
        stream_id VARCHAR(128) NOT NULL UNIQUE,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        titulo VARCHAR(255) NOT NULL,
        categoria VARCHAR(64) NOT NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'CRIADO',
        documento_original_id INTEGER,
        documento_assinado_id INTEGER,
        criado_por_usuario_id INTEGER NOT NULL,
        prazo_limite TIMESTAMP,
        hash_sha256_original VARCHAR(64),
        hash_sha256_lacrado VARCHAR(64),
        codigo_validacao VARCHAR(64) UNIQUE,
        versao_event_stream INTEGER NOT NULL DEFAULT 1,
        criado_em TIMESTAMP NOT NULL,
        concluido_em TIMESTAMP,
        cancelado_em TIMESTAMP,
        motivo_cancelamento TEXT,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(documento_original_id) REFERENCES documentos_prontuario(id),
        FOREIGN KEY(documento_assinado_id) REFERENCES documentos_prontuario(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_ged_envelopes_status ON ged_envelopes_read_model(status);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_ged_envelopes_empresa ON ged_envelopes_read_model(empresa_id, criado_em DESC);")

    # 30. GED Signatários Read Model
    op.execute("""
    CREATE TABLE IF NOT EXISTS ged_signatarios_read_model (
        id SERIAL PRIMARY KEY,
        envelope_id INTEGER NOT NULL,
        ordem INTEGER NOT NULL DEFAULT 1,
        papel VARCHAR(32) NOT NULL DEFAULT 'ASSINANTE_PRINCIPAL',
        colaborador_id INTEGER,
        nome VARCHAR(128) NOT NULL,
        email VARCHAR(128) NOT NULL,
        cpf VARCHAR(14) NOT NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'PENDENTE',
        token_jwt_hash VARCHAR(128),
        otp_hash VARCHAR(128),
        otp_expira_em TIMESTAMP,
        otp_tentativas INTEGER NOT NULL DEFAULT 0,
        otp_ultimo_reenvio TIMESTAMP,
        assinado_em TIMESTAMP,
        recusado_em TIMESTAMP,
        motivo_recusa TEXT,
        ip_assinatura VARCHAR(64),
        user_agent_assinatura TEXT,
        FOREIGN KEY(envelope_id) REFERENCES ged_envelopes_read_model(id) ON DELETE CASCADE,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_ged_signatarios_envelope ON ged_signatarios_read_model(envelope_id, ordem);")
    op.execute("CREATE INDEX IF NOT EXISTS idx_ged_signatarios_token ON ged_signatarios_read_model(token_jwt_hash);")

    # 31. GED Auditoria de Envio
    op.execute("""
    CREATE TABLE IF NOT EXISTS ged_auditoria_envio (
        id SERIAL PRIMARY KEY,
        envelope_id INTEGER NOT NULL,
        signatario_id INTEGER,
        canal VARCHAR(32) NOT NULL DEFAULT 'EMAIL',
        destinatario VARCHAR(128) NOT NULL,
        mensagem_id VARCHAR(128),
        sucesso INTEGER NOT NULL DEFAULT 1,
        resposta_gateway TEXT,
        enviado_em TIMESTAMP NOT NULL,
        FOREIGN KEY(envelope_id) REFERENCES ged_envelopes_read_model(id) ON DELETE CASCADE,
        FOREIGN KEY(signatario_id) REFERENCES ged_signatarios_read_model(id) ON DELETE CASCADE
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_ged_auditoria_envio_envelope ON ged_auditoria_envio(envelope_id);")

    # 32. Biometria Facial de Colaboradores
    op.execute("""
    CREATE TABLE IF NOT EXISTS colaboradores_biometria_facial (
        id SERIAL PRIMARY KEY,
        colaborador_id INTEGER NOT NULL UNIQUE,
        embedding_vetor TEXT NOT NULL,
        foto_referencia_base64 TEXT,
        score_qualidade_cadastro DOUBLE PRECISION DEFAULT 1.0,
        termo_consentimento_lgpd_id INTEGER,
        atualizado_em TEXT,
        atualizado_por_usuario_id INTEGER,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_biometria_colaborador ON colaboradores_biometria_facial(colaborador_id);")

    # 33. Totens de Autoatendimento
    op.execute("""
    CREATE TABLE IF NOT EXISTS totens (
        id SERIAL PRIMARY KEY,
        empresa_id INTEGER NOT NULL,
        identificador_dispositivo TEXT NOT NULL UNIQUE,
        token_hash TEXT NOT NULL,
        nome TEXT NOT NULL,
        local_instalacao TEXT,
        ativo INTEGER DEFAULT 1,
        ultimo_ping_at TEXT,
        ip_origem TEXT,
        bateria_nivel INTEGER,
        versao_app TEXT,
        criado_em TEXT,
        criado_por_usuario_id INTEGER,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    op.execute("CREATE INDEX IF NOT EXISTS idx_totens_empresa ON totens(empresa_id);")

    # 34. Watermarks de Projeções
    op.execute("""
    CREATE TABLE IF NOT EXISTS projection_watermarks (
        projection_name TEXT PRIMARY KEY,
        last_event_id INTEGER NOT NULL DEFAULT 0,
        last_nsr INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL
    );
    """)


def downgrade() -> None:
    tabelas = [
        "projection_watermarks",
        "totens",
        "colaboradores_biometria_facial",
        "ged_auditoria_envio",
        "ged_signatarios_read_model",
        "ged_envelopes_read_model",
        "ged_templates",
        "ged_configuracoes_pastas",
        "aggregate_snapshots",
        "event_store",
        "processos_admissao",
        "solicitacoes_ferias",
        "periodos_aquisitivos",
        "inconsistencias_coleta",
        "detalhes_atestado",
        "documentos_prontuario",
        "escalas_planejadas",
        "solicitacoes_escala",
        "turnos_trabalho",
        "lotes_convite",
        "configuracoes_sistema",
        "tokens_recuperacao_senha",
        "convites_usuario",
        "credenciais_offline",
        "rubricas_folha",
        "auditoria_lgpd",
        "competencias",
        "espelho_mensal",
        "ajustes",
        "marcacoes",
        "termos_consentimento_lgpd",
        "usuarios",
        "colaboradores",
        "empresas",
    ]
    for tabela in tabelas:
        op.execute(f"DROP TABLE IF EXISTS {tabela} CASCADE;")
