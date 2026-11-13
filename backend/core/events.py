"""
Módulo Core de Event Sourcing & CQRS (ADR-006).

Define os contratos fundamentais, dataclasses imutáveis, protocolos de inversão
de dependência (DIP) e classes base para o Core Transacional do Kairós.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, List, Optional, Protocol, Sequence, runtime_checkable


@dataclass(frozen=True)
class DomainEvent:
    """
    Contrato base imutável para todos os eventos de domínio do Kairós.
    Representa um fato consumado que não pode ser alterado ou destruído.
    """
    stream_id: str
    aggregate_type: str
    aggregate_id: str
    version: int
    event_type: str
    payload: dict[str, Any]
    metadata: dict[str, Any]
    ocorrido_em: datetime
    registrado_em: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class AggregateSnapshot:
    """
    Snapshot periódico de estado consolidado de um AggregateRoot.
    Utilizado para acelerar a hidratação de agregados com histórico extenso.
    """
    stream_id: str
    version: int
    aggregate_type: str
    state_payload: dict[str, Any]
    criado_em: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class OptimisticConcurrencyError(Exception):
    """
    Lançada quando a versão esperada de uma stream colide com a versão persistida,
    garantindo que comandos concorrentes não sobrescrevam fatos (OCC).
    """
    def __init__(self, stream_id: str, expected_version: int, actual_version: int):
        super().__init__(
            f"Conflito de concorrência na stream '{stream_id}': "
            f"versão esperada={expected_version}, versão encontrada={actual_version}."
        )
        self.stream_id = stream_id
        self.expected_version = expected_version
        self.actual_version = actual_version


@runtime_checkable
class EventStorePort(Protocol):
    """
    Porta de Saída (DIP) para o Event Store (Fonte Primária da Verdade).
    Desacopla o domínio de implementações concretas (PostgreSQL, SQLite, EventStoreDB).
    """
    def append_to_stream(
        self,
        stream_id: str,
        events: Sequence[DomainEvent],
        expected_version: int
    ) -> None:
        """
        Persiste uma lista de eventos atômica e sequencialmente em uma stream.
        Lança OptimisticConcurrencyError se a versão esperada divergir.
        """
        ...

    def read_stream(
        self,
        stream_id: str,
        from_version: int = 1,
        to_version: Optional[int] = None,
        to_timestamp: Optional[datetime] = None
    ) -> List[DomainEvent]:
        """
        Lê eventos de uma stream ordenados por versão.
        Suporta Time Travel via filtro de versão final ou timestamp factual.
        """
        ...

    def load_stream(self, stream_id: str) -> tuple[List[DomainEvent], int]:
        """Carrega todos os eventos da stream e retorna (eventos, versao_atual)."""
        ...


@runtime_checkable
class SnapshotStorePort(Protocol):
    """
    Porta de Saída (DIP) para o armazenamento de snapshots periódicos de agregados.
    """
    def save_snapshot(self, snapshot: AggregateSnapshot) -> None:
        """Persiste um novo snapshot consolidado do agregado."""
        ...

    def get_latest_snapshot(self, stream_id: str) -> Optional[AggregateSnapshot]:
        """Retorna o snapshot de maior versão persistido para a stream."""
        ...


class AggregateRoot:
    """
    Classe base para raízes de agregação do Core Transacional.
    Gerencia o ciclo de vida da stream, versionamento estrito e aplicação de eventos.
    """
    def __init__(self, aggregate_type: str, aggregate_id: str):
        self.aggregate_type: str = aggregate_type
        self.aggregate_id: str = str(aggregate_id)
        self.stream_id: str = f"{aggregate_type}-{aggregate_id}"
        self.version: int = 0
        self._uncommitted_events: list[DomainEvent] = []

    def raise_event(
        self,
        event_type: str,
        payload: dict[str, Any],
        metadata: Optional[dict[str, Any]] = None,
        ocorrido_em: Optional[datetime] = None
    ) -> DomainEvent:
        """
        Emite um novo fato de domínio, incrementa a versão da stream,
        aplica a mutação interna e enfileira o evento para persistência.
        """
        self.version += 1
        now_utc = datetime.now(timezone.utc)
        event = DomainEvent(
            stream_id=self.stream_id,
            aggregate_type=self.aggregate_type,
            aggregate_id=self.aggregate_id,
            version=self.version,
            event_type=event_type,
            payload=payload,
            metadata=metadata or {},
            ocorrido_em=ocorrido_em or now_utc,
            registrado_em=now_utc
        )
        self.apply(event)
        self._uncommitted_events.append(event)
        return event

    def apply(self, event: DomainEvent) -> None:
        """
        Aplica a mutação de estado em memória refletindo o evento ocorrido.
        Invoca dinamicamente o método de convenção `on_<event_type_em_minusculas>`.
        """
        handler_name = f"on_{event.event_type.lower()}"
        handler = getattr(self, handler_name, None)
        if callable(handler):
            handler(event)

    def hydrate(
        self,
        events: Sequence[DomainEvent],
        snapshot: Optional[AggregateSnapshot] = None
    ) -> None:
        """
        Hidrata o agregado a partir do snapshot mais recente + eventos posteriores.
        Garante reconstrução de estado determinística a partir da Fonte da Verdade.
        """
        if snapshot:
            self.restore_from_snapshot(snapshot)
            self.version = snapshot.version

        for event in events:
            self.version = event.version
            self.apply(event)

        self._uncommitted_events.clear()

    def load_from_history(self, events: Sequence[DomainEvent]) -> None:
        """Alias para `hydrate(events)` seguindo convenção alternativa de Event Sourcing."""
        self.hydrate(events)

    def restore_from_snapshot(self, snapshot: AggregateSnapshot) -> None:
        """
        Restaura atributos de estado interno a partir do snapshot.
        Subclasses devem sobrescrever para desserializar seu estado específico.
        """
        pass

    def create_snapshot(self) -> AggregateSnapshot:
        """
        Serializa o estado atual do agregado para geração de snapshot.
        Subclasses devem implementar este método.
        """
        raise NotImplementedError("Subclasses de AggregateRoot devem implementar create_snapshot()")

    def get_uncommitted_events(self) -> list[DomainEvent]:
        """Retorna os eventos gerados em memória e ainda não persistidos."""
        return list(self._uncommitted_events)

    def clear_uncommitted_events(self) -> None:
        """Limpa a lista de eventos pendentes após persistência bem-sucedida."""
        self._uncommitted_events.clear()

    def mark_changes_as_committed(self) -> None:
        """Alias para `clear_uncommitted_events()` compatível com convenção DDD clássica."""
        self.clear_uncommitted_events()
