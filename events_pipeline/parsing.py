from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, TextIO

from .models import RawEvent


def parse_raw_event(line: str) -> RawEvent | None:
    try:
        payload: Any = json.loads(line)
    except json.JSONDecodeError:
        return None

    if not isinstance(payload, dict):
        return None

    event_id = payload.get("event_id")
    if not isinstance(event_id, str):
        return None

    timestamp = payload.get("timestamp")
    if not isinstance(timestamp, str):
        return None

    return RawEvent(
        event_id=event_id,
        timestamp=timestamp,
        service=payload.get("service"),
        event_type=payload.get("event_type"),
        latency_ms=payload.get("latency_ms"),
        status_code=payload.get("status_code"),
        user_id=payload.get("user_id"),
    )


def load_raw_events(handle: TextIO) -> Iterator[RawEvent]:
    for raw_line in handle:
        line = raw_line.strip()
        if not line:
            continue

        raw_event = parse_raw_event(line)
        if raw_event is not None:
            yield raw_event
