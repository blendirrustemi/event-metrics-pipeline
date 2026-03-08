from datetime import datetime, timezone
from io import StringIO

from events_pipeline.pipeline import aggregate_metrics, clean_events, load_raw_events


def test_load_and_clean_events_skips_invalid_rows() -> None:
    buffer = StringIO(
        '\n'
        '{"event_id": "ok1", "timestamp": "2025-01-12T10:00:00Z", "service": "checkout", "event_type": "request_completed", "latency_ms": 100, "status_code": 200}\n'
        '{"event_id": "missing_ts", "service": "checkout"}\n'
        'not-a-json\n'
        '{"event_id": "bad_ts", "timestamp": "not-a-timestamp", "service": "checkout", "event_type": "request_completed"}\n'
        '{"event_id": "ok2", "timestamp": "2025-01-12T10:01:00+00:00", "service": "payments", "event_type": "request_completed", "latency_ms": -5, "status_code": 500}\n'
    )

    raw = list(load_raw_events(buffer))
    cleaned = clean_events(raw)

    assert len(cleaned) == 2
    ids = {e.event_id for e in cleaned}
    assert ids == {"ok1", "ok2"}

    ev2 = next(e for e in cleaned if e.event_id == "ok2")
    assert ev2.latency_ms is None
    assert ev2.status_code == 500


def test_aggregate_metrics_computes_expected_values() -> None:
    buffer = StringIO(
        '{"event_id": "e1", "timestamp": "2025-01-12T10:00:10Z", "service": "checkout", "event_type": "request_completed", "latency_ms": 100, "status_code": 200}\n'
        '{"event_id": "e2", "timestamp": "2025-01-12T10:00:20Z", "service": "checkout", "event_type": "request_completed", "latency_ms": 300, "status_code": 500}\n'
        '{"event_id": "e3", "timestamp": "2025-01-12T10:01:00Z", "service": "checkout", "event_type": "request_completed", "latency_ms": 200, "status_code": 200}\n'
    )

    raw = list(load_raw_events(buffer))
    cleaned = clean_events(raw)
    metrics = aggregate_metrics(cleaned)

    assert len(metrics) == 2

    m1 = next(m for m in metrics if m.minute == datetime(2025, 1, 12, 10, 0, tzinfo=timezone.utc))
    assert m1.request_count == 2
    assert m1.avg_latency_ms == 200.0
    assert m1.error_rate == 0.5

    m2 = next(m for m in metrics if m.minute == datetime(2025, 1, 12, 10, 1, tzinfo=timezone.utc))
    assert m2.request_count == 1
    assert m2.avg_latency_ms == 200.0
    assert m2.error_rate == 0.0

