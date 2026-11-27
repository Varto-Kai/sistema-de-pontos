"""Testes unitários de regressão para envio de e-mail SMTP e geração de links de frontend."""
from unittest.mock import MagicMock, patch
import pytest

from backend.adapters.email_sender import ConsoleEmailSenderAdapter, SMTPEmailSenderAdapter
from backend.domains.admissoes import CriarAdmissaoRequest, criar_admissao_dominio
from backend.domains.identidade import obter_url_base_frontend


class _FakeAdmissoesRepo:
    def obter_empresa_padrao(self) -> dict:
        return {"id": 1, "razao_social": "Kairós Teste"}

    def criar_processo_admissao(self, dados: dict) -> dict:
        return {"id": 42, **dados, "status": "AGUARDANDO_CANDIDATO"}

    def registrar_auditoria_lgpd(self, **kwargs) -> None:
        return None


def test_smtp_enviar_notificacao_chama_throttle_e_envia_email():
    adapter = SMTPEmailSenderAdapter(
        host="smtp.empresa.com.br",
        port=587,
        user="bot@empresa.com.br",
        password="secret",
        sender_from="noreply@empresa.com.br",
        use_tls=True,
        max_per_second=1000,
    )
    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    with patch("backend.adapters.email_sender.smtplib.SMTP", mock_smtp_cls), patch.object(
        adapter, "_throttle", wraps=adapter._throttle
    ) as throttle_spy:
        ok = adapter.enviar_notificacao(
            destinatario="colaborador@empresa.com.br",
            assunto="Teste Kairós",
            mensagem="Mensagem de notificação.",
        )

    assert ok is True
    throttle_spy.assert_called_once()
    mock_smtp_cls.assert_called_once_with("smtp.empresa.com.br", 587, timeout=15)
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("bot@empresa.com.br", "secret")
    mock_server.sendmail.assert_called_once()


def test_smtp_enviar_email_convite_envia_link_e_retorna_true():
    adapter = SMTPEmailSenderAdapter(
        host="smtp.empresa.com.br",
        port=587,
        user="bot@empresa.com.br",
        password="secret",
        sender_from="noreply@empresa.com.br",
        use_tls=True,
        max_per_second=1000,
    )
    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    with patch("backend.adapters.email_sender.smtplib.SMTP", mock_smtp_cls), patch.object(
        adapter, "_throttle", wraps=adapter._throttle
    ) as throttle_spy:
        ok = adapter.enviar_email_convite(
            destinatario="novo@empresa.com.br",
            nome="Novo Colaborador",
            link_onboarding="https://ponto.empresa.com.br/onboarding?token=abc",
            expira_em_horas=48,
        )

    assert ok is True
    throttle_spy.assert_called_once()
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("bot@empresa.com.br", "secret")
    mock_server.sendmail.assert_called_once()


def test_obter_url_base_frontend_comportamento_por_ambiente(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("FRONTEND_BASE_URL", raising=False)
    assert obter_url_base_frontend() == "http://localhost:5173"

    monkeypatch.setenv("FRONTEND_BASE_URL", "https://ponto.empresa.com.br/")
    assert obter_url_base_frontend() == "https://ponto.empresa.com.br"

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("FRONTEND_BASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="FRONTEND_BASE_URL"):
        obter_url_base_frontend()


def test_criar_admissao_envia_link_completo_no_email(monkeypatch):
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://ponto.empresa.com.br")
    email_sender = ConsoleEmailSenderAdapter()
    req = CriarAdmissaoRequest(
        nome_candidato="Carlos Silva",
        email_candidato="carlos.silva@empresa.com.br",
        cargo="Analista de Ponto",
        data_inicio_prevista="2026-12-01",
    )

    out = criar_admissao_dominio(
        req=req,
        user={"id": 1, "role": "admin"},
        repo=_FakeAdmissoesRepo(),
        email_sender=email_sender,
    )

    expected_link = f"https://ponto.empresa.com.br/admissao/{out['token']}"
    assert out["link_candidato"] == expected_link
    assert len(email_sender.sent_emails) == 1
    assert email_sender.sent_emails[0]["link_onboarding"] == expected_link
