"""
Adaptador Concreto de Persistência SQL para Event Sourcing & Snapshots (ADR-006).

Implementa `EventStorePort` e `SnapshotStorePort` sobre PostgreSQL 16 e SQLite
utilizando o cursor unificado `SQLAlchemyCompatCursor` do `backend.database`.
"""
import json
from datetime import datetime, timezone
from typing import Any, List, Optional, Sequence

from ..core.events import (
    AggregateSnapshot,
    DomainEvent,
    EventStorePort,
    OptimisticConcurrencyError,
    SnapshotStorePort,
)
from ..database import get_connection


class SqlEventStoreRepository(EventStorePort, SnapshotStorePort):
    """
    Repositório SQL unificado de Event Store e Snapshots.
    Suporta concorrência otimista (OCC), isolamento por stream e Time Travel.
    """

    def __init__(self, conn=None):
        self._conn = conn

    def _acquire_conn(self):
        if self._conn is not None:
            return self._conn, False
        return get_connection(), True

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
                # Trata formatos ISO comuns ('2026-11-13T09:00:00' ou '2026-11-13 09:00:00')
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
        """
        Persiste eventos na stream com verificação estrita de OCC.
        """
        if not events:
            return

        conn, should_close = self._acquire_conn()
        try:
            cursor = conn.cursor()

            # 1. Determina a versão atual da stream
            cursor.execute(
                "SELECT COALESCE(MAX(version), 0) as current_version FROM event_store WHERE stream_id = ?",
                (stream_id,)
            )
            row = cursor.fetchone()
            current_version = row["current_version"] if row else 0

            # 2. Valida concorrência otimista (OCC)
            if current_version != expected_version:
                raise OptimisticConcurrencyError(
                    stream_id=stream_id,
                    expected_version=expected_version,
                    actual_version=current_version
                )

            # 3. Insere sequencialmente os eventos
            is_postgres = getattr(conn, "_is_postgres", False)
            for event in events:
                payload_data = event.payload if is_postgres else json.dumps(event.payload, ensure_ascii=False)
                metadata_data = event.metadata if is_postgres else json.dumps(event.metadata, ensure_ascii=False)
                ocorrido_str = event.ocorrido_em.isoformat()
                registrado_str = event.registrado_em.isoformat()

                try:
                    cursor.execute(
                        """
                        INSERT INTO event_store (
                            stream_id, aggregate_type, aggregate_id, version,
                            event_type, payload, metadata, ocorrido_em, registrado_em
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            event.stream_id,
                            event.aggregate_type,
                            event.aggregate_id,
                            event.version,
                            event.event_type,
                            payload_data,
                            metadata_data,
                            ocorrido_str,
                            registrado_str
                        )
                    )
                except Exception as exc:
                    # Captura violação de unicidade concorrente (IntegrityError / UNIQUE constraint)
                    err_msg = str(exc).lower()
                    if "unique" in err_msg or "duplicate" in err_msg or "uq_event_store_stream_version" in err_msg:
                        raise OptimisticConcurrencyError(
                            stream_id=stream_id,
                            expected_version=expected_version,
                            actual_version=event.version
                        ) from exc
                    raise

            conn.commit()
        finally:
            if should_close:
                conn.close()

    def read_stream(
        self,
        stream_id: str,
        from_version: int = 1,
        to_version: Optional[int] = None,
        to_timestamp: Optional[datetime] = None
    ) -> List[DomainEvent]:
        """
        Lê eventos de uma stream ordenados por versão com suporte a Time Travel.
        """
        conn, should_close = self._acquire_conn()
        try:
            cursor = conn.cursor()
            query = [
                "SELECT stream_id, aggregate_type, aggregate_id, version, event_type, payload, metadata, ocorrido_em, registrado_em",
                "FROM event_store",
                "WHERE stream_id = ? AND version >= ?"
            ]
            params = [stream_id, from_version]

            if to_version is not None:
                query.append("AND version <= ?")
                params.append(to_version)

            if to_timestamp is not None:
                query.append("AND ocorrido_em <= ?")
                params.append(to_timestamp.isoformat())

            query.append("ORDER BY version ASC")
            sql = " ".join(query)

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()

            domain_events: List[DomainEvent] = []
            for row in rows:
                event = DomainEvent(
                    stream_id=row["stream_id"],
                    aggregate_type=row["aggregate_type"],
                    aggregate_id=row["aggregate_id"],
                    version=row["version"],
                    event_type=row["event_type"],
                    payload=self._parse_json(row["payload"]),
                    metadata=self._parse_json(row["metadata"]),
                    ocorrido_em=self._parse_timestamp(row["ocorrido_em"]),
                    registrado_em=self._parse_timestamp(row["registrado_em"])
                )
                domain_events.append(event)

            return domain_events
        finally:
            if should_close:
                conn.close()

    def load_stream(self, stream_id: str) -> tuple[List[DomainEvent], int]:
        """Carrega todos os eventos da stream e determina a versão atual."""
        events = self.read_stream(stream_id)
        current_version = events[-1].version if events else 0
        return events, current_version

    def save_snapshot(self, snapshot: AggregateSnapshot) -> None:
        """
        Persiste um snapshot de agregado.
        """
        conn, should_close = self._acquire_conn()
        try:
            cursor = conn.cursor()
            is_postgres = getattr(conn, "_is_postgres", False)
            state_data = snapshot.state_payload if is_postgres else json.dumps(snapshot.state_payload, ensure_ascii=False)
            criado_str = snapshot.criado_em.isoformat()

            cursor.execute(
                """
                INSERT INTO aggregate_snapshots (stream_id, version, aggregate_type, state_payload, criado_em)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(stream_id, version) DO UPDATE SET
                    state_payload = EXCLUDED.state_payload,
                    criado_em = EXCLUDED.criado_em
                """,
                (
                    snapshot.stream_id,
                    snapshot.version,
                    snapshot.aggregate_type,
                    state_data,
                    criado_str
                )
            )
            conn.commit()
        finally:
            if should_close:
                conn.close()

    def get_latest_snapshot(self, stream_id: str) -> Optional[AggregateSnapshot]:
        """
        Retorna o snapshot mais recente de uma stream.
        """
        conn, should_close = self._acquire_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT stream_id, version, aggregate_type, state_payload, criado_em
                FROM aggregate_snapshots
                WHERE stream_id = ?
                ORDER BY version DESC
                LIMIT 1
                """,
                (stream_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            return AggregateSnapshot(
                stream_id=row["stream_id"],
                version=row["version"],
                aggregate_type=row["aggregate_type"],
                state_payload=self._parse_json(row["state_payload"]),
                criado_em=self._parse_timestamp(row["criado_em"])
            )
        finally:
            if should_close:
                conn.close()
