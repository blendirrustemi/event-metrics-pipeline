from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field

from events_pipeline import AggregatedMetrics, run_pipeline


DATA_FILE = Path(__file__).resolve().parents[1] / "HomeAssignmentEvents.jsonl"


class MetricsResponse(BaseModel):
    service: str
    minute: datetime
    request_count: int
    avg_latency_ms: Optional[float] = Field(default=None)
    error_rate: Optional[float] = Field(default=None)


class MetricsRepository:
    def __init__(self, metrics: list[AggregatedMetrics]) -> None:
        self._metrics = metrics

    def query(
        self,
        service: Optional[str],
        start: Optional[datetime],
        end: Optional[datetime],
    ) -> list[AggregatedMetrics]:
        results = self._metrics

        if service:
            service_normalized = service.strip().lower()
            results = [m for m in results if m.service == service_normalized]

        if start:
            results = [m for m in results if m.minute >= start]

        if end:
            results = [m for m in results if m.minute <= end]

        return results


def _load_repository() -> MetricsRepository:
    if not DATA_FILE.exists():
        raise RuntimeError(f"Data file not found at {DATA_FILE}")

    _, metrics = run_pipeline(
        input_path=DATA_FILE,
    )
    return MetricsRepository(metrics)


def get_repository(request: Request) -> MetricsRepository:
    return request.app.state.metrics_repository


router = APIRouter()


@router.get("/metrics", response_model=list[MetricsResponse])
def get_metrics(
    service: Optional[str] = Query(
        default=None,
        description="Filter by service name (e.g. 'checkout').",
    ),
    from_ts: Optional[datetime] = Query(
        default=None,
        description="Start of interval (inclusive, ISO 8601).",
        alias="from",
    ),
    to_ts: Optional[datetime] = Query(
        default=None,
        description="End of interval (inclusive, ISO 8601).",
        alias="to",
    ),
    repo: MetricsRepository = Depends(get_repository),
) -> list[MetricsResponse]:
    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(status_code=400, detail="'from' must be <= 'to'")

    metrics = repo.query(service=service, start=from_ts, end=to_ts)
    return [
        MetricsResponse(
            service=m.service,
            minute=m.minute,
            request_count=m.request_count,
            avg_latency_ms=m.avg_latency_ms,
            error_rate=m.error_rate,
        )
        for m in metrics
    ]


def create_app(repository: MetricsRepository | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.metrics_repository = repository if repository is not None else _load_repository()
        yield

    application = FastAPI(title="Events Metrics API", lifespan=lifespan)
    application.include_router(router)
    return application


app = create_app()
