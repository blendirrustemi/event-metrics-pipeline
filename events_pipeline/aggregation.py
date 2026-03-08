from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime

from .models import AggregatedMetrics, CleanEvent


def _minute_bucket(timestamp: datetime) -> datetime:
    return timestamp.replace(second=0, microsecond=0)


def _is_error_status(status_code: int) -> bool:
    return not (200 <= status_code <= 299)


def aggregate_metrics(events: Iterable[CleanEvent]) -> list[AggregatedMetrics]:
    buckets: dict[tuple[str, datetime], list[CleanEvent]] = defaultdict(list)
    for event in events:
        key = (event.service, _minute_bucket(event.timestamp))
        buckets[key].append(event)

    aggregates: list[AggregatedMetrics] = []
    for (service, minute), bucket_events in buckets.items():
        request_count = len(bucket_events)

        latencies = [event.latency_ms for event in bucket_events if isinstance(event.latency_ms, int)]
        avg_latency_ms = float(sum(latencies) / len(latencies)) if latencies else None

        status_codes = [event.status_code for event in bucket_events if isinstance(event.status_code, int)]
        error_rate = None
        if status_codes:
            error_count = sum(1 for code in status_codes if _is_error_status(code))
            error_rate = error_count / len(status_codes)

        aggregates.append(
            AggregatedMetrics(
                service=service,
                minute=minute,
                request_count=request_count,
                avg_latency_ms=avg_latency_ms,
                error_rate=error_rate,
            )
        )

    aggregates.sort(key=lambda metric: (metric.service, metric.minute))
    return aggregates
