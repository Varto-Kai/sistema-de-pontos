"""
Módulo de Sementes Estruturais e de Desenvolvimento/Teste (ADR-008 / TASK-154).

Separação explícita:
- `seed_dados_obrigatorios_empresa(conn, empresa_id)`: dados estruturais obrigatórios
  para qualquer empresa real em produção limpa (pastas canônicas do GED, templates de RH
  e rubricas padrão de folha).
- `seed_dados_dev_test(conn)`: massa fictícia exclusiva para `development` e `test`
  (empresa de exemplo, colaboradores, usuários padrão e turnos de teste).
"""
import argparse
import json
import os
from datetime import datetime
from typing import Any

from sqlalchemy import text

from ..security import SecurityEngine


def seed_dados_obrigatorios_empresa(conn: Any, empresa_id: int = 1) -> None:
    """
    Provisiona idempotentemente os dados estruturais obrigatórios para uma empresa
    operar em produção limpa (rubricas padrão, pastas canônicas GED e templates RH).
    """
    # 1. Rubricas de Folha Padrão (FR-024)
    total_rubricas = conn.execute(
        text("SELECT COUNT(*) FROM rubricas_folha WHERE empresa_id = :empresa_id"),
        {"empresa_id": empresa_id},
    ).scalar_one()
    if total_rubricas == 0:
        rubricas = [
            ("HORAS_NORMAIS", "001", "Horas Normais"),
            ("HORAS_EXTRAS_50", "050", "Horas Extras 50%"),
            ("HORAS_EXTRAS_100", "100", "Horas Extras 100% / DSR"),
            ("ADICIONAL_NOTURNO", "200", "Adicional Noturno Urbano"),
            ("ATRASOS", "301", "Atrasos e Saídas Antecipadas"),
            ("FALTAS", "302", "Faltas Injustificadas"),
            ("BANCO_HORAS", "400", "Crédito/Débito em Banco de Horas"),
        ]
        for tipo_evento, codigo, descricao in rubricas:
            conn.execute(
                text("""
                    INSERT INTO rubricas_folha (empresa_id, tipo_evento, codigo_rubrica, descricao)
                    VALUES (:empresa_id, :tipo_evento, :codigo, :descricao)
                """),
                {"empresa_id": empresa_id, "tipo_evento": tipo_evento, "codigo": codigo, "descricao": descricao},
            )

    # 2. Pastas Canônicas do GED & Governança LGPD (TASK-100)
    total_pastas = conn.execute(
        text("SELECT COUNT(*) FROM ged_configuracoes_pastas WHERE empresa_id = :empresa_id"),
        {"empresa_id": empresa_id},
    ).scalar_one()
    if total_pastas == 0:
        now_dt = datetime.now()
        pastas = [
            ("contratos", "Contratos & Admissão", "Contratos de trabalho, termos de posse e fichas de registro", "GERAL", 20, 0),
            ("disciplinar", "Medidas Disciplinares", "Advertências escritas, suspensões e notificações disciplinares", "CONFIDENCIAL_RH", 5, 1),
            ("saude_lgpd", "Atestados & Saúde Ocupacional (LGPD)", "Atestados médicos, laudos ASO e exames clínicos com CID", "MEDICO_SENSIVEL", 20, 1),
            ("espelhos_ponto", "Espelhos de Ponto Assinados", "Cartões de ponto e folhas de frequência mensais autenticadas", "GERAL", 5, 0),
            ("reunioes_feedback", "Atas & Feedbacks Estruturados", "Alinhamentos de metas, 1:1s e atas formais de reunião", "RESTRITO_GESTOR", 3, 0),
            ("termos_politicas", "Políticas & Termos de Ciência", "Termos de entrega de EPIs, notebook e concordância com políticas", "GERAL", 5, 0),
        ]
        for slug, nome, desc, sigilo, retencao, cripto in pastas:
            conn.execute(
                text("""
                    INSERT INTO ged_configuracoes_pastas
                        (empresa_id, slug, nome, descricao, sigilo_nivel, retencao_anos, criptografar_em_repouso, criado_em)
                    VALUES
                        (:empresa_id, :slug, :nome, :desc, :sigilo, :retencao, :cripto, :criado_em)
                    ON CONFLICT (empresa_id, slug) DO NOTHING
                """),
                {
                    "empresa_id": empresa_id,
                    "slug": slug,
                    "nome": nome,
                    "desc": desc,
                    "sigilo": sigilo,
                    "retencao": retencao,
                    "cripto": cripto,
                    "criado_em": now_dt,
                },
            )

    # 3. Templates Padrão de RH (TASK-100)
    total_templates = conn.execute(
        text("SELECT COUNT(*) FROM ged_templates WHERE empresa_id = :empresa_id"),
        {"empresa_id": empresa_id},
    ).scalar_one()
    if total_templates == 0:
        now_dt = datetime.now()
        templates = [
            (
                "advertencia_disciplinar",
                "Advertência Disciplinar Escrita",
                "DISCIPLINAR",
                "Modelo formal para aplicação de advertência escrita por infração disciplinar à CLT.",
                """<h2>COMUNICADO DE ADVERTÊNCIA DISCIPLINAR</h2>
<p>Ao(À) Colaborador(a): <strong>{{colaborador_nome}}</strong>, portador(a) do CPF nº <strong>{{colaborador_cpf}}</strong>, CTPS/Matrícula nº <strong>{{colaborador_matricula}}</strong>.</p>
<p>Vimos por meio desta adverti-lo(a) formalmente quanto ao seguinte fato ocorrido em <strong>{{data_ocorrencia}}</strong>:</p>
<p style="background-color: #F4F1EA; padding: 12px; border-left: 4px solid #17352A;">{{motivo_detalhado}}</p>
<p>A conduta acima viola o disposto no Art. 482 da Consolidação das Leis do Trabalho (CLT) e as normas internas da empresa <strong>{{empresa_razao_social}}</strong>.</p>
<p>Solicitamos que adeque sua conduta, ciente de que a reincidência poderá acarretar sanções mais severas, inclusive suspensão disciplinar ou rescisão por justa causa.</p>
<p>{{cidade_empresa}}, {{data_extenso}}.</p>""",
                json.dumps(["colaborador_nome", "colaborador_cpf", "colaborador_matricula", "data_ocorrencia", "motivo_detalhado", "empresa_razao_social", "cidade_empresa", "data_extenso"]),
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
                json.dumps(["colaborador_nome", "colaborador_cpf", "data_ocorrencia", "empresa_razao_social", "dias_suspensao", "data_inicio_suspensao", "data_fim_suspensao", "cidade_empresa", "data_extenso"]),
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
                json.dumps(["empresa_razao_social", "empresa_cnpj", "colaborador_nome", "colaborador_cpf", "cidade_empresa", "data_extenso"]),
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
                json.dumps(["empresa_razao_social", "colaborador_nome", "colaborador_cpf", "descricao_equipamentos", "cidade_empresa", "data_extenso"]),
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
                json.dumps(["data_reuniao", "empresa_razao_social", "pauta_reuniao", "deliberacoes_reuniao", "cidade_empresa", "data_extenso"]),
            ),
        ]
        for slug, titulo, cat, desc, html, vars_json in templates:
            conn.execute(
                text("""
                    INSERT INTO ged_templates
                        (empresa_id, slug, titulo, categoria, descricao, conteudo_html, variaveis_requeridas, ativo, criado_por_usuario_id, criado_em)
                    VALUES
                        (:empresa_id, :slug, :titulo, :cat, :desc, :html, CAST(:vars_json AS JSONB), 1, NULL, :criado_em)
                    ON CONFLICT (empresa_id, slug) DO NOTHING
                """),
                {
                    "empresa_id": empresa_id,
                    "slug": slug,
                    "titulo": titulo,
                    "cat": cat,
                    "desc": desc,
                    "html": html,
                    "vars_json": vars_json,
                    "criado_em": now_dt,
                },
            )


def seed_dados_dev_test(conn: Any) -> None:
    """
    Popula massa fictícia de desenvolvimento/testes caso o banco esteja vazio.
    Bloqueado em produção.
    """
    current_env = os.getenv("ENVIRONMENT", "development").strip().lower()
    if current_env not in ("development", "test"):
        return

    # 1. Empresa Padrão Fictícia
    total_empresas = conn.execute(text("SELECT COUNT(*) FROM empresas")).scalar_one()
    if total_empresas == 0:
        conn.execute(
            text("""
                INSERT INTO empresas (razao_social, cnpj, cnae, local_trabalho, lat_sede, lng_sede, raio_tolerancia_metros)
                VALUES ('KAIRÓS INOVAÇÃO E TECNOLOGIA LTDA', '12.345.678/0001-90', '6202-3/00', 'Sede Principal - Av. Paulista, 1000', -23.561414, -46.655881, 300.0)
            """)
        )
        conn.execute(
            text("""
                INSERT INTO colaboradores
                    (empresa_id, gestor_id, nome, cpf, pis, matricula, email, cargo, departamento, escala_tipo, jornada_diaria_minutos,
                     horario_entrada, horario_saida_intervalo, horario_retorno_intervalo, horario_saida, banco_horas_ativo, saldo_banco_minutos)
                VALUES
                    (1, 2, 'Victor Lacerda', '12345678901', '12345678901', 'MAT-1001', 'colaborador@kairos.com.br', 'Engenheiro de Software Sênior', 'Engenharia', '5x2', 480, '08:00', '12:00', '13:00', '17:00', 1, 0),
                    (1, NULL, 'Mariana Costa', '23456789012', '23456789012', 'MAT-1002', 'gestor@kairos.com.br', 'Gestora de RH / DP', 'Recursos Humanos', '5x2', 480, '09:00', '12:30', '13:30', '18:00', 1, 0),
                    (1, 2, 'Carlos Eduardo Rocha', '34567890123', '34567890123', 'MAT-1003', 'carlos@kairos.com.br', 'Operador de Suporte / Plantonista', 'Suporte Noturno', '12x36', 720, '19:00', '00:00', '01:00', '07:00', 0, 0),
                    (1, 2, 'Lucas Silva', '45678901234', '45678901234', 'MAT-2001', 'lucas.silva@vanguardalog.com.br', 'Motorista Rodoviário Sênior', 'Operações de Frota', '12x36', 720, '07:00', '12:00', '13:00', '19:00', 1, 0)
            """)
        )

    # 2. Usuários Fictícios Iniciais
    total_usuarios = conn.execute(text("SELECT COUNT(*) FROM usuarios")).scalar_one()
    if total_usuarios == 0:
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        usuarios_seed = [
            (None, "admin@kairos.com.br", "admin123", "admin", 1, now_iso),
            (2, "gestor@kairos.com.br", "gestor123", "gestor", 1, now_iso),
            (1, "colaborador@kairos.com.br", "colab123", "colaborador", 1, now_iso),
            (3, "carlos@kairos.com.br", "carlos123", "colaborador", 0, None),
            (4, "lucas.silva@vanguardalog.com.br", "demo123", "colaborador", 1, now_iso),
        ]
        for colab_id, email, senha, role, lgpd_aceito, lgpd_data in usuarios_seed:
            conn.execute(
                text("""
                    INSERT INTO usuarios (colaborador_id, email, senha_hash, role, termo_lgpd_aceito, termo_lgpd_data, criado_em)
                    VALUES (:colaborador_id, :email, :senha_hash, :role, :lgpd_aceito, :lgpd_data, :criado_em)
                """),
                {
                    "colaborador_id": colab_id,
                    "email": email,
                    "senha_hash": SecurityEngine.hash_password(senha),
                    "role": role,
                    "lgpd_aceito": lgpd_aceito,
                    "lgpd_data": lgpd_data,
                    "criado_em": now_iso,
                },
            )

    # 3. Turnos de Trabalho Operacionais (TASK-085)
    total_turnos = conn.execute(text("SELECT COUNT(*) FROM turnos_trabalho")).scalar_one()
    if total_turnos == 0:
        conn.execute(
            text("""
                INSERT INTO turnos_trabalho
                    (empresa_id, nome, horario_inicio, horario_fim, duracao_minutos, intervalo_minutos, quorum_minimo, cor_identificadora, ativo)
                VALUES
                    (1, 'Manhã', '07:00', '15:20', 480, 60, 4, '#17352A', 1),
                    (1, 'Tarde', '15:00', '23:20', 480, 60, 4, '#3F7A63', 1),
                    (1, 'Noite / Madrugada', '23:00', '07:00', 480, 60, 2, '#3F6E8C', 1)
            """)
        )

    # 4. Gênero padrão para testes de compliance Art. 386 CLT
    for cid, genero in [(1, "M"), (2, "F"), (3, "M"), (4, "M")]:
        conn.execute(
            text("UPDATE colaboradores SET genero = :genero WHERE id = :cid AND genero IS NULL"),
            {"cid": cid, "genero": genero},
        )

    # 5. Dados estruturais obrigatórios da empresa padrão
    seed_dados_obrigatorios_empresa(conn, empresa_id=1)


# Alias legado apenas se algum script externo importar diretamente
seed_dados_base = seed_dados_dev_test


if __name__ == "__main__":
    from ..database import get_connection
    from ..domains.identidade import provisionar_admin_day_zero
    from ..routers.dependencies import get_email_sender, get_identidade_repo

    parser = argparse.ArgumentParser(description="Bootstrap estrutural de produção do Kairós")
    parser.add_argument("--empresa-id", type=int, default=1, help="ID da empresa para provisionar pastas, templates e rubricas")
    parser.add_argument("--admin-email", type=str, default=os.getenv("INITIAL_ADMIN_EMAIL"), help="E-mail do primeiro admin (Day-0)")
    args = parser.parse_args()

    with get_connection() as active_conn:
        seed_dados_obrigatorios_empresa(active_conn, empresa_id=args.empresa_id)
        active_conn.commit()
    if args.admin_email:
        provisionar_admin_day_zero(
            initial_email=args.admin_email,
            repo=get_identidade_repo(),
            email_sender=get_email_sender(),
        )
    print(f"Bootstrap estrutural concluído para empresa_id={args.empresa_id}.")
