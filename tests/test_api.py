from datetime import datetime, timezone
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from api.main import MetricsRepository, create_app
from events_pipeline import AggregatedMetrics


@pytest.fixture
def repository() -> MetricsRepository:
    metrics: list[AggregatedMetrics] = [
        AggregatedMetrics(
            service="checkout",
            minute=datetime(2025, 1, 12, 10, 0, tzinfo=timezone.utc),
            request_count=10,
            avg_latency_ms=150.0,
            error_rate=0.1,
        ),
        AggregatedMetrics(
            service="payments",
            minute=datetime(2025, 1, 12, 10, 0, tzinfo=timezone.utc),
            request_count=5,
            avg_latency_ms=220.0,
            error_rate=0.4,
        ),
    ]
    return MetricsRepository(metrics)


@pytest.fixture
def client(repository: MetricsRepository) -> Iterator[TestClient]:
    app = create_app(repository=repository)
    with TestClient(app) as test_client:
        yield test_client


def test_get_metrics_filters_by_service(client: TestClient) -> None:
    response = client.get("/metrics", params={"service": "checkout"})
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["service"] == "checkout"


def test_get_metrics_validates_time_range(client: TestClient) -> None:
    response = client.get(
        "/metrics",
        params={
            "from": "2025-01-12T11:00:00Z",
            "to": "2025-01-12T10:00:00Z",
        },
    )
    assert response.status_code == 400
