#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seeder Executivo para Demonstração de Alto Impacto
Kairós Core — Conformidade Portaria MTP nº 671/2021 & LGPD

Gera o cenário corporativo realista da 'Vanguarda Operações & Soluções Logísticas S/A'
com 15 colaboradores em 3 escalas reais (5x2, 6x1, 12x36), marcações relativas (T - N),
justificativas pendentes/aprovadas e banco de horas apurado, sem poluição de hashes visuais.
"""

import os
from datetime import datetime, timedelta
from sqlalchemy import text
from backend.database import maybe_auto_migrate
from backend.portaria671 import Portaria671AFD
from backend.security import SecurityEngine
from backend.repositories.unit_of_work import SqlUnitOfWork
from backend.seeds.seed_base import seed_dados_dev_test


def executar_seed_demo():
    """Executa a hidratação idempotente do ambiente de demonstração executiva."""
    maybe_auto_migrate()
    with SqlUnitOfWork() as uow:
        conn = uow.conn
        seed_dados_dev_test(conn)
        return _executar_seed_demo_na_conexao(conn)


def _executar_seed_demo_na_conexao(conn):
    # 1. Limpeza estrita apenas das tabelas transacionais
    tabelas_transacionais = ["marcacoes", "ajustes", "espelho_mensal"]
    for t in tabelas_transacionais:
        conn.execute(text(f"DELETE FROM {t};"))
    conn.commit()

    # 2. Atualizar ou garantir a Empresa Demo
    empresa = conn.execute(text("SELECT id FROM empresas WHERE id = 1;")).mappings().first()
    if empresa:
        conn.execute(text("""
            UPDATE empresas
            SET razao_social = 'VANGUARDA OPERAÇÕES & SOLUÇÕES LOGÍSTICAS S/A',
                cnpj = '19.842.026/0001-99',
                cnae = '4930-2/02',
                local_trabalho = 'Centro Operacional Anhanguera - São Paulo/SP',
                lat_sede = -23.561414,
                lng_sede = -46.655881,
                raio_tolerancia_metros = 500.0
            WHERE id = 1;
        """))
    else:
        conn.execute(text("""
            INSERT INTO empresas (id, razao_social, cnpj, cnae, local_trabalho, lat_sede, lng_sede, raio_tolerancia_metros)
            VALUES (1, 'VANGUARDA OPERAÇÕES & SOLUÇÕES LOGÍSTICAS S/A', '19.842.026/0001-99', '4930-2/02', 'Centro Operacional Anhanguera - São Paulo/SP', -23.561414, -46.655881, 500.0);
        """))
    conn.commit()

    # 3. Cadastro dos 15 Colaboradores em 3 Departamentos / Escalas
    colaboradores_data = [
        # Gestão & Diretoria
        (1, 1, 2, "Roberto Mendes", "12345678901", "12345678901", "MAT-1001", "colaborador@kairos.com.br", "Diretor de Operações", "Diretoria de Operações", "5x2", 480, "08:00", "12:00", "13:00", "17:00", 1, 480),
        (2, 1, None, "Mariana Costa", "23456789012", "23456789012", "MAT-1002", "gestor@kairos.com.br", "Gerente de RH & DP", "Recursos Humanos", "5x2", 480, "09:00", "12:30", "13:30", "18:00", 1, 120),
        (3, 1, 2, "Carlos Eduardo Rocha", "34567890123", "34567890123", "MAT-1003", "carlos@kairos.com.br", "Coordenador de Tráfego", "Operações de Frota", "5x2", 480, "08:00", "12:00", "13:00", "17:00", 1, 360),
        
        # Frota & Transporte (Escala 12x36)
        (4, 1, 3, "Lucas Silva", "45678901234", "45678901234", "MAT-2001", "lucas.silva@vanguardalog.com.br", "Motorista Rodoviário Sênior", "Operações de Frota", "12x36", 720, "07:00", "12:00", "13:00", "19:00", 1, 720),
        (5, 1, 3, "Rodrigo Santos", "56789012345", "56789012345", "MAT-2002", "rodrigo.santos@vanguardalog.com.br", "Motorista Urbano de Carga", "Operações de Frota", "12x36", 720, "07:00", "12:00", "13:00", "19:00", 1, -120),
        (6, 1, 3, "André Souza", "67890123456", "67890123456", "MAT-2003", "andre.souza@vanguardalog.com.br", "Motorista Urbano de Carga", "Operações de Frota", "12x36", 720, "07:00", "12:00", "13:00", "19:00", 1, 240),
        (7, 1, 3, "Marcelo Lima", "78901234567", "78901234567", "MAT-2004", "marcelo.lima@vanguardalog.com.br", "Motorista Carreteiro Bitrem", "Operações de Frota", "12x36", 720, "07:00", "12:00", "13:00", "19:00", 1, 600),

        # Operações de Galpão & Cross-docking (Escala 6x1)
        (8, 1, 2, "Felipe Oliveira", "89012345678", "89012345678", "MAT-3001", "felipe.oliveira@vanguardalog.com.br", "Operador de Empilhadeira", "Galpão & Armazém", "6x1", 440, "06:00", "11:00", "12:00", "14:20", 1, 180),
        (9, 1, 2, "Bruno Carvalho", "90123456789", "90123456789", "MAT-3002", "bruno.carvalho@vanguardalog.com.br", "Conferente de Carga", "Galpão & Armazém", "6x1", 440, "06:00", "11:00", "12:00", "14:20", 1, 300),
        (10, 1, 2, "Diego Pereira", "01234567890", "01234567890", "MAT-3003", "diego.pereira@vanguardalog.com.br", "Operador de Triagem", "Galpão & Armazém", "6x1", 440, "06:00", "11:00", "12:00", "14:20", 1, 0),
        (11, 1, 2, "Thiago Martins", "11223344556", "11223344556", "MAT-3004", "thiago.martins@vanguardalog.com.br", "Operador Logístico", "Galpão & Armazém", "6x1", 440, "14:00", "18:00", "19:00", "22:20", 1, 150),
        (12, 1, 2, "Gabriel Alves", "22334455667", "22334455667", "MAT-3005", "gabriel.alves@vanguardalog.com.br", "Assistente de Almoxarifado", "Galpão & Armazém", "6x1", 440, "14:00", "18:00", "19:00", "22:20", 1, -60),

        # Planejamento & Suporte Corporativo (Escala 5x2)
        (13, 1, 2, "Rafael Barbosa", "33445566778", "33445566778", "MAT-4001", "rafael.barbosa@vanguardalog.com.br", "Analista de Roteirização Sênior", "Planejamento Logístico", "5x2", 480, "08:00", "12:00", "13:00", "17:00", 1, 420),
        (14, 1, 2, "Juliana Fonseca", "44556677889", "44556677889", "MAT-4002", "juliana.fonseca@vanguardalog.com.br", "Analista de Telemetria e Rastreamento", "Planejamento Logístico", "5x2", 480, "08:00", "12:00", "13:00", "17:00", 1, 210),
        (15, 1, 2, "Camila Ribeiro", "55667788990", "55667788990", "MAT-4003", "camila.ribeiro@vanguardalog.com.br", "Controladora de Pátio e Agendamentos", "Planejamento Logístico", "5x2", 480, "08:00", "12:00", "13:00", "17:00", 1, 90),
    ]

    for colab in colaboradores_data:
        cid, emp_id, gestor_id, nome, cpf, pis, mat, email, cargo, dep, escala, jornada, he, hsi, hri, hs, banco, saldo = colab
        colab_params = {
            "cid": cid, "emp_id": emp_id, "gestor_id": gestor_id, "nome": nome, "cpf": cpf,
            "pis": pis, "mat": mat, "email": email, "cargo": cargo, "dep": dep,
            "escala": escala, "jornada": jornada, "he": he, "hsi": hsi, "hri": hri,
            "hs": hs, "banco": banco, "saldo": saldo,
        }
        if conn.execute(text("SELECT id FROM colaboradores WHERE id = :cid;"), {"cid": cid}).first():
            conn.execute(text("""
                UPDATE colaboradores
                SET gestor_id = :gestor_id, nome = :nome, cpf = :cpf, pis = :pis, matricula = :mat, email = :email,
                    cargo = :cargo, departamento = :dep, escala_tipo = :escala, jornada_diaria_minutos = :jornada,
                    horario_entrada = :he, horario_saida_intervalo = :hsi, horario_retorno_intervalo = :hri,
                    horario_saida = :hs, banco_horas_ativo = :banco, saldo_banco_minutos = :saldo
                WHERE id = :cid;
            """), colab_params)
        else:
            conn.execute(text("""
                INSERT INTO colaboradores (
                    id, empresa_id, gestor_id, nome, cpf, pis, matricula, email,
                    cargo, departamento, escala_tipo, jornada_diaria_minutos,
                    horario_entrada, horario_saida_intervalo, horario_retorno_intervalo,
                    horario_saida, banco_horas_ativo, saldo_banco_minutos
                ) VALUES (
                    :cid, :emp_id, :gestor_id, :nome, :cpf, :pis, :mat, :email,
                    :cargo, :dep, :escala, :jornada, :he, :hsi, :hri, :hs, :banco, :saldo
                );
            """), colab_params)

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 4. Assegurar Usuários para os Perfis Principais
    usuarios_demo = [
        (1, "colaborador@kairos.com.br", "colab123", "colaborador"),
        (2, "gestor@kairos.com.br", "gestor123", "gestor"),
        (3, "carlos@kairos.com.br", "carlos123", "colaborador"),
        (4, "lucas.silva@vanguardalog.com.br", "demo123", "colaborador"),
        (8, "felipe.oliveira@vanguardalog.com.br", "demo123", "colaborador"),
        (13, "rafael.barbosa@vanguardalog.com.br", "demo123", "colaborador"),
    ]
    for cid, uemail, upass, urole in usuarios_demo:
        u = conn.execute(text("SELECT id FROM usuarios WHERE email = :email;"), {"email": uemail}).mappings().first()
        if u:
            conn.execute(text("""
                UPDATE usuarios
                SET colaborador_id = :cid, role = :urole, ativo = 1, termo_lgpd_aceito = 1, termo_lgpd_data = :now_iso
                WHERE id = :uid;
            """), {"cid": cid, "urole": urole, "now_iso": now_iso, "uid": u["id"]})
        else:
            conn.execute(text("""
                INSERT INTO usuarios (colaborador_id, email, senha_hash, role, ativo, termo_lgpd_aceito, termo_lgpd_data, criado_em)
                VALUES (:cid, :uemail, :senha_hash, :urole, 1, 1, :now_iso, :now_iso);
            """), {
                "cid": cid,
                "uemail": uemail,
                "senha_hash": SecurityEngine.hash_password(upass),
                "urole": urole,
                "now_iso": now_iso,
            })

    conn.commit()

    # 5. Geração de Marcações Relativas Dinâmicas (T - 14 até hoje T0)
    hoje = datetime.now().date()
    ultimo_hash = Portaria671AFD.GENESIS_HASH
    nsr = 1
    total_marcacoes = 0

    # Histórico de dias úteis recentes (a partir de 2026-11-01 ou T-10)
    # Garante que todo o mês corrente até hoje tenha dados cheios e coerentes
    dias_trabalho = []
    for dias_atras in range(14, 0, -1):
        dt = hoje - timedelta(days=dias_atras)
        dias_trabalho.append(dt)

    def gravar_batida(cid: int, cpf: str, iso_str: str, coletor: str = "01"):
        nonlocal nsr, ultimo_hash, total_marcacoes
        h = Portaria671AFD.calcular_hash_registro_tipo_7(
            nsr=nsr,
            data_hora_marcacao_iso=iso_str,
            cpf=cpf,
            data_hora_gravacao_iso=iso_str,
            tipo_coletor=coletor,
            indicador_conexao="0",
            hash_anterior=ultimo_hash
        )
        conn.execute(text("""
            INSERT INTO marcacoes (
                nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
                tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
                distancia_sede_metros, hash_sha256, hash_anterior
            ) VALUES (
                :nsr, :cid, :cpf, :dh_marcacao, :dh_gravacao,
                :coletor, '0', -23.561414, -46.655881, 5.0, 10.0, :h, :ultimo_hash
            );
        """), {
            "nsr": nsr, "cid": cid, "cpf": cpf, "dh_marcacao": iso_str, "dh_gravacao": iso_str,
            "coletor": coletor, "h": h, "ultimo_hash": ultimo_hash,
        })
        ultimo_hash = h
        nsr += 1
        total_marcacoes += 1

    for dt in dias_trabalho:
        dia_iso = dt.strftime("%Y-%m-%d")
        w = dt.weekday()  # 0=Seg, 4=Sex, 5=Sab, 6=Dom

        # 1. Colaborador 2: Mariana Costa (Gerente de RH / Usuário Padrão do Gestor - 5x2)
        if w in (0, 1, 2, 3, 4):
            # Variações sutis e realistas de horário
            if w == 0:  # Segunda: Pontual com leve saída tardia
                for h_str in ["08:58:00", "12:31:00", "13:30:00", "18:06:00"]:
                    gravar_batida(2, "23456789012", f"{dia_iso}T{h_str}-03:00", "01")
            elif w == 1:  # Terça: Variação de -2 min
                for h_str in ["09:02:00", "12:28:00", "13:32:00", "18:00:00"]:
                    gravar_batida(2, "23456789012", f"{dia_iso}T{h_str}-03:00", "01")
            elif w == 2:  # Quarta: Hora extra autorizada (+45m)
                for h_str in ["09:00:00", "12:30:00", "13:30:00", "18:45:00"]:
                    gravar_batida(2, "23456789012", f"{dia_iso}T{h_str}-03:00", "01")
            elif w == 3:  # Quinta: Leve adiantamento (+7m)
                for h_str in ["08:55:00", "12:30:00", "13:30:00", "18:02:00"]:
                    gravar_batida(2, "23456789012", f"{dia_iso}T{h_str}-03:00", "01")
            elif w == 4:  # Sexta: Fechamento normal
                for h_str in ["09:01:00", "12:35:00", "13:35:00", "18:00:00"]:
                    gravar_batida(2, "23456789012", f"{dia_iso}T{h_str}-03:00", "01")

        # 2. Colaborador 1: Roberto Mendes (Diretor de Operações - 5x2)
        if w in (0, 1, 2, 3, 4):
            for h_str in ["07:58:00", "12:02:00", "13:01:00", "17:15:00"]:
                gravar_batida(1, "12345678901", f"{dia_iso}T{h_str}-03:00", "01")

        # 3. Colaborador 13: Rafael Barbosa (Analista de Roteirização - 5x2)
        if w in (0, 1, 2, 3, 4):
            for h_str in ["08:00:00", "12:00:00", "13:00:00", "17:30:00"]:
                gravar_batida(13, "33445566778", f"{dia_iso}T{h_str}-03:00", "02")

        # 4. Colaborador 8: Felipe Oliveira (Operador de Empilhadeira - 6x1)
        if w != 6:  # Folga somente aos domingos
            for h_str in ["06:00:00", "11:00:00", "12:00:00", "14:20:00"]:
                gravar_batida(8, "89012345678", f"{dia_iso}T{h_str}-03:00", "02")

        # 5. Colaborador 4: Lucas Silva (Motorista Rodoviário - 12x36 em dias pares)
        if dt.day % 2 == 0:
            for h_str in ["07:02:00", "12:00:00", "13:00:00", "19:05:00"]:
                gravar_batida(4, "45678901234", f"{dia_iso}T{h_str}-03:00", "02")

    # Marcações de Hoje (T0): Turno em andamento para a demonstração ao vivo
    hoje_iso = hoje.strftime("%Y-%m-%d")
    batidas_hoje = [
        # Colaborador 2 (Mariana Costa - RH) - Entrada e intervalo já cumpridos hoje
        (2, "23456789012", f"{hoje_iso}T08:59:00-03:00"),
        (2, "23456789012", f"{hoje_iso}T12:30:00-03:00"),
        (2, "23456789012", f"{hoje_iso}T13:30:00-03:00"),
        # Colaborador 1 (Roberto - Diretor)
        (1, "12345678901", f"{hoje_iso}T08:02:00-03:00"),
        (1, "12345678901", f"{hoje_iso}T12:05:00-03:00"),
        (1, "12345678901", f"{hoje_iso}T13:04:00-03:00"),
        # Colaborador 13 (Rafael - Roteirização)
        (13, "33445566778", f"{hoje_iso}T07:55:00-03:00"),
        (13, "33445566778", f"{hoje_iso}T12:01:00-03:00"),
        (13, "33445566778", f"{hoje_iso}T13:00:00-03:00"),
        # Colaborador 8 (Felipe - Empilhadeira)
        (8, "89012345678", f"{hoje_iso}T06:00:00-03:00"),
        (8, "89012345678", f"{hoje_iso}T11:02:00-03:00"),
    ]
    for cid, cpf, b_dh in batidas_hoje:
        gravar_batida(cid, cpf, b_dh, "01")

    # 6. Inserção de Ajustes e Justificativas Realistas (2 Pendentes, 3 Aprovados)
    ontem_iso = (hoje - timedelta(days=1)).strftime("%Y-%m-%d")
    anteontem_iso = (hoje - timedelta(days=2)).strftime("%Y-%m-%d")
    tres_dias_iso = (hoje - timedelta(days=3)).strftime("%Y-%m-%d")

    ajustes_data = [
        # Pendente 1: Lucas Silva (Motorista Rodoviário)
        (4, ontem_iso, "19:00", "INCLUSAO_BATIDA", "Esquecimento de registro de saída após entrega urgente no CD Campinas. Rota concluída e comprovante de tacógrafo anexo.", "Art. 74 § 2º CLT - Ajuste de marcação não registrada", "PENDENTE", None, None),
        
        # Pendente 2: Felipe Oliveira (Operador de Empilhadeira)
        (8, hoje_iso, "11:00", "ABONO_ATESTADO", "Atestado médico de 2 horas para exame de audiometria periódico obrigatório do PCMSO.", "Art. 168 CLT - Exames médicos periódicos e ocupacionais", "PENDENTE", None, None),

        # Aprovado 1: Bruno Carvalho (Conferente de Carga)
        (9, ontem_iso, "17:00", "HORA_EXTRA_AUTORIZADA", "Necessidade imperiosa de serviço para conferência de carga refrigerada perecível com risco de perda.", "Art. 61 CLT - Necessidade imperiosa de serviço / Força maior", "APROVADO", "Mariana Costa - Gerente de RH", f"{ontem_iso} 18:30:00"),

        # Aprovado 2: Rafael Barbosa (Analista de Roteirização)
        (13, anteontem_iso, "18:00", "COMPENSACAO_JORNADA", "Extensão de jornada autorizada para remanejamento de frota devido a interdição na Rodovia Castelo Branco.", "Acordo Coletivo de Banco de Horas", "APROVADO", "Mariana Costa - Gerente de RH", f"{anteontem_iso} 19:10:00"),

        # Aprovado 3: Mariana Costa (Gerente de RH)
        (2, tres_dias_iso, "09:30", "ABONO_ATESTADO", "Comparecimento a audiência judicial trabalhista como preposta da empresa na 14ª Vara de São Paulo.", "Art. 843 § 1º CLT - Preposto em audiência trabalhista", "APROVADO", "Roberto Mendes - Diretor de Operações", f"{tres_dias_iso} 14:00:00"),
    ]

    for aj in ajustes_data:
        cid, dt_aj, hr_aj, tp_aj, just, mot, st, aprov_por, dt_aprov = aj
        conn.execute(text("""
            INSERT INTO ajustes (
                colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                justificativa, motivo_legal, status, aprovado_por, data_aprovacao
            ) VALUES (
                :cid, :dt_aj, :hr_aj, :tp_aj, :just, :mot, :st, :aprov_por, :dt_aprov
            );
        """), {
            "cid": cid, "dt_aj": dt_aj, "hr_aj": hr_aj, "tp_aj": tp_aj,
            "just": just, "mot": mot, "st": st, "aprov_por": aprov_por, "dt_aprov": dt_aprov,
        })

    conn.commit()

    return {
        "status": "success",
        "empresa": "Vanguarda Operações & Soluções Logísticas S/A",
        "cnpj": "19.842.026/0001-99",
        "colaboradores_total": 15,
        "marcacoes_geradas": total_marcacoes,
        "ajustes_pendentes": 2,
        "ajustes_aprovados": 3,
        "periodo": f"{hoje - timedelta(days=14)} a {hoje}"
    }


if __name__ == "__main__":
    resultado = executar_seed_demo()
    print("=" * 60)
    print("  SEED EXECUTIVO DE DEMONSTRAÇÃO CONCLUÍDO COM SUCESSO")
    print("=" * 60)
    for k, v in resultado.items():
        print(f"  {k}: {v}")
    print("=" * 60)
