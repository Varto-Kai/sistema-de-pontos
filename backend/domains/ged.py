"""
Domínio Core de Assinaturas Eletrônicas & Ciclo de Vida do Envelope (ADR-006 / TASK-100).
Implementa o agregado Event-Sourced `EnvelopeAssinaturaAggregate` com suporte a múltiplos
signatários, papéis (EMITENTE, ASSINANTE_PRINCIPAL, TESTEMUNHA), validação de OTP e recusa formal.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
from typing import Any, Dict, List, Optional

from ..core.events import AggregateRoot, DomainEvent
from ..core.exceptions import BusinessRuleError, DomainError


@dataclass
class SignatarioState:
    ordem: int
    papel: str
    nome: str
    email: str
    cpf: str
    status: str = "PENDENTE"
    colaborador_id: Optional[int] = None
    token_jwt_hash: Optional[str] = None
    otp_hash: Optional[str] = None
    otp_expira_em: Optional[str] = None
    otp_tentativas: int = 0
    otp_ultimo_reenvio: Optional[str] = None
    assinado_em: Optional[str] = None
    recusado_em: Optional[str] = None
    motivo_recusa: Optional[str] = None
    ip_assinatura: Optional[str] = None
    user_agent_assinatura: Optional[str] = None


class EnvelopeAssinaturaAggregate(AggregateRoot):
    """
    Agregado Event-Sourced de Envelope de Assinatura.
    Stream ID: `ged_envelope-{envelope_uuid_ou_id}`
    """

    def __init__(self, envelope_id: str):
        super().__init__(aggregate_type="ged_envelope", aggregate_id=str(envelope_id))
        self.envelope_id = str(envelope_id)
        self.titulo: str = ""
        self.categoria: str = "GERAL"
        self.status: str = "CRIADO"
        self.empresa_id: int = 1
        self.criado_por_usuario_id: int = 1
        self.documento_original_id: Optional[int] = None
        self.documento_assinado_id: Optional[int] = None
        self.hash_sha256_original: Optional[str] = None
        self.hash_sha256_lacrado: Optional[str] = None
        self.codigo_validacao: Optional[str] = None
        self.prazo_limite: Optional[str] = None
        self.signatarios: Dict[str, SignatarioState] = {}  # chave: cpf_limpo
        self.ordem_atual: int = 1
        self.motivo_cancelamento: Optional[str] = None
        self.criado_em: Optional[str] = None
        self.concluido_em: Optional[str] = None
        self.cancelado_em: Optional[str] = None

    # -------------------------------------------------------------
    # Comandos de Negócio
    # -------------------------------------------------------------

    def criar_envelope(
        self,
        titulo: str,
        categoria: str,
        empresa_id: int,
        criado_por_usuario_id: int,
        documento_original_id: int,
        hash_sha256_original: str,
        signatarios: List[Dict[str, Any]],
        prazo_limite: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status != "CRIADO" and self.version > 0:
            raise BusinessRuleError("Envelope já foi criado previamente nesta stream.")

        if not titulo or not titulo.strip():
            raise BusinessRuleError("O título do envelope é obrigatório.")
        if not signatarios:
            raise BusinessRuleError("O envelope deve possuir pelo menos um signatário.")

        cpfs_vistos = set()
        signatarios_payload = []
        for s in signatarios:
            cpf_limpo = "".join(filter(str.isdigit, str(s.get("cpf", ""))))
            if len(cpf_limpo) != 11:
                raise BusinessRuleError(f"CPF inválido para o signatário '{s.get('nome')}'.")
            if cpf_limpo in cpfs_vistos:
                raise BusinessRuleError(f"Signatário com CPF {cpf_limpo} duplicado no mesmo envelope.")
            cpfs_vistos.add(cpf_limpo)
            signatarios_payload.append({
                "ordem": int(s.get("ordem", 1)),
                "papel": str(s.get("papel", "ASSINANTE_PRINCIPAL")).upper(),
                "nome": str(s.get("nome", "")).strip(),
                "email": str(s.get("email", "")).strip().lower(),
                "cpf": cpf_limpo,
                "colaborador_id": s.get("colaborador_id"),
            })

        self.raise_event(
            event_type="EnvelopeCriadoEvent",
            payload={
                "envelope_id": self.envelope_id,
                "titulo": titulo.strip(),
                "categoria": categoria.strip().upper(),
                "empresa_id": empresa_id,
                "criado_por_usuario_id": criado_por_usuario_id,
                "documento_original_id": documento_original_id,
                "hash_sha256_original": hash_sha256_original,
                "prazo_limite": prazo_limite,
                "signatarios": signatarios_payload,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    def emitir_otp(
        self,
        cpf: str,
        otp_hash: str,
        expira_em_iso: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status in ("CONCLUIDO", "CANCELADO", "EXPIRADO"):
            raise BusinessRuleError(f"Não é possível emitir OTP para envelope em estado '{self.status}'.")

        cpf_limpo = "".join(filter(str.isdigit, str(cpf)))
        if cpf_limpo not in self.signatarios:
            raise BusinessRuleError(f"Signatário com CPF {cpf_limpo} não encontrado neste envelope.")

        sig = self.signatarios[cpf_limpo]
        if sig.status == "ASSINADO":
            raise BusinessRuleError("Este signatário já concluiu a assinatura.")
        if sig.status == "RECUSADO":
            raise BusinessRuleError("Este signatário já recusou formalmente a assinatura.")

        self.raise_event(
            event_type="TokenOtpEmitidoEvent",
            payload={
                "envelope_id": self.envelope_id,
                "cpf": cpf_limpo,
                "otp_hash": otp_hash,
                "expira_em": expira_em_iso,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    def confirmar_assinatura(
        self,
        cpf: str,
        ip: str,
        user_agent: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status in ("CONCLUIDO", "CANCELADO", "EXPIRADO"):
            raise BusinessRuleError(f"Envelope indisponível para assinatura (status={self.status}).")

        cpf_limpo = "".join(filter(str.isdigit, str(cpf)))
        if cpf_limpo not in self.signatarios:
            raise BusinessRuleError(f"Signatário com CPF {cpf_limpo} não pertence a este envelope.")

        sig = self.signatarios[cpf_limpo]
        if sig.status == "ASSINADO":
            raise BusinessRuleError("Assinatura já realizada anteriormente por este signatário.")
        if sig.status == "RECUSADO":
            raise BusinessRuleError("Signatário registrou recusa formal prévia.")

        self.raise_event(
            event_type="AssinaturaConfirmadaEvent",
            payload={
                "envelope_id": self.envelope_id,
                "cpf": cpf_limpo,
                "ip": ip,
                "user_agent": user_agent,
                "assinado_em": datetime.now(timezone.utc).isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    def registrar_recusa(
        self,
        cpf: str,
        motivo_recusa: str,
        ip: str,
        user_agent: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status in ("CONCLUIDO", "CANCELADO", "EXPIRADO"):
            raise BusinessRuleError(f"Envelope indisponível para registro de recusa (status={self.status}).")

        if not motivo_recusa or len(motivo_recusa.strip()) < 5:
            raise BusinessRuleError("A justificativa de recusa é obrigatória (mínimo de 5 caracteres).")

        cpf_limpo = "".join(filter(str.isdigit, str(cpf)))
        if cpf_limpo not in self.signatarios:
            raise BusinessRuleError(f"Signatário com CPF {cpf_limpo} não pertence a este envelope.")

        sig = self.signatarios[cpf_limpo]
        if sig.status == "ASSINADO":
            raise BusinessRuleError("Não é possível recusar um documento já assinado.")

        self.raise_event(
            event_type="AssinaturaRecusadaEvent",
            payload={
                "envelope_id": self.envelope_id,
                "cpf": cpf_limpo,
                "motivo_recusa": motivo_recusa.strip(),
                "ip": ip,
                "user_agent": user_agent,
                "recusado_em": datetime.now(timezone.utc).isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    def concluir_envelope(
        self,
        documento_assinado_id: int,
        hash_sha256_lacrado: str,
        codigo_validacao: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status == "CONCLUIDO":
            return

        # Verifica se todos os signatários que não recusaram assinaram
        todos_concluidos = all(
            s.status in ("ASSINADO", "RECUSADO") for s in self.signatarios.values()
        )
        if not todos_concluidos:
            raise BusinessRuleError("Nem todos os signatários completaram o fluxo de assinatura ou recusa.")

        self.raise_event(
            event_type="ManifestoGeradoEvent",
            payload={
                "envelope_id": self.envelope_id,
                "documento_assinado_id": documento_assinado_id,
                "hash_sha256_lacrado": hash_sha256_lacrado,
                "codigo_validacao": codigo_validacao,
                "concluido_em": datetime.now(timezone.utc).isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    def cancelar_envelope(
        self,
        motivo: str,
        usuario_id: int,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.status == "CONCLUIDO":
            raise BusinessRuleError("Envelopes já concluídos e lacrados não podem ser cancelados.")
        if self.status == "CANCELADO":
            return

        self.raise_event(
            event_type="EnvelopeCanceladoEvent",
            payload={
                "envelope_id": self.envelope_id,
                "motivo": motivo.strip(),
                "cancelado_por_usuario_id": usuario_id,
                "cancelado_em": datetime.now(timezone.utc).isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(timezone.utc),
        )

    # -------------------------------------------------------------
    # Handlers Internos de Event Sourcing (`on_<event_type>`)
    # -------------------------------------------------------------

    def on_envelopecriadoevent(self, event: DomainEvent) -> None:
        p = event.payload
        self.titulo = p["titulo"]
        self.categoria = p["categoria"]
        self.empresa_id = p["empresa_id"]
        self.criado_por_usuario_id = p["criado_por_usuario_id"]
        self.documento_original_id = p["documento_original_id"]
        self.hash_sha256_original = p["hash_sha256_original"]
        self.prazo_limite = p.get("prazo_limite")
        self.status = "PENDENTE"
        self.criado_em = event.ocorrido_em.isoformat()
        self.signatarios = {}
        for s in p["signatarios"]:
            self.signatarios[s["cpf"]] = SignatarioState(
                ordem=s["ordem"],
                papel=s["papel"],
                nome=s["nome"],
                email=s["email"],
                cpf=s["cpf"],
                colaborador_id=s.get("colaborador_id"),
            )

    def on_tokenotpemitidoevent(self, event: DomainEvent) -> None:
        p = event.payload
        cpf = p["cpf"]
        if cpf in self.signatarios:
            self.signatarios[cpf].otp_hash = p["otp_hash"]
            self.signatarios[cpf].otp_expira_em = p["expira_em"]
            self.signatarios[cpf].otp_tentativas = 0
            self.signatarios[cpf].otp_ultimo_reenvio = event.ocorrido_em.isoformat()
            if self.status == "PENDENTE":
                self.status = "EM_ANDAMENTO"

    def on_assinaturaconfirmadaevent(self, event: DomainEvent) -> None:
        p = event.payload
        cpf = p["cpf"]
        if cpf in self.signatarios:
            sig = self.signatarios[cpf]
            sig.status = "ASSINADO"
            sig.assinado_em = p["assinado_em"]
            sig.ip_assinatura = p["ip"]
            sig.user_agent_assinatura = p["user_agent"]

    def on_assinaturarecusadaevent(self, event: DomainEvent) -> None:
        p = event.payload
        cpf = p["cpf"]
        if cpf in self.signatarios:
            sig = self.signatarios[cpf]
            sig.status = "RECUSADO"
            sig.motivo_recusa = p["motivo_recusa"]
            sig.recusado_em = p["recusado_em"]
            sig.ip_assinatura = p["ip"]
            sig.user_agent_assinatura = p["user_agent"]

    def on_manifestogeradoevent(self, event: DomainEvent) -> None:
        p = event.payload
        self.documento_assinado_id = p["documento_assinado_id"]
        self.hash_sha256_lacrado = p["hash_sha256_lacrado"]
        self.codigo_validacao = p["codigo_validacao"]
        self.concluido_em = p["concluido_em"]
        self.status = "CONCLUIDO"

    def on_envelopecanceladoevent(self, event: DomainEvent) -> None:
        p = event.payload
        self.motivo_cancelamento = p["motivo"]
        self.cancelado_em = p["cancelado_em"]
        self.status = "CANCELADO"
