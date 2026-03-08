from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class RawEvent:
    """Representation of a single raw event as read from JSONL."""

    event_id: str
    timestamp: str
    service: Optional[str]
    event_type: Optional[str]
    latency_ms: Optional[int]
    status_code: Optional[int]
    user_id: Optional[str]


@dataclass(frozen=True)
class CleanEvent:
    """Validated and normalized event."""

    event_id: str
    timestamp: datetime
    service: str
    event_type: str
    latency_ms: Optional[int]
    status_code: Optional[int]
    user_id: Optional[str]


@dataclass(frozen=True)
class AggregatedMetrics:
    """Aggregated metrics for a service and minute bucket."""

    service: str
    minute: datetime
    request_count: int
    avg_latency_ms: Optional[float]
    error_rate: Optional[float]

