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

    # 7. Pastas / Categorias Base do GED & Governança LGPD (TASK-100)
    cursor.execute("SELECT COUNT(*) as count FROM ged_configuracoes_pastas")
    if cursor.fetchone()["count"] == 0:
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pastas = [
            ("contratos", "Contratos & Admissão", "Contratos de trabalho, termos de posse e fichas de registro", "GERAL", 20, 0),
            ("disciplinar", "Medidas Disciplinares", "Advertências escritas, suspensões e notificações disciplinares", "CONFIDENCIAL_RH", 5, 1),
            ("saude_lgpd", "Atestados & Saúde Ocupacional (LGPD)", "Atestados médicos, laudos ASO e exames clínicos com CID", "MEDICO_SENSIVEL", 20, 1),
            ("espelhos_ponto", "Espelhos de Ponto Assinados", "Cartões de ponto e folhas de frequência mensais autenticadas", "GERAL", 5, 0),
            ("reunioes_feedback", "Atas & Feedbacks Estruturados", "Alinhamentos de metas, 1:1s e atas formais de reunião", "RESTRITO_GESTOR", 3, 0),
            ("termos_politicas", "Políticas & Termos de Ciência", "Termos de entrega de EPIs, notebook e concordância com políticas", "GERAL", 5, 0),
        ]
        for slug, nome, desc, sigilo, retencao, cripto in pastas:
            cursor.execute("""
            INSERT INTO ged_configuracoes_pastas (empresa_id, slug, nome, descricao, sigilo_nivel, retencao_anos, criptografar_em_repouso, criado_em)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            """, (slug, nome, desc, sigilo, retencao, cripto, now_iso))

    # 8. Templates Padrão de RH (TASK-100)
    cursor.execute("SELECT COUNT(*) as count FROM ged_templates")
    if cursor.fetchone()["count"] == 0:
        import json
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        templates = [
            (
                "advertencia_disciplinar",
                "Advertência Disciplinar Escrita",
                "DISCIPLINAR",
                "Modelo formal para aplicação de advertência escrita por infração disciplinar à CLT.",
                """<h2>COMUNICADO DE ADVERTÊNCIA DISCIPLINAR</h2>
<p>Ao(À) Colaborador(a): <strong>{{colaborador_nome}}</strong>, portador(a) do CPF nº <strong>{{colaborador_cpf}}</strong>, CTPS/Matrícula nº <strong>{{colaborador_matricula}}</strong>.</p>
<p>Vimos por meio desta adverti-lo(a) formalmente quanto ao seguinte fato ocorrido em <strong>{{data_ocorrencia}}</strong>:</p>
<p style="background-color: #f1f5f9; padding: 12px; border-left: 4px solid #0284c7;">{{motivo_detalhado}}</p>
<p>A conduta acima viola o disposto no Art. 482 da Consolidação das Leis do Trabalho (CLT) e as normas internas da empresa <strong>{{empresa_razao_social}}</strong>.</p>
<p>Solicitamos que adeque sua conduta, ciente de que a reincidência poderá acarretar sanções mais severas, inclusive suspensão disciplinar ou rescisão por justa causa.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["colaborador_nome", "colaborador_cpf", "colaborador_matricula", "data_ocorrencia", "motivo_detalhado", "empresa_razao_social", "cidade_empresa", "data_extenso"])
            ),
            (
                "suspensao_disciplinar",
                "Suspensão Disciplinar",
                "DISCIPLINAR",
                "Modelo para aplicação de suspensão do contrato de trabalho por reincidência.",
                """<h2>NOTIFICAÇÃO DE SUSPENSÃO DISCIPLINAR</h2>
<p>Ao(À) Colaborador(a): <strong>{{colaborador_nome}}</strong>, CPF nº <strong>{{colaborador_cpf}}</strong>.</p>
<p>Em virtude da reincidência de conduta faltosa apurada em <strong>{{data_ocorrencia}}</strong>, notificamos que suas atividades profissionais junto à empresa <strong>{{empresa_razao_social}}</strong> ficam suspensas por <strong>{{dias_suspensao}}</strong> dia(s), compreendendo o período de <strong>{{data_inicio_suspensao}}</strong> a <strong>{{data_fim_suspensao}}</strong>.</p>
<p>Durante o período de suspensão disciplinar, não haverá remuneração correspondente aos dias não trabalhados.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["colaborador_nome", "colaborador_cpf", "data_ocorrencia", "empresa_razao_social", "dias_suspensao", "data_inicio_suspensao", "data_fim_suspensao", "cidade_empresa", "data_extenso"])
            ),
            (
                "termo_banco_horas",
                "Acordo Individual de Banco de Horas",
                "TRABALHISTA_GERAL",
                "Termo de compensação e banco de horas conforme Art. 59 da CLT e Portaria MTP 671/2021.",
                """<h2>ACORDO INDIVIDUAL DE COMPENSAÇÃO DE JORNADA (BANCO DE HORAS)</h2>
<p>Pelo presente instrumento particular, a empresa <strong>{{empresa_razao_social}}</strong>, inscrita no CNPJ sob o nº <strong>{{empresa_cnpj}}</strong>, e o(a) empregado(a) <strong>{{colaborador_nome}}</strong>, CPF nº <strong>{{colaborador_cpf}}</strong>, celebram o presente acordo individual para compensação de horas de trabalho.</p>
<p>1. As horas suplementares prestadas poderão ser compensadas no prazo máximo legal previsto no art. 59, § 5º da CLT.</p>
<p>2. O saldo positivo ou negativo de horas constará no espelho de ponto eletrônico mensal disponibilizado pela plataforma Kairós.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["empresa_razao_social", "empresa_cnpj", "colaborador_nome", "colaborador_cpf", "cidade_empresa", "data_extenso"])
            ),
            (
                "entrega_epi_equipamentos",
                "Termo de Recebimento de Equipamentos / EPIs",
                "TRABALHISTA_GERAL",
                "Comprovante de entrega, custódia e ciência das normas de segurança do trabalho.",
                """<h2>TERMO DE RESPONSABILIDADE E ENTREGA DE EQUIPAMENTOS / EPI</h2>
<p>Declaro para os devidos fins que recebi da empresa <strong>{{empresa_razao_social}}</strong> os seguintes itens em perfeito estado de conservação:</p>
<p style="background-color: #f1f5f9; padding: 12px;">{{descricao_equipamentos}}</p>
<p>Comprometo-me a zelar pela guarda e conservação dos referidos bens, utilizando-os estritamente no exercício de minhas atividades profissionais, comunicando imediatamente qualquer dano ou perda.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["empresa_razao_social", "colaborador_nome", "colaborador_cpf", "descricao_equipamentos", "cidade_empresa", "data_extenso"])
            ),
            (
                "ata_ciencia_reuniao",
                "Ata de Reunião com Ciência Formal",
                "REUNIOES_FEEDBACK",
                "Registro formal de alinhamento, metas ou advertência informal com ciência dos presentes.",
                """<h2>ATA FORMAL DE REUNIÃO E ALINHAMENTO</h2>
<p>Realizada em <strong>{{data_reuniao}}</strong> nas dependências da empresa <strong>{{empresa_razao_social}}</strong>.</p>
<p><strong>Pauta / Assunto:</strong> {{pauta_reuniao}}</p>
<p><strong>Deliberações e Acordos Estabelecidos:</strong></p>
<p style="background-color: #f1f5f9; padding: 12px;">{{deliberacoes_reuniao}}</p>
<p>Os presentes dão ciência plena das metas e deliberações firmadas.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["data_reuniao", "empresa_razao_social", "pauta_reuniao", "deliberacoes_reuniao", "cidade_empresa", "data_extenso"])
            )
        ]
        for slug, titulo, cat, desc, html, vars_json in templates:
            cursor.execute("""
            INSERT INTO ged_templates (empresa_id, slug, titulo, categoria, descricao, conteudo_html, variaveis_requeridas, ativo, criado_por_usuario_id, criado_em)
            VALUES (1, ?, ?, ?, ?, ?, ?, 1, 1, ?)
            """, (slug, titulo, cat, desc, html, vars_json, now_iso))
