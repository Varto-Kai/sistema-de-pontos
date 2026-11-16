import os
import re
import sqlite3
import threading
from contextlib import nullcontext
_sqlite_lock = threading.RLock()
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import QueuePool, StaticPool

load_dotenv()

# Configuração de Banco de Dados (ADR-005: PostgreSQL 16 via Docker Compose com Fail-Fast)
DATABASE_URL = os.environ.get("DATABASE_URL")
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "pontos.db")

if not DATABASE_URL:
    env = os.environ.get("ENVIRONMENT", "").lower()
    if env == "test":
        DATABASE_URL = "sqlite:///:memory:"
    else:
        pg_user = os.getenv("POSTGRES_USER", "postgres")
        pg_pass = os.getenv("POSTGRES_PASSWORD", "postgres")
        pg_host = os.getenv("POSTGRES_HOST", "localhost")
        pg_port = os.getenv("POSTGRES_PORT", "5432")
        pg_db = os.getenv("POSTGRES_DB", "kairos_ponto")
        DATABASE_URL = f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}"

IS_POSTGRES = DATABASE_URL.startswith("postgresql")

if IS_POSTGRES:
    pool_size = int(os.getenv("DB_POOL_SIZE", "5"))
    max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "10"))
    pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "1800"))
    engine = create_engine(
        DATABASE_URL,
        poolclass=QueuePool,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        pool_pre_ping=True,
        connect_args={"options": "-c lock_timeout=3000 -c statement_timeout=5000"},
        future=True
    )
elif ":memory:" in DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True
    )
else:
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        future=True
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class DictRow(dict):
    """
    Linha híbrida compatível com sqlite3.Row e dict:
    Permite acesso por chave (`row['id']`), por índice (`row[0]`), `.keys()` e `dict(row)`.
    """
    def __init__(self, columns, values):
        super().__init__(zip(columns, values))
        self._values = tuple(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


class SQLAlchemyCompatCursor:
    """
    Cursor DB-API sobre conexão SQLAlchemy (PostgreSQL 16 / SQLite) que preserva
    compatibilidade total com queries parametrizadas, transações explícitas e lastrowid.
    """
    def __init__(self, raw_conn, is_postgres: bool):
        self._raw_conn = raw_conn
        self._cur = raw_conn.cursor()
        self._is_postgres = is_postgres
        self.lastrowid = None

    @property
    def rowcount(self):
        return getattr(self._cur, "rowcount", 0)

    def _translate_sql(self, sql: str) -> tuple[str, bool]:
        s = sql.strip()
        if not self._is_postgres:
            return s, False

        # Traduzir lock transacional atômico do SQLite para lock consultivo transacional nativo no PostgreSQL (Portaria 671)
        if s.upper().startswith("BEGIN IMMEDIATE"):
            return "SELECT pg_advisory_xact_lock(1001);", False

        # Traduzir INSERT OR IGNORE para ON CONFLICT DO NOTHING no PostgreSQL
        is_ignore = False
        if re.match(r"^INSERT\s+OR\s+IGNORE\s+INTO", s, flags=re.IGNORECASE):
            s = re.sub(r"^INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", s, flags=re.IGNORECASE)
            s = s.rstrip(";") + " ON CONFLICT DO NOTHING"
            is_ignore = True

        # Garantir ordenação determinística por PK quando LIMIT 1 é usado sem ORDER BY no PostgreSQL (MVCC heap)
        if re.search(r"\bFROM\s+(colaboradores|empresas|usuarios)\s+LIMIT\s+1\b", s, flags=re.IGNORECASE) and "ORDER BY" not in s.upper():
            s = re.sub(r"\bLIMIT\s+1\b", "ORDER BY id ASC LIMIT 1", s, flags=re.IGNORECASE)

        # Substituir placeholders '?' por '%s' para psycopg2
        s = s.replace("?", "%s")

        # Adicionar RETURNING id em INSERTs simples para popular lastrowid no PostgreSQL
        needs_returning = False
        if (
            re.match(r"^INSERT\s+INTO\s+(?!configuracoes_sistema\b)\w+", s, flags=re.IGNORECASE)
            and not is_ignore
            and "RETURNING " not in s.upper()
            and "ON CONFLICT" not in s.upper()
        ):
            s = s.rstrip(";") + " RETURNING id"
            needs_returning = True

        return s, needs_returning

    def execute(self, sql: str, params: tuple | list = None):
        translated_sql, needs_returning = self._translate_sql(sql)
        cm = _sqlite_lock if not self._is_postgres else nullcontext()
        with cm:
            try:
                if params is not None:
                    self._cur.execute(translated_sql, tuple(params))
                else:
                    self._cur.execute(translated_sql)
            except sqlite3.OperationalError as e:
                if "cannot start a transaction within a transaction" in str(e):
                    pass
                else:
                    raise

            if needs_returning:
                row = self._cur.fetchone()
                self.lastrowid = row[0] if row else None
            else:
                self.lastrowid = getattr(self._cur, "lastrowid", None)
            return self

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        if isinstance(row, sqlite3.Row):
            return row
        cols = [col[0] for col in self._cur.description] if self._cur.description else []
        return DictRow(cols, row)

    def fetchall(self):
        rows = self._cur.fetchall()
        if not rows:
            return []
        if isinstance(rows[0], sqlite3.Row):
            return rows
        cols = [col[0] for col in self._cur.description] if self._cur.description else []
        return [DictRow(cols, r) for r in rows]

    def close(self):
        cm = _sqlite_lock if not self._is_postgres else nullcontext()
        with cm:
            self._cur.close()


class SQLAlchemyCompatConnection:
    """
    Conexão gerenciada pelo pool do SQLAlchemy para PostgreSQL 16 (ou SQLite).
    """
    def __init__(self, sa_pool_conn, is_postgres: bool):
        self._sa_pool_conn = sa_pool_conn
        self._is_postgres = is_postgres
        self.row_factory = None

    def cursor(self):
        return SQLAlchemyCompatCursor(self._sa_pool_conn, self._is_postgres)

    def execute(self, sql: str, params: tuple | list = None):
        cur = self.cursor()
        return cur.execute(sql, params)

    def commit(self):
        cm = _sqlite_lock if not self._is_postgres else nullcontext()
        with cm:
            self._sa_pool_conn.commit()

    def rollback(self):
        cm = _sqlite_lock if not self._is_postgres else nullcontext()
        with cm:
            self._sa_pool_conn.rollback()

    def close(self):
        cm = _sqlite_lock if not self._is_postgres else nullcontext()
        with cm:
            self._sa_pool_conn.close()


def get_connection():
    """
    Obtém uma conexão transacional via SQLAlchemy Engine conectada ao PostgreSQL 16
    (ou SQLite se DATABASE_URL apontar para sqlite://).
    """
    raw_conn = engine.raw_connection()
    return SQLAlchemyCompatConnection(raw_conn, is_postgres=IS_POSTGRES)


get_db_connection = get_connection


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    pk_type = "SERIAL PRIMARY KEY" if IS_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"
    real_type = "DOUBLE PRECISION" if IS_POSTGRES else "REAL"

    # Tabela da Empresa (Empregador - Registro Tipo 1 AFD)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS empresas (
        id {pk_type},
        razao_social TEXT NOT NULL,
        cnpj TEXT NOT NULL UNIQUE,
        cnae TEXT,
        local_trabalho TEXT,
        lat_sede {real_type},
        lng_sede {real_type},
        raio_tolerancia_metros {real_type} DEFAULT 200.0
    );
    """)

    # Tabela de Colaboradores e Escalas Contratuais
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS colaboradores (
        id {pk_type},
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
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)

    # Migração idempotente para coluna email em colaboradores caso banco preexistente
    try:
        if IS_POSTGRES:
            cursor.execute("ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS email TEXT;")
        else:
            cursor.execute("SELECT email FROM colaboradores LIMIT 1;")
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE colaboradores ADD COLUMN email TEXT;")
        except Exception:
            pass
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_email ON colaboradores(email);")

    # Migração idempotente para gênero, regra dominical e dados contratuais em colaboradores (TASK-085 / TASK-088)
    for col_name, col_type in [
        ("genero", "VARCHAR(1)"),
        ("regra_escala_dominical", "TEXT DEFAULT 'AUTO'"),
        ("data_admissao", "TEXT"),
        ("data_nascimento", "TEXT"),
        ("telefone", "TEXT"),
        ("status_contratual", "TEXT DEFAULT 'ATIVO'"),
        ("data_desligamento", "TEXT"),
        ("salario_base", f"{real_type}"),
        ("tipo_contrato", "TEXT DEFAULT 'CLT'"),
    ]:
        try:
            if IS_POSTGRES:
                cursor.execute(f"ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS {col_name} {col_type};")
            else:
                cursor.execute(f"SELECT {col_name} FROM colaboradores LIMIT 1;")
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            try:
                cursor.execute(f"ALTER TABLE colaboradores ADD COLUMN {col_name} {col_type};")
            except Exception:
                pass
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_status ON colaboradores(status_contratual);")

    # Tabela de Usuários e Credenciais (RBAC & Autenticação)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS usuarios (
        id {pk_type},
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

    try:
        if IS_POSTGRES:
            cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 1;")
        else:
            cursor.execute("SELECT token_version FROM usuarios LIMIT 1;")
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE usuarios ADD COLUMN token_version INTEGER NOT NULL DEFAULT 1;")
        except Exception:
            pass

    # Tabela de Logs de Consentimento LGPD (Auditoria Legal)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS termos_consentimento_lgpd (
        id {pk_type},
        usuario_id INTEGER NOT NULL,
        versao_termo TEXT NOT NULL,
        conteudo_resumo TEXT NOT NULL,
        ip_origem TEXT,
        aceito_em TEXT NOT NULL,
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
    );
    """)

    # Tabela de Marcações Brutas (REP-P - Imutável com NSR e Hash SHA-256 encadeado)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS marcacoes (
        id {pk_type},
        nsr INTEGER NOT NULL UNIQUE,
        colaborador_id INTEGER NOT NULL,
        cpf TEXT NOT NULL,
        data_hora_marcacao TEXT NOT NULL,
        data_hora_gravacao TEXT NOT NULL,
        tipo_coletor TEXT NOT NULL,
        indicador_conexao TEXT NOT NULL,
        latitude {real_type},
        longitude {real_type},
        precisao_gps {real_type},
        distancia_sede_metros {real_type},
        foto_base64 TEXT,
        reconhecimento_facial_score {real_type},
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

    # Tabela de Ajustes e Tratamento de Ponto (PTRP - Separado da marcação original conforme Portaria 671)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ajustes (
        id {pk_type},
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

    # Tabela de Fechamento e Assinatura Eletrônica do Espelho Mensal
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS espelho_mensal (
        id {pk_type},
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

    for col_name, col_type in [
        ("assinado_gestor", "INTEGER DEFAULT 0"),
        ("gestor_usuario_id", "INTEGER"),
        ("data_assinatura_gestor", "TEXT"),
        ("ip_assinatura_gestor", "TEXT"),
        ("hash_contra_assinatura", "TEXT"),
        ("status_assinatura", "TEXT DEFAULT 'AGUARDANDO_COLABORADOR'"),
        ("motivo_contestacao", "TEXT"),
    ]:
        try:
            if IS_POSTGRES:
                cursor.execute(f"ALTER TABLE espelho_mensal ADD COLUMN IF NOT EXISTS {col_name} {col_type};")
            else:
                cursor.execute(f"SELECT {col_name} FROM espelho_mensal LIMIT 1;")
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            try:
                cursor.execute(f"ALTER TABLE espelho_mensal ADD COLUMN {col_name} {col_type};")
            except Exception:
                pass

    # Tabela de Competências (Ciclo de Vida Mensal: ABERTO -> FECHADO -> Reabertura com Versionamento)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS competencias (
        id {pk_type},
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

    # Tabela de Auditoria LGPD e Fiscal (FR-025 / Seção 7)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS auditoria_lgpd (
        id {pk_type},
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

    # Tabela de Rubricas de Folha de Pagamento (FR-024 / H7)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS rubricas_folha (
        id {pk_type},
        empresa_id INTEGER NOT NULL,
        tipo_evento TEXT NOT NULL,
        codigo_rubrica TEXT NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)

    # Tabela de Credenciais Offline Assinadas (ADR-004 / TASK-044)
    cursor.execute(f"""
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

    # Tabela de Convites de Usuário e Onboarding (TASK-067)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS convites_usuario (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_convites_email_status ON convites_usuario(email, revogado, usado_em);")

    # Tabela de Configurações e Metadados do Sistema (TASK-067)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS configuracoes_sistema (
        chave TEXT PRIMARY KEY,
        valor TEXT NOT NULL,
        atualizado_em TEXT NOT NULL
    );
    """)

    # Tabela de Controle de Lotes Assíncronos de Convite (TASK-067)
    cursor.execute("""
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_lotes_convite_status ON lotes_convite(status, criado_em);")

    # ---------------------------------------------------------
    # Tabelas de Escalas e Revezamento Operacional (TASK-085 / ADR-006)
    # ---------------------------------------------------------
    # 1. Cadastro Administrativo Estático de Turnos
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS turnos_trabalho (
        id {pk_type},
        empresa_id INTEGER NOT NULL,
        nome TEXT NOT NULL,
        horario_inicio TEXT NOT NULL,
        horario_fim TEXT NOT NULL,
        duracao_minutos INTEGER NOT NULL DEFAULT 480,
        intervalo_minutos INTEGER NOT NULL DEFAULT 60,
        quorum_minimo INTEGER NOT NULL DEFAULT 4,
        cor_identificadora TEXT DEFAULT '#0284C7',
        ativo INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_turnos_empresa_ativo ON turnos_trabalho(empresa_id, ativo);")

    # 2. Projeção de Leitura CQRS: Solicitações de Escala
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS solicitacoes_escala (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_solicitacoes_status ON solicitacoes_escala(status, data_solicitada);")

    # 3. Projeção de Leitura CQRS: Escalas Planejadas Diárias
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS escalas_planejadas (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_escalas_data_turno ON escalas_planejadas(data, turno_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_escalas_colab_data ON escalas_planejadas(colaborador_id, data);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_escalas_solicitacao_origem ON escalas_planejadas(solicitacao_origem_id);")

    # ---------------------------------------------------------
    # Sprint 1: GED Base, Atestados Médicos (LGPD) e Inconsistências de Coleta
    # ---------------------------------------------------------
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS documentos_prontuario (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_colab ON documentos_prontuario(colaborador_id, categoria);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_empresa ON documentos_prontuario(empresa_id);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS detalhes_atestado (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_detalhes_atestado_datas ON detalhes_atestado(data_inicio, data_fim);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS inconsistencias_coleta (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inconsistencias_status_data ON inconsistencias_coleta(status, data);")

    # ---------------------------------------------------------
    # Tabelas Sprint 3: Férias CLT & Admissão Digital (TASK-090)
    # ---------------------------------------------------------
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS periodos_aquisitivos (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_periodos_aquisitivos_colab ON periodos_aquisitivos(colaborador_id, status);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS solicitacoes_ferias (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_solicitacoes_ferias_colab_status ON solicitacoes_ferias(colaborador_id, status);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS processos_admissao (
        id {pk_type},
        empresa_id INTEGER NOT NULL DEFAULT 1,
        token_hash TEXT UNIQUE NOT NULL,
        nome_candidato TEXT NOT NULL,
        email_candidato TEXT NOT NULL,
        cargo TEXT NOT NULL,
        departamento TEXT NOT NULL DEFAULT 'Geral',
        gestor_id INTEGER,
        salario_proposto REAL,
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
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_processos_admissao_token_hash ON processos_admissao(token_hash);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_processos_admissao_status ON processos_admissao(status);")

    # ---------------------------------------------------------
    # Tabelas Canônicas de Event Sourcing & CQRS (ADR-006 / TASK-084)
    # ---------------------------------------------------------
    json_type = "JSONB" if IS_POSTGRES else "TEXT"
    timestamp_type = "TIMESTAMP" if IS_POSTGRES else "TEXT"

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS event_store (
        id {pk_type},
        stream_id VARCHAR(128) NOT NULL,
        aggregate_type VARCHAR(64) NOT NULL,
        aggregate_id VARCHAR(64) NOT NULL,
        version INTEGER NOT NULL,
        event_type VARCHAR(128) NOT NULL,
        payload {json_type} NOT NULL,
        metadata {json_type} NOT NULL,
        ocorrido_em {timestamp_type} NOT NULL,
        registrado_em {timestamp_type} NOT NULL,
        CONSTRAINT uq_event_store_stream_version UNIQUE (stream_id, version)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_event_store_stream ON event_store(stream_id, version);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_event_store_timeline ON event_store(aggregate_type, aggregate_id, ocorrido_em);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_event_store_tipo ON event_store(event_type, registrado_em);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS aggregate_snapshots (
        stream_id VARCHAR(128) NOT NULL,
        version INTEGER NOT NULL,
        aggregate_type VARCHAR(64) NOT NULL,
        state_payload {json_type} NOT NULL,
        criado_em {timestamp_type} NOT NULL,
        PRIMARY KEY (stream_id, version)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_snapshots_latest ON aggregate_snapshots(stream_id, version DESC);")

    current_env = os.getenv("ENVIRONMENT", "development").lower()
    is_non_prod = current_env in ("development", "test")

    # Inserir dados padrão caso o banco esteja vazio (apenas em development/test)
    if is_non_prod:
        cursor.execute("SELECT COUNT(*) as count FROM empresas")
        if cursor.fetchone()["count"] == 0:
            cursor.execute("""
            INSERT INTO empresas (razao_social, cnpj, cnae, local_trabalho, lat_sede, lng_sede, raio_tolerancia_metros)
            VALUES ('TANGERINO INOVAÇÃO E TECNOLOGIA LTDA', '12.345.678/0001-90', '6202-3/00', 'Sede Principal - Av. Paulista, 1000', -23.561414, -46.655881, 300.0)
            """)

            cursor.execute("""
            INSERT INTO colaboradores (empresa_id, gestor_id, nome, cpf, pis, matricula, email, cargo, departamento, escala_tipo, jornada_diaria_minutos, horario_entrada, horario_saida_intervalo, horario_retorno_intervalo, horario_saida, banco_horas_ativo, saldo_banco_minutos)
            VALUES 
            (1, 2, 'Victor Lacerda', '12345678901', '12345678901', 'MAT-1001', 'colaborador@tangerino.com.br', 'Engenheiro de Software Sênior', 'Engenharia', '5x2', 480, '08:00', '12:00', '13:00', '17:00', 1, 0),
            (1, NULL, 'Mariana Costa', '23456789012', '23456789012', 'MAT-1002', 'gestor@tangerino.com.br', 'Gestora de RH / DP', 'Recursos Humanos', '5x2', 480, '09:00', '12:30', '13:30', '18:00', 1, 0),
            (1, 2, 'Carlos Eduardo Rocha', '34567890123', '34567890123', 'MAT-1003', 'carlos@tangerino.com.br', 'Operador de Suporte / Plantonista', 'Suporte Noturno', '12x36', 720, '19:00', '00:00', '01:00', '07:00', 0, 0),
            (1, 2, 'Lucas Silva', '45678901234', '45678901234', 'MAT-2001', 'lucas.silva@vanguardalog.com.br', 'Motorista Rodoviário Sênior', 'Operações de Frota', '12x36', 720, '07:00', '12:00', '13:00', '19:00', 1, 0)
            """)
        else:
            cursor.execute("UPDATE colaboradores SET email = 'colaborador@tangerino.com.br' WHERE id = 1 AND email IS NULL")
            cursor.execute("UPDATE colaboradores SET email = 'gestor@tangerino.com.br' WHERE id = 2 AND email IS NULL")
            cursor.execute("UPDATE colaboradores SET email = 'carlos@tangerino.com.br' WHERE id = 3 AND email IS NULL")
            cursor.execute("UPDATE colaboradores SET email = 'lucas.silva@vanguardalog.com.br' WHERE id = 4 AND email IS NULL")

        # Inserir usuários padrão caso não existam (apenas em development/test)
        from .security import SecurityEngine
        cursor.execute("SELECT COUNT(*) as count FROM usuarios")
        if cursor.fetchone()["count"] == 0:
            now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (NULL, 'admin@tangerino.com.br', ?, 'admin', 1, ?, ?)
            """, (SecurityEngine.hash_password("admin123"), now_iso, now_iso))

            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (2, 'gestor@tangerino.com.br', ?, 'gestor', 1, ?, ?)
            """, (SecurityEngine.hash_password("gestor123"), now_iso, now_iso))

            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (1, 'colaborador@tangerino.com.br', ?, 'colaborador', 1, ?, ?)
            """, (SecurityEngine.hash_password("colab123"), now_iso, now_iso))

            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (3, 'carlos@tangerino.com.br', ?, 'colaborador', 0, NULL, ?)
            """, (SecurityEngine.hash_password("carlos123"), now_iso))

            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (4, 'lucas.silva@vanguardalog.com.br', ?, 'colaborador', 1, ?, ?)
            """, (SecurityEngine.hash_password("demo123"), now_iso, now_iso))

        # Assegurar colaborador e usuário de demonstração Lucas Silva (LoginPage)
        cursor.execute("SELECT id FROM colaboradores WHERE email = 'lucas.silva@vanguardalog.com.br'")
        colab_lucas = cursor.fetchone()
        if not colab_lucas:
            cursor.execute("""
            INSERT INTO colaboradores (empresa_id, gestor_id, nome, cpf, pis, matricula, email, cargo, departamento, escala_tipo, jornada_diaria_minutos, horario_entrada, horario_saida_intervalo, horario_retorno_intervalo, horario_saida, banco_horas_ativo, saldo_banco_minutos, genero)
            VALUES (1, 2, 'Lucas Silva', '45678901234', '45678901234', 'MAT-2001', 'lucas.silva@vanguardalog.com.br', 'Motorista Rodoviário Sênior', 'Operações de Frota', '12x36', 720, '07:00', '12:00', '13:00', '19:00', 1, 0, 'M')
            """)
            cursor.execute("SELECT id FROM colaboradores WHERE email = 'lucas.silva@vanguardalog.com.br'")
            colab_lucas = cursor.fetchone()

        lucas_cid = colab_lucas["id"] if colab_lucas else 4
        cursor.execute("SELECT id FROM usuarios WHERE email = 'lucas.silva@vanguardalog.com.br'")
        if not cursor.fetchone():
            now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
            INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
            VALUES (?, 'lucas.silva@vanguardalog.com.br', ?, 'colaborador', 1, ?, ?)
            """, (lucas_cid, SecurityEngine.hash_password("demo123"), now_iso, now_iso))

        # Inserir rubricas de folha padrão caso a tabela esteja vazia (FR-024)
        cursor.execute("SELECT COUNT(*) as count FROM rubricas_folha")
        if cursor.fetchone()["count"] == 0:
            cursor.execute("""
            INSERT INTO rubricas_folha (empresa_id, tipo_evento, codigo_rubrica, descricao)
            VALUES 
            (1, 'HORAS_NORMAIS', '001', 'Horas Normais'),
            (1, 'HORAS_EXTRAS_50', '050', 'Horas Extras 50%'),
            (1, 'HORAS_EXTRAS_100', '100', 'Horas Extras 100% / DSR'),
            (1, 'ADICIONAL_NOTURNO', '200', 'Adicional Noturno Urbano'),
            (1, 'ATRASOS', '301', 'Atrasos e Saídas Antecipadas'),
            (1, 'FALTAS', '302', 'Faltas Injustificadas'),
            (1, 'BANCO_HORAS', '400', 'Crédito/Débito em Banco de Horas')
            """)

        # Inserir turnos operacionais padrão caso a tabela esteja vazia (TASK-085)
        cursor.execute("SELECT COUNT(*) as count FROM turnos_trabalho")
        if cursor.fetchone()["count"] == 0:
            cursor.execute("""
            INSERT INTO turnos_trabalho (empresa_id, nome, horario_inicio, horario_fim, duracao_minutos, intervalo_minutos, quorum_minimo, cor_identificadora, ativo)
            VALUES 
            (1, 'Manhã', '07:00', '15:20', 480, 60, 4, '#0284C7', 1),
            (1, 'Tarde', '15:00', '23:20', 480, 60, 4, '#38BDF8', 1),
            (1, 'Noite / Madrugada', '23:00', '07:00', 480, 60, 2, '#0EA5E9', 1)
            """)

        # Atualizar gênero para massa de teste inicial (Art. 386 CLT)
        cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 1 AND genero IS NULL")
        cursor.execute("UPDATE colaboradores SET genero = 'F' WHERE id = 2 AND genero IS NULL")
        cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 3 AND genero IS NULL")
        cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 4 AND genero IS NULL")

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Banco de dados inicializado com sucesso via SQLAlchemy ({'PostgreSQL 16' if IS_POSTGRES else 'SQLite'})!")
