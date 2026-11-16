"""
Testes unitários e de integração do Core de Assinaturas Eletrônicas GED (TASK-100).
Testa máquina de estados imutável via Event Sourcing (EnvelopeAssinaturaAggregate),
emissão de OTP, confirmação com metadados e recusa formal com justificativa.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import pytest

from backend.core.exceptions import BusinessRuleError
from backend.domains.ged import EnvelopeAssinaturaAggregate


def test_fluxo_completo_envelope_event_sourcing():
    envelope = EnvelopeAssinaturaAggregate(envelope_id="env-test-001")
    assert envelope.status == "CRIADO"
    assert envelope.version == 0

    # 1. Criar envelope com 2 signatários (Colaborador e Gestor)
    envelope.criar_envelope(
        titulo="Advertência Disciplinar - Atrasos Reincidentes",
        categoria="DISCIPLINAR",
        empresa_id=1,
        criado_por_usuario_id=1,
        documento_original_id=10,
        hash_sha256_original="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        signatarios=[
            {
                "ordem": 1,
                "papel": "ASSINANTE_PRINCIPAL",
                "nome": "Victor Lacerda",
                "email": "colaborador@tangerino.com.br",
                "cpf": "123.456.789-01",
                "colaborador_id": 1,
            },
            {
                "ordem": 2,
                "papel": "EMITENTE",
                "nome": "Mariana Costa",
                "email": "gestor@tangerino.com.br",
                "cpf": "234.567.890-12",
                "colaborador_id": 2,
            },
        ],
        prazo_limite=(datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
    )

    uncommitted = envelope.get_uncommitted_events()
    assert len(uncommitted) == 1
    assert uncommitted[0].event_type == "EnvelopeCriadoEvent"
    assert envelope.status == "PENDENTE"
    assert len(envelope.signatarios) == 2

    # 2. Emitir OTP para o primeiro signatário
    otp_hash = hashlib.sha256("123456".encode()).hexdigest()
    expira_em = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    envelope.emitir_otp(cpf="12345678901", otp_hash=otp_hash, expira_em_iso=expira_em)

    assert envelope.status == "EM_ANDAMENTO"
    assert envelope.signatarios["12345678901"].otp_hash == otp_hash

    # 3. Confirmar assinatura do primeiro signatário
    envelope.confirmar_assinatura(
        cpf="12345678901",
        ip="189.40.12.55",
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    )
    assert envelope.signatarios["12345678901"].status == "ASSINADO"

    # Tentativa de assinar novamente deve falhar
    with pytest.raises(BusinessRuleError, match="Assinatura já realizada"):
        envelope.confirmar_assinatura(
            cpf="12345678901",
            ip="189.40.12.55",
            user_agent="Mozilla/5.0",
        )

    # 4. Segundo signatário confirma assinatura
    envelope.confirmar_assinatura(
        cpf="23456789012",
        ip="201.17.88.10",
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X)",
    )
    assert envelope.signatarios["23456789012"].status == "ASSINADO"

    # 5. Concluir envelope e gerar manifesto
    envelope.concluir_envelope(
        documento_assinado_id=11,
        hash_sha256_lacrado="a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3",
        codigo_validacao="VAL-2026-X89B",
    )
    assert envelope.status == "CONCLUIDO"
    assert envelope.codigo_validacao == "VAL-2026-X89B"


def test_recusa_formal_de_assinatura():
    envelope = EnvelopeAssinaturaAggregate(envelope_id="env-test-recusa")
    envelope.criar_envelope(
        titulo="Suspensão Disciplinar",
        categoria="DISCIPLINAR",
        empresa_id=1,
        criado_por_usuario_id=1,
        documento_original_id=20,
        hash_sha256_original="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        signatarios=[
            {
                "ordem": 1,
                "papel": "ASSINANTE_PRINCIPAL",
                "nome": "Carlos Rocha",
                "email": "carlos@tangerino.com.br",
                "cpf": "34567890123",
            }
        ],
    )

    # Justificativa curta demais deve falhar
    with pytest.raises(BusinessRuleError, match="mínimo de 5 caracteres"):
        envelope.registrar_recusa(
            cpf="34567890123",
            motivo_recusa="não",
            ip="127.0.0.1",
            user_agent="TestRunner",
        )

    # Recusa válida com justificativa
    envelope.registrar_recusa(
        cpf="34567890123",
        motivo_recusa="Não concordo com os dias apontados como falta injustificada.",
        ip="127.0.0.1",
        user_agent="TestRunner",
    )

    assert envelope.signatarios["34567890123"].status == "RECUSADO"
    assert "Não concordo" in envelope.signatarios["34567890123"].motivo_recusa

    # Pode ser concluído com registro de recusa
    envelope.concluir_envelope(
        documento_assinado_id=21,
        hash_sha256_lacrado="b5bea41b6c623f7c09f1bf24dcae58ebab3c0cdd90ad966bc43a45b4447d12f",
        codigo_validacao="VAL-RECUSA-001",
    )
    assert envelope.status == "CONCLUIDO"


def test_reidratacao_deterministica_a_partir_de_eventos():
    """Valida o princípio de Event Sourcing: reconstituir o agregado a partir de seus eventos passados."""
    envelope = EnvelopeAssinaturaAggregate(envelope_id="env-stream-replay")
    envelope.criar_envelope(
        titulo="Termo Banco de Horas",
        categoria="TRABALHISTA_GERAL",
        empresa_id=1,
        criado_por_usuario_id=1,
        documento_original_id=30,
        hash_sha256_original="1111111111111111111111111111111111111111111111111111111111111111",
        signatarios=[
            {"ordem": 1, "papel": "ASSINANTE_PRINCIPAL", "nome": "Lucas Silva", "email": "lucas@email.com", "cpf": "45678901234"}
        ],
    )
    envelope.confirmar_assinatura(
        cpf="45678901234",
        ip="10.0.0.1",
        user_agent="Chrome/Test",
    )
    envelope.concluir_envelope(
        documento_assinado_id=31,
        hash_sha256_lacrado="2222222222222222222222222222222222222222222222222222222222222222",
        codigo_validacao="VAL-REPLAY-999",
    )

    eventos = envelope.get_uncommitted_events()
    assert len(eventos) == 3

    # Hidratar nova instância vazia com a lista de eventos
    clone = EnvelopeAssinaturaAggregate(envelope_id="env-stream-replay")
    assert clone.status == "CRIADO"
    clone.hydrate(eventos)

    assert clone.status == "CONCLUIDO"
    assert clone.titulo == "Termo Banco de Horas"
    assert clone.signatarios["45678901234"].status == "ASSINADO"
    assert clone.codigo_validacao == "VAL-REPLAY-999"
