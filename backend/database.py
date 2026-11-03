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
        alerta_auditoria TEXT, -- Ex: 'DESVIO_RELOGIO_DETECTADO', 'FORA_GEOFENCE'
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
        hash_integridade_espelho TEXT,
        status TEXT DEFAULT 'ABERTO', -- ABERTO, FECHADO, ENVIADO_FOLHA
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
    );
    """)

    # Migrações caso colunas não existam em tabelas legadas
    try:
        cursor.execute("ALTER TABLE colaboradores ADD COLUMN gestor_id INTEGER")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE marcacoes ADD COLUMN alerta_auditoria TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE ajustes ADD COLUMN aprovador_usuario_id INTEGER")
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
        (1, 2, 'Victor Lacerda', '12345678901', '12345678901', 'MAT-1001', 'Engenheiro de Software Sênior', 'Engenharia', '5x2', 480, '08:00', '12:00', '13:00', '17:00', 1, 120),
        (1, NULL, 'Mariana Costa', '23456789012', '23456789012', 'MAT-1002', 'Gestora de RH / DP', 'Recursos Humanos', '5x2', 480, '09:00', '12:30', '13:30', '18:00', 1, -45),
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

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Banco de dados atualizado com segurança RBAC e LGPD!")
