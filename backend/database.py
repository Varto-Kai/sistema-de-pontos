import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "pontos.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Tabela de Empresas
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS empresas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        razao_social TEXT NOT NULL,
        cnpj TEXT NOT NULL UNIQUE,
        cnae TEXT,
        local_trabalho TEXT NOT NULL,
        lat_sede REAL,
        lng_sede REAL,
        raio_tolerancia_metros REAL DEFAULT 200.0
    );
    """)

    # Tabela de Colaboradores (inclui gestor_id para RBAC hierárquico)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS colaboradores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        empresa_id INTEGER NOT NULL,
        gestor_id INTEGER, -- Supervisor direto
        nome TEXT NOT NULL,
        cpf TEXT NOT NULL UNIQUE,
        pis TEXT,
        matricula TEXT NOT NULL,
        cargo TEXT NOT NULL,
        departamento TEXT NOT NULL,
        escala_tipo TEXT DEFAULT '5x2', -- 5x2, 6x1, 12x36
        jornada_diaria_minutos INTEGER DEFAULT 480, -- 8 horas
        horario_entrada TEXT DEFAULT '08:00',
        horario_saida_intervalo TEXT DEFAULT '12:00',
        horario_retorno_intervalo TEXT DEFAULT '13:00',
        horario_saida TEXT DEFAULT '17:00',
        isento_ponto BOOLEAN DEFAULT 0,
        banco_horas_ativo BOOLEAN DEFAULT 1,
        saldo_banco_minutos INTEGER DEFAULT 0,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id),
        FOREIGN KEY(gestor_id) REFERENCES colaboradores(id)
    );
    """)

    # Tabela de Usuários e Credenciais (RBAC & LGPD)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        colaborador_id INTEGER UNIQUE,
        email TEXT NOT NULL UNIQUE,
        senha_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'gestor', 'colaborador')),
        termo_lgpd_aceito BOOLEAN DEFAULT 0,
        termo_lgpd_data TEXT,
        ativo BOOLEAN DEFAULT 1,
        criado_em TEXT NOT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # Tabela de Termos de Consentimento e Privacidade (LGPD)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS termos_consentimento_lgpd (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        versao_termo TEXT NOT NULL,
        conteudo_resumo TEXT NOT NULL,
        ip_origem TEXT,
        aceito_em TEXT NOT NULL,
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
    );
    """)

    # Tabela de Marcações Brutas (AFD - Portaria 671 REP-P)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS marcacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nsr INTEGER NOT NULL UNIQUE, -- Número Sequencial de Registro (crescente)
        colaborador_id INTEGER NOT NULL,
        cpf TEXT NOT NULL,
        data_hora_marcacao TEXT NOT NULL, -- ISO-8601 ex: 2026-11-03T08:00:00-03:00
        data_hora_gravacao TEXT NOT NULL,
        tipo_coletor TEXT NOT NULL, -- 01: Mobile, 02: Browser, 03: Desktop, 04: REP Físico, 05: Totem
        indicador_conexao TEXT NOT NULL DEFAULT '0', -- 0: Online, 1: Offline sincronizado
        latitude REAL,
        longitude REAL,
        precisao_gps REAL,
        distancia_sede_metros REAL,
        foto_base64 TEXT,
        reconhecimento_facial_score REAL,
        hash_sha256 TEXT NOT NULL, -- Hash encadeado com registro anterior
        hash_anterior TEXT NOT NULL,
        device_id TEXT,
        idempotency_key TEXT,
        alerta_auditoria TEXT, -- Ex: 'DESVIO_RELOGIO_DETECTADO', 'FORA_GEOFENCE'
        marcador_monotonico TEXT, -- Marcador de tempo monotônico ou contador do dispositivo offline
        desconsiderada BOOLEAN DEFAULT 0,
        motivo_desconsideracao TEXT,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # Tabela de Ajustes / Justificativas do Gestor (PTRP)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ajustes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        colaborador_id INTEGER NOT NULL,
        data_ajuste TEXT NOT NULL, -- AAAA-MM-DD
        hora_ajuste TEXT NOT NULL, -- HH:MM
        tipo_ajuste TEXT NOT NULL, -- 'INCLUSAO_PONTO', 'ABONO_ATESTADO', 'DESCONSIDERAR_PONTO'
        marcacao_id INTEGER,
        justificativa TEXT NOT NULL,
        motivo_legal TEXT, -- Falta Justificada, Artigo 473 CLT, Atestado Médico CID
        anexo_nome TEXT,
        status TEXT DEFAULT 'APROVADO', -- PENDENTE, APROVADO, REJEITADO
        aprovado_por TEXT,
        aprovador_usuario_id INTEGER,
        data_aprovacao TEXT,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id),
        FOREIGN KEY(marcacao_id) REFERENCES marcacoes(id),
        FOREIGN KEY(aprovador_usuario_id) REFERENCES usuarios(id)
    );
    """)

    # Tabela de Espelho de Ponto Fechado Mensal
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS espelho_mensal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        colaborador_id INTEGER NOT NULL,
        mes_ano TEXT NOT NULL, -- '2026-11'
        versao INTEGER DEFAULT 1,
        total_trabalhado_minutos INTEGER DEFAULT 0,
        total_previsto_minutos INTEGER DEFAULT 0,
        horas_extras_50_minutos INTEGER DEFAULT 0,
        horas_extras_100_minutos INTEGER DEFAULT 0,
        adicional_noturno_minutos INTEGER DEFAULT 0,
        atrasos_minutos INTEGER DEFAULT 0,
        faltas_dias INTEGER DEFAULT 0,
        saldo_banco_periodo_minutos INTEGER DEFAULT 0,
        assinado_colaborador BOOLEAN DEFAULT 0,
        data_assinatura TEXT,
        ip_assinatura TEXT,
        hash_integridade_espelho TEXT,
        status TEXT DEFAULT 'ABERTO', -- ABERTO, FECHADO, ENVIADO_FOLHA
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # Tabela de Competências Mensais (Ciclo de Vida e Versionamento Imutável)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS competencias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mes_ano TEXT NOT NULL UNIQUE, -- '2026-11'
        status TEXT NOT NULL DEFAULT 'ABERTO', -- 'ABERTO', 'FECHADO'
        versao_atual INTEGER DEFAULT 1,
        fechado_em TEXT,
        fechado_por TEXT,
        reaberto_em TEXT,
        reaberto_por TEXT,
        motivo_reabertura TEXT
    );
    """)

    # Tabela de Auditoria LGPD e Fiscal (FR-025 / Seção 7)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS auditoria_lgpd (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS rubricas_folha (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        empresa_id INTEGER NOT NULL,
        tipo_evento TEXT NOT NULL, -- 'HORAS_NORMAIS', 'HORAS_EXTRAS_50', 'HORAS_EXTRAS_100', 'ADICIONAL_NOTURNO', 'ATRASOS', 'FALTAS', 'BANCO_HORAS'
        codigo_rubrica TEXT NOT NULL,
        descricao TEXT NOT NULL,
        FOREIGN KEY(empresa_id) REFERENCES empresas(id)
    );
    """)

    cursor.execute("""
    CREATE VIEW IF NOT EXISTS auditoria_acesso_lgpd AS SELECT * FROM auditoria_lgpd;
    """)

    # Migrações caso colunas não existam em tabelas legadas
    try:
        cursor.execute("ALTER TABLE colaboradores ADD COLUMN gestor_id INTEGER")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE colaboradores ADD COLUMN isento_ponto BOOLEAN DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE marcacoes ADD COLUMN device_id TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE marcacoes ADD COLUMN alerta_auditoria TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE marcacoes ADD COLUMN idempotency_key TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE marcacoes ADD COLUMN marcador_monotonico TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE ajustes ADD COLUMN aprovador_usuario_id INTEGER")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE ajustes ADD COLUMN justificativa_decisao TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE espelho_mensal ADD COLUMN versao INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE espelho_mensal ADD COLUMN ip_assinatura TEXT")
    except sqlite3.OperationalError:
        pass

    # Inserir dados padrão caso o banco esteja vazio
    cursor.execute("SELECT COUNT(*) as count FROM empresas")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
        INSERT INTO empresas (razao_social, cnpj, cnae, local_trabalho, lat_sede, lng_sede, raio_tolerancia_metros)
        VALUES ('TANGERINO INOVAÇÃO E TECNOLOGIA LTDA', '12.345.678/0001-90', '6202-3/00', 'Sede Principal - Av. Paulista, 1000', -23.561414, -46.655881, 300.0)
        """)

        cursor.execute("""
        INSERT INTO colaboradores (empresa_id, gestor_id, nome, cpf, pis, matricula, cargo, departamento, escala_tipo, jornada_diaria_minutos, horario_entrada, horario_saida_intervalo, horario_retorno_intervalo, horario_saida, banco_horas_ativo, saldo_banco_minutos)
        VALUES 
        (1, 2, 'Victor Lacerda', '12345678901', '12345678901', 'MAT-1001', 'Engenheiro de Software Sênior', 'Engenharia', '5x2', 480, '08:00', '12:00', '13:00', '17:00', 1, 0),
        (1, NULL, 'Mariana Costa', '23456789012', '23456789012', 'MAT-1002', 'Gestora de RH / DP', 'Recursos Humanos', '5x2', 480, '09:00', '12:30', '13:30', '18:00', 1, 0),
        (1, 2, 'Carlos Eduardo Rocha', '34567890123', '34567890123', 'MAT-1003', 'Operador de Suporte / Plantonista', 'Suporte Noturno', '12x36', 720, '19:00', '00:00', '01:00', '07:00', 0, 0)
        """)

    # Inserir usuários padrão caso não existam
    from .security import SecurityEngine
    cursor.execute("SELECT COUNT(*) as count FROM usuarios")
    if cursor.fetchone()["count"] == 0:
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # 1. Admin
        cursor.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
        VALUES (NULL, 'admin@tangerino.com.br', ?, 'admin', 1, ?, ?)
        """, (SecurityEngine.hash_password("admin123"), now_iso, now_iso))

        # 2. Gestor (Mariana Costa - ID 2)
        cursor.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
        VALUES (2, 'gestor@tangerino.com.br', ?, 'gestor', 1, ?, ?)
        """, (SecurityEngine.hash_password("gestor123"), now_iso, now_iso))

        # 3. Colaborador (Victor Lacerda - ID 1)
        cursor.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
        VALUES (1, 'colaborador@tangerino.com.br', ?, 'colaborador', 1, ?, ?)
        """, (SecurityEngine.hash_password("colab123"), now_iso, now_iso))

        # 4. Colaborador 2 (Carlos Rocha - ID 3)
        cursor.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
        VALUES (3, 'carlos@tangerino.com.br', ?, 'colaborador', 0, NULL, ?)
        """, (SecurityEngine.hash_password("carlos123"), now_iso))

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

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Banco de dados atualizado com segurança RBAC e LGPD!")
