"""
Adaptador Concreto de Persistência SQL para Event Sourcing & Snapshots (ADR-006 & ADR-008).

Implementa `EventStorePort` e `SnapshotStorePort` sobre PostgreSQL
utilizando SQLAlchemy Core (`text()`, parâmetros nomeados e `mappings()`).
"""
import json
from datetime import datetime, timezone
from typing import Any, List, Optional, Sequence

from sqlalchemy import text

from ..core.events import (
    AggregateSnapshot,
    DomainEvent,
    EventStorePort,
    OptimisticConcurrencyError,
    SnapshotStorePort,
)
from .base import SqlRepositoryBase


class SqlEventStoreRepository(SqlRepositoryBase, EventStorePort, SnapshotStorePort):
    """
    Repositório SQL unificado de Event Store e Snapshots.
    Suporta concorrência otimista (OCC), isolamento por stream e Time Travel.
    """

    def __init__(self, conn=None):
        super().__init__(conn=conn)

    @staticmethod
    def _parse_json(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value
        if isinstance(value, str):
            try:
                return json.loads(value)
            except Exception:
                return {}
        return {}

    @staticmethod
    def _parse_timestamp(value: Any) -> datetime:
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            return value
        if isinstance(value, str):
            try:
                clean_str = value.replace("Z", "+00:00")
                dt = datetime.fromisoformat(clean_str)
                if dt.tzinfo is None:
                    return dt.replace(tzinfo=timezone.utc)
                return dt
            except Exception:
                return datetime.now(timezone.utc)
        return datetime.now(timezone.utc)

    def append_to_stream(
        self,
        stream_id: str,
        events: Sequence[DomainEvent],
        expected_version: int
    ) -> None:
        """Persiste eventos na stream com verificação estrita de OCC."""
        if not events:
            return

        with self._session(write=True) as (conn, _):
            current_version = conn.execute(
                text("SELECT COALESCE(MAX(version), 0) AS current_version FROM event_store WHERE stream_id = :stream_id"),
                {"stream_id": stream_id},
            ).scalar_one()

            if current_version != expected_version:
                raise OptimisticConcurrencyError(
                    stream_id=stream_id,
                    expected_version=expected_version,
                    actual_version=current_version,
                )

            for event in events:
                payload_data = json.dumps(event.payload, ensure_ascii=False)
                metadata_data = json.dumps(event.metadata, ensure_ascii=False)
                ocorrido_dt = event.ocorrido_em
                registrado_dt = event.registrado_em

                try:
                    conn.execute(
                        text("""
                            INSERT INTO event_store (
                                stream_id, aggregate_type, aggregate_id, version,
                                event_type, payload, metadata, ocorrido_em, registrado_em
                            )
                            VALUES (
                                :stream_id, :aggregate_type, :aggregate_id, :version,
                                :event_type, CAST(:payload AS JSONB), CAST(:metadata AS JSONB),
                                :ocorrido_em, :registrado_em
                            )
                        """),
                        {
                            "stream_id": event.stream_id,
                            "aggregate_type": event.aggregate_type,
                            "aggregate_id": event.aggregate_id,
                            "version": event.version,
                            "event_type": event.event_type,
                            "payload": payload_data,
                            "metadata": metadata_data,
                            "ocorrido_em": ocorrido_dt,
                            "registrado_em": registrado_dt,
                        },
                    )
                except Exception as exc:
                    err_msg = str(exc).lower()
                    if "unique" in err_msg or "duplicate" in err_msg or "uq_event_store_stream_version" in err_msg:
                        raise OptimisticConcurrencyError(
                            stream_id=stream_id,
                            expected_version=expected_version,
                            actual_version=event.version,
                        ) from exc
                    raise

    def read_stream(
        self,
        stream_id: str,
        from_version: int = 1,
        to_version: Optional[int] = None,
        to_timestamp: Optional[datetime] = None
    ) -> List[DomainEvent]:
        """Lê eventos de uma stream ordenados por versão com suporte a Time Travel."""
        with self._session(write=False) as (conn, _):
            query = [
                "SELECT stream_id, aggregate_type, aggregate_id, version, event_type, payload, metadata, ocorrido_em, registrado_em",
                "FROM event_store",
                "WHERE stream_id = :stream_id AND version >= :from_version",
            ]
            params: dict[str, Any] = {"stream_id": stream_id, "from_version": from_version}

            if to_version is not None:
                query.append("AND version <= :to_version")
                params["to_version"] = to_version

            if to_timestamp is not None:
                query.append("AND ocorrido_em <= :to_timestamp")
                params["to_timestamp"] = to_timestamp

            query.append("ORDER BY version ASC")
            rows = conn.execute(text(" ".join(query)), params).mappings().all()

            domain_events: List[DomainEvent] = []
            for row in rows:
                r = dict(row)
                domain_events.append(
                    DomainEvent(
                        stream_id=r["stream_id"],
                        aggregate_type=r["aggregate_type"],
                        aggregate_id=r["aggregate_id"],
                        version=r["version"],
                        event_type=r["event_type"],
                        payload=self._parse_json(r["payload"]),
                        metadata=self._parse_json(r["metadata"]),
                        ocorrido_em=self._parse_timestamp(r["ocorrido_em"]),
                        registrado_em=self._parse_timestamp(r["registrado_em"]),
                    )
                )
            return domain_events

    def load_stream(self, stream_id: str) -> tuple[List[DomainEvent], int]:
        """Carrega todos os eventos da stream e determina a versão atual."""
        events = self.read_stream(stream_id)
        current_version = events[-1].version if events else 0
        return events, current_version

    def save_snapshot(self, snapshot: AggregateSnapshot) -> None:
        """Persiste um snapshot de agregado."""
        with self._session(write=True) as (conn, _):
            state_data = json.dumps(snapshot.state_payload, ensure_ascii=False)
            conn.execute(
                text("""
                    INSERT INTO aggregate_snapshots (stream_id, version, aggregate_type, state_payload, criado_em)
                    VALUES (:stream_id, :version, :aggregate_type, CAST(:state_payload AS JSONB), :criado_em)
                    ON CONFLICT (stream_id, version) DO UPDATE SET
                        state_payload = EXCLUDED.state_payload,
                        criado_em = EXCLUDED.criado_em
                """),
                {
                    "stream_id": snapshot.stream_id,
                    "version": snapshot.version,
                    "aggregate_type": snapshot.aggregate_type,
                    "state_payload": state_data,
                    "criado_em": snapshot.criado_em,
                },
            )

    def get_latest_snapshot(self, stream_id: str) -> Optional[AggregateSnapshot]:
        """Retorna o snapshot mais recente de uma stream."""
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT stream_id, version, aggregate_type, state_payload, criado_em
                    FROM aggregate_snapshots
                    WHERE stream_id = :stream_id
                    ORDER BY version DESC
                    LIMIT 1
                """),
                {"stream_id": stream_id},
            ).mappings().first()
            if not row:
                return None

            r = dict(row)
            return AggregateSnapshot(
                stream_id=r["stream_id"],
                version=r["version"],
                aggregate_type=r["aggregate_type"],
                state_payload=self._parse_json(r["state_payload"]),
                criado_em=self._parse_timestamp(r["criado_em"]),
            )
