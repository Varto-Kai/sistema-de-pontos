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
    timestamp_type = "TIMESTAMP" if IS_POSTGRES else "TEXT"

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

    # ---------------------------------------------------------
    # Tabelas de Organograma Multi-Nível (ADR-008 / TASK-123)
    # ---------------------------------------------------------
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS unidades (
        id {pk_type},
        empresa_id INTEGER NOT NULL DEFAULT 1,
        nome VARCHAR(120) NOT NULL,
        codigo VARCHAR(32) NOT NULL,
        cidade VARCHAR(100),
        estado VARCHAR(2),
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_unidades_empresa ON unidades(empresa_id);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS setores (
        id {pk_type},
        unidade_id INTEGER NOT NULL,
        nome VARCHAR(120) NOT NULL,
        codigo VARCHAR(32) NOT NULL,
        gerente_colaborador_id INTEGER,
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(unidade_id) REFERENCES unidades(id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_setores_unidade ON setores(unidade_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_setores_gerente ON setores(gerente_colaborador_id);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS equipes (
        id {pk_type},
        setor_id INTEGER NOT NULL,
        nome VARCHAR(120) NOT NULL,
        codigo VARCHAR(32) NOT NULL,
        supervisor_colaborador_id INTEGER,
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(setor_id) REFERENCES setores(id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_equipes_setor ON equipes(setor_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_equipes_supervisor ON equipes(supervisor_colaborador_id);")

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
        ("pin_ponto_hash", "TEXT"),
        ("unidade_id", "INTEGER"),
        ("setor_id", "INTEGER"),
        ("equipe_id", "INTEGER"),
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_unidade ON colaboradores(unidade_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_setor ON colaboradores(setor_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_colaboradores_equipe ON colaboradores(equipe_id);")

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
        status_auditoria VARCHAR(20) DEFAULT 'APROVADO',
        criado_por_usuario_id INTEGER,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_colab ON documentos_prontuario(colaborador_id, categoria);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_prontuario_empresa ON documentos_prontuario(empresa_id);")

    # Migração idempotente para status_auditoria em documentos_prontuario (TASK-125)
    try:
        if IS_POSTGRES:
            cursor.execute("ALTER TABLE documentos_prontuario ADD COLUMN IF NOT EXISTS status_auditoria VARCHAR(20) DEFAULT 'APROVADO';")
        else:
            cursor.execute("SELECT status_auditoria FROM documentos_prontuario LIMIT 1;")
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE documentos_prontuario ADD COLUMN status_auditoria VARCHAR(20) DEFAULT 'APROVADO';")
        except Exception:
            pass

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

    # Tabela de Idempotência de Notificações de Férias (TASK-124 / FEAT-07)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ferias_notificacoes_enviadas (
        id {pk_type},
        colaborador_id INTEGER NOT NULL,
        periodo_aquisitivo_id INTEGER NOT NULL,
        marco_dias INTEGER NOT NULL,
        destinatario_tipo VARCHAR(20) NOT NULL,
        destinatario_email VARCHAR(150) NOT NULL,
        enviado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
        FOREIGN KEY(periodo_aquisitivo_id) REFERENCES periodos_aquisitivos(id) ON DELETE CASCADE,
        CONSTRAINT uq_notif_marco UNIQUE(periodo_aquisitivo_id, marco_dias, destinatario_tipo)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ferias_notif_periodo ON ferias_notificacoes_enviadas(periodo_aquisitivo_id, marco_dias);")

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
        salario_proposto {real_type},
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

    # ---------------------------------------------------------
    # Tabelas GED Completo & Assinaturas Eletrônicas (TASK-100)
    # ---------------------------------------------------------
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ged_configuracoes_pastas (
        id {pk_type},
        empresa_id INTEGER NOT NULL DEFAULT 1,
        slug VARCHAR(64) NOT NULL,
        nome VARCHAR(128) NOT NULL,
        descricao TEXT,
        sigilo_nivel VARCHAR(32) NOT NULL DEFAULT 'GERAL',
        retencao_anos INTEGER NOT NULL DEFAULT 5,
        criptografar_em_repouso INTEGER NOT NULL DEFAULT 0,
        criado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        CONSTRAINT uq_ged_pasta_slug UNIQUE (empresa_id, slug)
    );
    """)

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ged_templates (
        id {pk_type},
        empresa_id INTEGER NOT NULL DEFAULT 1,
        slug VARCHAR(64) NOT NULL,
        titulo VARCHAR(128) NOT NULL,
        categoria VARCHAR(64) NOT NULL,
        descricao TEXT,
        conteudo_html TEXT NOT NULL,
        variaveis_requeridas {json_type} NOT NULL DEFAULT '[]',
        ativo INTEGER NOT NULL DEFAULT 1,
        criado_por_usuario_id INTEGER,
        criado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id),
        CONSTRAINT uq_ged_template_slug UNIQUE (empresa_id, slug)
    );
    """)

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ged_envelopes_read_model (
        id {pk_type},
        stream_id VARCHAR(128) NOT NULL UNIQUE,
        empresa_id INTEGER NOT NULL DEFAULT 1,
        titulo VARCHAR(255) NOT NULL,
        categoria VARCHAR(64) NOT NULL,
        status VARCHAR(32) NOT NULL DEFAULT 'CRIADO',
        documento_original_id INTEGER,
        documento_assinado_id INTEGER,
        criado_por_usuario_id INTEGER NOT NULL,
        prazo_limite {timestamp_type},
        hash_sha256_original VARCHAR(64),
        hash_sha256_lacrado VARCHAR(64),
        codigo_validacao VARCHAR(64) UNIQUE,
        versao_event_stream INTEGER NOT NULL DEFAULT 1,
        criado_em {timestamp_type} NOT NULL,
        concluido_em {timestamp_type},
        cancelado_em {timestamp_type},
        motivo_cancelamento TEXT,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(documento_original_id) REFERENCES documentos_prontuario(id),
        FOREIGN KEY(documento_assinado_id) REFERENCES documentos_prontuario(id),
        FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ged_envelopes_status ON ged_envelopes_read_model(status);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ged_envelopes_empresa ON ged_envelopes_read_model(empresa_id, criado_em DESC);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ged_signatarios_read_model (
        id {pk_type},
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
        otp_expira_em {timestamp_type},
        otp_tentativas INTEGER NOT NULL DEFAULT 0,
        otp_ultimo_reenvio {timestamp_type},
        assinado_em {timestamp_type},
        recusado_em {timestamp_type},
        motivo_recusa TEXT,
        ip_assinatura VARCHAR(64),
        user_agent_assinatura TEXT,
        FOREIGN KEY(envelope_id) REFERENCES ged_envelopes_read_model(id) ON DELETE CASCADE,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ged_signatarios_envelope ON ged_signatarios_read_model(envelope_id, ordem);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ged_signatarios_token ON ged_signatarios_read_model(token_jwt_hash);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS ged_auditoria_envio (
        id {pk_type},
        envelope_id INTEGER NOT NULL,
        signatario_id INTEGER,
        canal VARCHAR(32) NOT NULL DEFAULT 'EMAIL',
        destinatario VARCHAR(128) NOT NULL,
        mensagem_id VARCHAR(128),
        sucesso INTEGER NOT NULL DEFAULT 1,
        resposta_gateway TEXT,
        enviado_em {timestamp_type} NOT NULL,
        FOREIGN KEY(envelope_id) REFERENCES ged_envelopes_read_model(id) ON DELETE CASCADE,
        FOREIGN KEY(signatario_id) REFERENCES ged_signatarios_read_model(id) ON DELETE CASCADE
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ged_auditoria_envio_envelope ON ged_auditoria_envio(envelope_id);")

    # ---------------------------------------------------------
    # Tabelas Totens de Autoatendimento & Biometria Facial (ADR-007 / TASK-108)
    # ---------------------------------------------------------
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS colaboradores_biometria_facial (
        id {pk_type},
        colaborador_id INTEGER NOT NULL UNIQUE,
        embedding_vetor TEXT NOT NULL,
        foto_referencia_base64 TEXT,
        score_qualidade_cadastro {real_type} DEFAULT 1.0,
        termo_consentimento_lgpd_id INTEGER,
        atualizado_em TEXT,
        atualizado_por_usuario_id INTEGER,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_biometria_colaborador ON colaboradores_biometria_facial(colaborador_id);")

    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS totens (
        id {pk_type},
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
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_totens_empresa ON totens(empresa_id);")

    # Inserir dados padrão caso o banco esteja vazio (apenas em development/test via backend/seeds/seed_base.py)
    from .seeds.seed_base import seed_dados_base
    seed_dados_base(cursor, is_postgres=IS_POSTGRES)

    # Auto-seed e migração suave de Unidades, Setores e Equipes para bases existentes (ADR-008 / TASK-123)
    try:
        cursor.execute("SELECT COUNT(*) FROM unidades;")
        row_unidades = cursor.fetchone()
        total_unidades = row_unidades[0] if row_unidades else 0
        if total_unidades == 0:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT INTO unidades (empresa_id, nome, codigo, cidade, estado, ativo, criado_em) VALUES (1, 'Unidade Matriz', 'MATRIZ', 'São Paulo', 'SP', 1, ?);",
                (now_str,)
            )
            cursor.execute("SELECT id FROM unidades WHERE codigo = 'MATRIZ' LIMIT 1;")
            matriz_id = cursor.fetchone()[0]

            cursor.execute("SELECT DISTINCT departamento FROM colaboradores WHERE departamento IS NOT NULL AND departamento != '';")
            deps = [r[0] for r in cursor.fetchall()]
            if not deps:
                deps = ["Geral", "Operações", "Tecnologia", "Atendimento"]

            for dep in deps:
                dep_code = "".join(filter(str.isalnum, dep)).upper()[:10] or "DEP"
                cursor.execute(
                    "INSERT INTO setores (unidade_id, nome, codigo, ativo, criado_em) VALUES (?, ?, ?, 1, ?);",
                    (matriz_id, dep, dep_code, now_str)
                )
                cursor.execute("SELECT id FROM setores WHERE unidade_id = ? AND nome = ? LIMIT 1;", (matriz_id, dep))
                setor_id = cursor.fetchone()[0]

                cursor.execute(
                    "INSERT INTO equipes (setor_id, nome, codigo, ativo, criado_em) VALUES (?, ?, ?, 1, ?);",
                    (setor_id, f"Equipe Geral - {dep}", f"{dep_code}-GERAL", now_str)
                )
                cursor.execute("SELECT id FROM equipes WHERE setor_id = ? LIMIT 1;", (setor_id,))
                equipe_id = cursor.fetchone()[0]

                cursor.execute(
                    "UPDATE colaboradores SET unidade_id = ?, setor_id = ?, equipe_id = ? WHERE (unidade_id IS NULL OR setor_id IS NULL) AND departamento = ?;",
                    (matriz_id, setor_id, equipe_id, dep)
                )
    except Exception:
        pass

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Banco de dados inicializado com sucesso via SQLAlchemy ({'PostgreSQL 16' if IS_POSTGRES else 'SQLite'})!")
