"""
Camada Interface Adapters — Adaptadores Concretos de Saída de E-mail (`EmailSenderPort`).

Implementa:
1. `ConsoleEmailSenderAdapter`: Padrão para desenvolvimento e testes (formata banner no stdout/log).
2. `SMTPEmailSenderAdapter`: Produção via `smtplib` + STARTTLS com controle de vazão (throttling de 25 envios/s).
"""
import os
import time
import logging
import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional

logger = logging.getLogger("kairos.email")


class ConsoleEmailSenderAdapter:
    """
    Adaptador de desenvolvimento e testes que formata o convite no console
    e mantém registro em memória (`sent_emails`) para inspeção em testes automatizados.
    """

    def __init__(self):
        self.sent_emails: List[Dict[str, Any]] = []

    def enviar_email_convite(
        self, destinatario: str, nome: str, link_onboarding: str, expira_em_horas: int
    ) -> bool:
        banner = (
            "\n" + "=" * 72 + "\n"
            "  [KAIRÓS IAM - CONVITE DE ONBOARDING CORPORATIVO]\n"
            + "-" * 72 + "\n"
            f"  Destinatário : {nome} <{destinatario}>\n"
            f"  Validade     : {expira_em_horas} horas\n"
            f"  Link Ativação: {link_onboarding}\n"
            + "=" * 72
        )
        print(banner)
        logger.info(banner)
        self.sent_emails.append({
            "destinatario": destinatario,
            "nome": nome,
            "link_onboarding": link_onboarding,
            "expira_em_horas": expira_em_horas,
        })
        return True

    def enviar_notificacao(
        self, destinatario: str, assunto: str, mensagem: str, dados_adicionais: Optional[Dict[str, Any]] = None
    ) -> bool:
        banner = (
            "\n" + "=" * 72 + "\n"
            "  [KAIRÓS NOTIFICAÇÃO - COMUNICAÇÃO DE RH & COMPLIANCE]\n"
            + "-" * 72 + "\n"
            f"  Destinatário : {destinatario}\n"
            f"  Assunto      : {assunto}\n"
            f"  Mensagem     : {mensagem}\n"
            + "=" * 72
        )
        print(banner)
        logger.info(banner)
        self.sent_emails.append({
            "destinatario": destinatario,
            "assunto": assunto,
            "mensagem": mensagem,
            "dados_adicionais": dados_adicionais or {},
        })
        return True


class SMTPEmailSenderAdapter:
    """
    Adaptador SMTP de produção com suporte a STARTTLS e throttling (padrão: 25 e-mails/segundo)
    para evitar bloqueios em provedores de relais corporativos.
    """

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        password: str | None = None,
        sender_from: str | None = None,
        use_tls: bool = True,
        max_per_second: int = 25,
    ):
        self.host = host or os.getenv("SMTP_HOST", "localhost")
        self.port = int(port or os.getenv("SMTP_PORT", "587"))
        self.user = user if user is not None else os.getenv("SMTP_USER", "")
        self.password = password if password is not None else os.getenv("SMTP_PASSWORD", "")
        self.sender_from = sender_from or os.getenv("SMTP_FROM", "noreply@kairos.intranet")
        self.use_tls = use_tls if os.getenv("SMTP_USE_TLS") is None else os.getenv("SMTP_USE_TLS", "true").lower() == "true"
        self.max_per_second = max(1, max_per_second)
        self._min_interval = 1.0 / self.max_per_second
        self._lock = threading.Lock()
        self._last_sent_ts = 0.0

    def _throttle(self) -> None:
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_sent_ts
            if elapsed < self._min_interval:
                time.sleep(self._min_interval - elapsed)
            self._last_sent_ts = time.monotonic()

    def enviar_email_convite(
        self, destinatario: str, nome: str, link_onboarding: str, expira_em_horas: int
    ) -> bool:
        self._throttle()

        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Kairós REP-P — Convite de Ativação de Conta Corporativa"
        msg["From"] = self.sender_from
        msg["To"] = destinatario

        texto = (
            f"Olá, {nome}!\n\n"
            f"Você foi convidado(a) para ativar seu acesso ao sistema Kairós de Gestão de Jornada (Portaria MTP 671/2021).\n"
            f"Acesse o link abaixo para definir sua senha pessoal e confirmar o termo de ciência LGPD:\n\n"
            f"{link_onboarding}\n\n"
            f"Atenção: Este link é individual, de uso único e expira em {expira_em_horas} horas.\n"
        )
        html = (
            f"<html><body style='font-family: sans-serif; color: #0f172a;'>"
            f"<h2 style='color: #FF4800;'>Kairós — Ativação de Acesso</h2>"
            f"<p>Olá, <strong>{nome}</strong>!</p>"
            f"<p>Você recebeu um convite para configurar sua credencial de acesso ao sistema Kairós (REP-P).</p>"
            f"<p><a href='{link_onboarding}' style='display:inline-block;padding:12px 24px;background:#FF4800;color:#fff;text-decoration:none;border-radius:8px;font-weight:bold;'>Ativar Minha Conta</a></p>"
            f"<p style='font-size:12px;color:#64748b;'>Ou copie o link: {link_onboarding}<br/>"
            f"Validade: {expira_em_horas} horas (uso único).</p>"
            f"</body></html>"
        )

        msg.attach(MIMEText(texto, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))

        try:
            with smtplib.SMTP(self.host, self.port, timeout=15) as server:
                if self.use_tls:
                    server.starttls()
                if self.user and self.password:
                    server.login(self.user, self.password)
                server.sendmail(self.sender_from, [destinatario], msg.as_string())
            return True
        except Exception as exc:
            logger.error(f"Falha ao enviar e-mail SMTP para {destinatario}: {exc}")
            return False

    def enviar_notificacao(
        self, destinatario: str, assunto: str, mensagem: str, dados_adicionais: Optional[Dict[str, Any]] = None
    ) -> bool:
        self._wait_throttle()
        msg = MIMEMultipart("alternative")
        msg["Subject"] = assunto
        msg["From"] = self.sender_from
        msg["To"] = destinatario

        html = (
            f"<html><body style='font-family: sans-serif; color: #0f172a;'>"
            f"<h2 style='color: #17352A;'>Kairós — Notificação Oficial</h2>"
            f"<p>{mensagem}</p>"
            f"</body></html>"
        )
        msg.attach(MIMEText(mensagem, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))

        try:
            with smtplib.SMTP(self.host, self.port, timeout=15) as server:
                if self.use_tls:
                    server.starttls()
                if self.user and self.password:
                    server.login(self.user, self.password)
                server.sendmail(self.sender_from, [destinatario], msg.as_string())
            return True
        except Exception as exc:
            logger.error(f"Falha ao enviar e-mail de notificação SMTP para {destinatario}: {exc}")
            return False
