from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

from dateutil import parser as dt_parser
from dateutil import tz

from .models import CleanEvent, RawEvent


def normalize_timestamp(value: str) -> datetime | None:
    try:
        parsed = dt_parser.isoparse(value)
    except (TypeError, ValueError):
        return None

    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(tz.UTC)

    return parsed.replace(microsecond=0)


def normalize_non_empty_string(value: object) -> str | None:
    if not isinstance(value, str):
        return None

    normalized = value.strip().lower()
    return normalized or None


def coerce_optional_int(value: object, min_value: int | None = None) -> int | None:
    coerced: object = value
    if isinstance(coerced, (float, str)):
        try:
            coerced = int(coerced)
        except (TypeError, ValueError):
            return None

    if not isinstance(coerced, int):
        return None

    if min_value is not None and coerced < min_value:
        return None

    return coerced


def to_clean_event(raw: RawEvent) -> CleanEvent | None:
    timestamp = normalize_timestamp(raw.timestamp)
    if timestamp is None:
        return None

    service = normalize_non_empty_string(raw.service)
    event_type = normalize_non_empty_string(raw.event_type)
    if service is None or event_type is None:
        return None

    return CleanEvent(
        event_id=raw.event_id,
        timestamp=timestamp,
        service=service,
        event_type=event_type,
        latency_ms=coerce_optional_int(raw.latency_ms, min_value=0),
        status_code=coerce_optional_int(raw.status_code),
        user_id=raw.user_id if isinstance(raw.user_id, str) else None,
    )


def clean_events(raw_events: Iterable[RawEvent]) -> list[CleanEvent]:
    cleaned: list[CleanEvent] = []
    for raw_event in raw_events:
        clean_event = to_clean_event(raw_event)
        if clean_event is not None:
            cleaned.append(clean_event)
    return cleaned
