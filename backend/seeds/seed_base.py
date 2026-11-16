"""
Módulo de Sementes Básicas de Inicialização do Sistema (TASK-095).
Garante o provisionamento idempotente de cadastros base essenciais
(empresa padrão, colaboradores, usuários de teste, rubricas de folha e turnos)
em ambientes de desenvolvimento e teste.
"""
import os
from datetime import datetime
from typing import Any

from ..security import SecurityEngine


def seed_dados_base(cursor: Any, is_postgres: bool = False) -> None:
    """
    Popula dados fundamentais caso o banco esteja vazio.
    Executado exclusivamente em ambientes não produtivos (development, test).
    """
    current_env = os.getenv("ENVIRONMENT", "development").lower()
    is_non_prod = current_env in ("development", "test")
    if not is_non_prod:
        return

    # 1. Empresa Padrão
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

    # 2. Usuários Iniciais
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

    # 3. Assegurar Colaborador e Usuário Lucas Silva (Demonstração da LoginPage)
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

    # 4. Rubricas de Folha Padrão (FR-024)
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

    # 5. Turnos de Trabalho Operacionais (TASK-085)
    cursor.execute("SELECT COUNT(*) as count FROM turnos_trabalho")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
        INSERT INTO turnos_trabalho (empresa_id, nome, horario_inicio, horario_fim, duracao_minutos, intervalo_minutos, quorum_minimo, cor_identificadora, ativo)
        VALUES 
        (1, 'Manhã', '07:00', '15:20', 480, 60, 4, '#0284C7', 1),
        (1, 'Tarde', '15:00', '23:20', 480, 60, 4, '#38BDF8', 1),
        (1, 'Noite / Madrugada', '23:00', '07:00', 480, 60, 2, '#0EA5E9', 1)
        """)

    # 6. Atualizar Gênero para Compliance Trabalhista (Art. 386 CLT)
    cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 1 AND genero IS NULL")
    cursor.execute("UPDATE colaboradores SET genero = 'F' WHERE id = 2 AND genero IS NULL")
    cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 3 AND genero IS NULL")
    cursor.execute("UPDATE colaboradores SET genero = 'M' WHERE id = 4 AND genero IS NULL")
