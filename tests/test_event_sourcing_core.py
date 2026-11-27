"""
Suíte de Testes Automatizados para Event Sourcing & CQRS (ADR-006 / TASK-084).

Valida os 4 pilares:
1. Streams dedicadas e integridade do Event Store.
2. Controle de concorrência otimista (OCC) com disparo de OptimisticConcurrencyError.
3. Snapshots periódicos e hidratação acelerada de agregados.
4. Time Travel e Event Replay para auditoria (Portaria 671) e recálculo retroativo.
"""
import json
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from backend.core.events import (
    AggregateRoot,
    AggregateSnapshot,
    DomainEvent,
    OptimisticConcurrencyError,
)
from backend.database import init_db
from backend.repositories.sql_event_store import SqlEventStoreRepository


@pytest.fixture(autouse=True)
def setup_event_store_db():
    """Garante que as tabelas de event_store existam para a suite de testes."""
    init_db()


class MockPontoAggregate(AggregateRoot):
    """Agregado concreto de teste simulando a jornada de um colaborador."""

    def __init__(self, colaborador_id: int):
        super().__init__(aggregate_type="ColaboradorPonto", aggregate_id=str(colaborador_id))
        self.total_batidas: int = 0
        self.ajustes_aprovados: int = 0
        self.ultima_batida_tipo: Optional[str] = None

    def registrar_batida(self, nsr: int, tipo: str, timestamp: datetime) -> DomainEvent:
        return self.raise_event(
            event_type="BatidaRegistrada",
            payload={"nsr": nsr, "tipo": tipo},
            metadata={"source": "REP-P"},
            ocorrido_em=timestamp
        )

    def aprovar_ajuste(self, ajuste_id: int, motivo: str, timestamp: datetime) -> DomainEvent:
        return self.raise_event(
            event_type="AjusteAprovado",
            payload={"ajuste_id": ajuste_id, "motivo": motivo},
            metadata={"aprovador_id": 99},
            ocorrido_em=timestamp
        )

    def on_batidaregistrada(self, event: DomainEvent) -> None:
        self.total_batidas += 1
        self.ultima_batida_tipo = event.payload.get("tipo")

    def on_ajusteaprovado(self, event: DomainEvent) -> None:
        self.ajustes_aprovados += 1

    def create_snapshot(self) -> AggregateSnapshot:
        return AggregateSnapshot(
            stream_id=self.stream_id,
            version=self.version,
            aggregate_type=self.aggregate_type,
            state_payload={
                "total_batidas": self.total_batidas,
                "ajustes_aprovados": self.ajustes_aprovados,
                "ultima_batida_tipo": self.ultima_batida_tipo
            }
        )

    def restore_from_snapshot(self, snapshot: AggregateSnapshot) -> None:
        payload = snapshot.state_payload
        self.total_batidas = payload.get("total_batidas", 0)
        self.ajustes_aprovados = payload.get("ajustes_aprovados", 0)
        self.ultima_batida_tipo = payload.get("ultima_batida_tipo")


def test_domain_event_imutabilidade():
    """Valida que DomainEvent é estritamente imutável (frozen dataclass)."""
    now = datetime.now(timezone.utc)
    event = DomainEvent(
        stream_id="colaborador-1",
        aggregate_type="Colaborador",
        aggregate_id="1",
        version=1,
        event_type="PontoRegistrado",
        payload={"nsr": 100},
        metadata={"user_id": 1},
        ocorrido_em=now
    )
    with pytest.raises(FrozenInstanceError):
        event.version = 2  # type: ignore


def test_aggregate_root_emissao_e_aplicacao_em_memoria():
    """Valida emissão sequencial de eventos e dispatch dinâmico on_<event_type>."""
    agg = MockPontoAggregate(colaborador_id=101)
    assert agg.stream_id == "ColaboradorPonto-101"
    assert agg.version == 0

    t0 = datetime(2026, 11, 13, 8, 0, tzinfo=timezone.utc)
    agg.registrar_batida(nsr=1, tipo="ENTRADA", timestamp=t0)
    assert agg.version == 1
    assert agg.total_batidas == 1
    assert agg.ultima_batida_tipo == "ENTRADA"

    t1 = datetime(2026, 11, 13, 12, 0, tzinfo=timezone.utc)
    agg.registrar_batida(nsr=2, tipo="SAIDA_INTERVALO", timestamp=t1)
    assert agg.version == 2
    assert agg.total_batidas == 2
    assert agg.ultima_batida_tipo == "SAIDA_INTERVALO"

    uncommitted = agg.get_uncommitted_events()
    assert len(uncommitted) == 2
    assert uncommitted[0].version == 1
    assert uncommitted[1].version == 2


def test_event_store_append_and_read_stream():
    """Valida gravação e leitura cronológica no SqlEventStoreRepository."""
    repo = SqlEventStoreRepository()
    stream_id = f"ColaboradorPonto-202-{int(datetime.now().timestamp() * 1000)}"

    agg = MockPontoAggregate(colaborador_id=202)
    agg.stream_id = stream_id

    t0 = datetime(2026, 11, 13, 8, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 11, 13, 17, 0, tzinfo=timezone.utc)
    agg.registrar_batida(nsr=10, tipo="ENTRADA", timestamp=t0)
    agg.registrar_batida(nsr=11, tipo="SAIDA", timestamp=t1)

    # Persiste a partir da versão 0 esperada
    repo.append_to_stream(
        stream_id=agg.stream_id,
        events=agg.get_uncommitted_events(),
        expected_version=0
    )
    agg.clear_uncommitted_events()

    # Lê a stream do banco e valida
    events = repo.read_stream(stream_id=agg.stream_id)
    assert len(events) == 2
    assert events[0].version == 1
    assert events[0].payload["nsr"] == 10
    assert events[1].version == 2
    assert events[1].payload["nsr"] == 11


def test_event_store_optimistic_concurrency_control():
    """Valida detecção de colisão de versão (OCC) disparando OptimisticConcurrencyError."""
    repo = SqlEventStoreRepository()
    stream_id = f"ColaboradorPonto-303-{int(datetime.now().timestamp() * 1000)}"

    agg = MockPontoAggregate(colaborador_id=303)
    agg.stream_id = stream_id

    t0 = datetime(2026, 11, 13, 8, 0, tzinfo=timezone.utc)
    agg.registrar_batida(nsr=1, tipo="ENTRADA", timestamp=t0)
    repo.append_to_stream(stream_id=agg.stream_id, events=agg.get_uncommitted_events(), expected_version=0)
    agg.clear_uncommitted_events()

    # Tentativa de gravar esperando versão 0 (quando o banco já está na versão 1)
    agg_concorrente = MockPontoAggregate(colaborador_id=303)
    agg_concorrente.stream_id = stream_id
    agg_concorrente.registrar_batida(nsr=2, tipo="ENTRADA_DUPLICADA", timestamp=t0)

    with pytest.raises(OptimisticConcurrencyError) as exc_info:
        repo.append_to_stream(
            stream_id=stream_id,
            events=agg_concorrente.get_uncommitted_events(),
            expected_version=0  # Errado! O banco já está na versão 1
        )

    assert exc_info.value.stream_id == stream_id
    assert exc_info.value.expected_version == 0
    assert exc_info.value.actual_version == 1


def test_event_store_time_travel():
    """Valida reconstituição do estado em um momento específico do tempo (Time Travel)."""
    repo = SqlEventStoreRepository()
    stream_id = f"ColaboradorPonto-404-{int(datetime.now().timestamp() * 1000)}"

    agg = MockPontoAggregate(colaborador_id=404)
    agg.stream_id = stream_id

    dia1 = datetime(2026, 11, 10, 8, 0, tzinfo=timezone.utc)
    dia2 = datetime(2026, 11, 11, 8, 0, tzinfo=timezone.utc)
    dia3 = datetime(2026, 11, 12, 8, 0, tzinfo=timezone.utc)

    agg.registrar_batida(nsr=101, tipo="ENTRADA", timestamp=dia1)
    agg.registrar_batida(nsr=102, tipo="ENTRADA", timestamp=dia2)
    agg.registrar_batida(nsr=103, tipo="ENTRADA", timestamp=dia3)

    repo.append_to_stream(stream_id=agg.stream_id, events=agg.get_uncommitted_events(), expected_version=0)

    # Time Travel: recuperar apenas eventos até o fim do Dia 2
    corte_temporal = datetime(2026, 11, 11, 23, 59, 59, tzinfo=timezone.utc)
    events_ate_dia2 = repo.read_stream(stream_id=agg.stream_id, to_timestamp=corte_temporal)

    assert len(events_ate_dia2) == 2
    assert events_ate_dia2[-1].payload["nsr"] == 102

    # Hidrata um novo agregado com a visão do Dia 2
    agg_historico = MockPontoAggregate(colaborador_id=404)
    agg_historico.hydrate(events_ate_dia2)
    assert agg_historico.total_batidas == 2
    assert agg_historico.version == 2


def test_snapshots_e_hidratacao_acelerada():
    """Valida salvamento de snapshot e hidratação com snapshot + eventos incrementais."""
    repo = SqlEventStoreRepository()
    stream_id = f"ColaboradorPonto-505-{int(datetime.now().timestamp() * 1000)}"

    agg = MockPontoAggregate(colaborador_id=505)
    agg.stream_id = stream_id

    t_base = datetime(2026, 11, 1, 8, 0, tzinfo=timezone.utc)
    for i in range(5):
        agg.registrar_batida(nsr=1000 + i, tipo="ENTRADA", timestamp=t_base + timedelta(days=i))

    repo.append_to_stream(stream_id=agg.stream_id, events=agg.get_uncommitted_events(), expected_version=0)
    agg.clear_uncommitted_events()
    assert agg.version == 5

    # Cria e salva snapshot na versão 5
    snapshot = agg.create_snapshot()
    repo.save_snapshot(snapshot)

    # Adiciona mais 2 eventos após o snapshot (versões 6 e 7)
    agg.aprovar_ajuste(ajuste_id=1, motivo="Esquecimento", timestamp=t_base + timedelta(days=5))
    agg.registrar_batida(nsr=1005, tipo="SAIDA", timestamp=t_base + timedelta(days=6))
    repo.append_to_stream(stream_id=agg.stream_id, events=agg.get_uncommitted_events(), expected_version=5)
    agg.clear_uncommitted_events()

    # Hidratação rápida: busca o snapshot mais recente + apenas eventos version > 5
    latest_snapshot = repo.get_latest_snapshot(stream_id)
    assert latest_snapshot is not None
    assert latest_snapshot.version == 5
    assert latest_snapshot.state_payload["total_batidas"] == 5

    incremental_events = repo.read_stream(stream_id=stream_id, from_version=latest_snapshot.version + 1)
    assert len(incremental_events) == 2

    # Novo agregado reconstruído
    rebuilt_agg = MockPontoAggregate(colaborador_id=505)
    rebuilt_agg.hydrate(events=incremental_events, snapshot=latest_snapshot)

    assert rebuilt_agg.version == 7
    assert rebuilt_agg.total_batidas == 6  # 5 do snapshot + 1 incremental
    assert rebuilt_agg.ajustes_aprovados == 1
    assert rebuilt_agg.ultima_batida_tipo == "SAIDA"


def test_streams_independentes_entre_agregados():
    """Valida que cada agregado possui sua stream isolada sem colisão mútua."""
    repo = SqlEventStoreRepository()
    stream_a = f"ColaboradorPonto-A-{int(datetime.now().timestamp() * 1000)}"
    stream_b = f"ColaboradorPonto-B-{int(datetime.now().timestamp() * 1000)}"

    agg_a = MockPontoAggregate(colaborador_id=1)
    agg_a.stream_id = stream_a
    agg_b = MockPontoAggregate(colaborador_id=2)
    agg_b.stream_id = stream_b

    t = datetime.now(timezone.utc)
    agg_a.registrar_batida(nsr=1, tipo="ENTRADA", timestamp=t)
    agg_b.registrar_batida(nsr=1, tipo="ENTRADA", timestamp=t)

    # Ambos gravam na versão esperada 0 em suas streams independentes
    repo.append_to_stream(stream_id=stream_a, events=agg_a.get_uncommitted_events(), expected_version=0)
    repo.append_to_stream(stream_id=stream_b, events=agg_b.get_uncommitted_events(), expected_version=0)

    events_a = repo.read_stream(stream_id=stream_a)
    events_b = repo.read_stream(stream_id=stream_b)

    assert len(events_a) == 1
    assert len(events_b) == 1
    assert events_a[0].stream_id == stream_a
    assert events_b[0].stream_id == stream_b


def test_event_store_postgres_serializes_jsonb_params():
    """Garante que append_to_stream e save_snapshot serializam JSON para texto no PostgreSQL (evita erro dict do psycopg2)."""
    class _SpyPostgresCursor:
        def __init__(self):
            self.executed = []

        def execute(self, sql, params=None):
            if params is not None:
                for p in params:
                    if isinstance(p, dict):
                        raise TypeError("can't adapt type 'dict'")
            self.executed.append((sql, params))
            return self

        def fetchone(self):
            return {"current_version": 0}

    class _FakePostgresConn:
        _is_postgres = True

        def __init__(self):
            self.cursor_obj = _SpyPostgresCursor()

        def cursor(self):
            return self.cursor_obj

        def commit(self):
            pass

        def close(self):
            pass

    fake_conn = _FakePostgresConn()
    repo = SqlEventStoreRepository(conn=fake_conn)
    stream_id = "Ferias-999"
    payload = {"motivo": "Férias aprovadas", "dias": 15}
    metadata = {"origem": "RH"}
    state_payload = {"status": "APROVADO", "observação": "Ok"}

    event = DomainEvent(
        stream_id=stream_id,
        aggregate_type="Ferias",
        aggregate_id="999",
        version=1,
        event_type="FeriasAprovadas",
        payload=payload,
        metadata=metadata,
        ocorrido_em=datetime(2026, 11, 27, 14, 0, tzinfo=timezone.utc),
    )
    repo.append_to_stream(stream_id, [event], expected_version=0)
    repo.save_snapshot(
        AggregateSnapshot(
            stream_id=stream_id,
            version=1,
            aggregate_type="Ferias",
            state_payload=state_payload,
        )
    )

    insert_event_params = fake_conn.cursor_obj.executed[1][1]
    assert isinstance(insert_event_params[5], str)
    assert isinstance(insert_event_params[6], str)
    assert json.loads(insert_event_params[5]) == payload
    assert json.loads(insert_event_params[6]) == metadata

    insert_snapshot_params = fake_conn.cursor_obj.executed[2][1]
    assert isinstance(insert_snapshot_params[3], str)
    assert json.loads(insert_snapshot_params[3]) == state_payload
