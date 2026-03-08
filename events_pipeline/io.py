from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from .models import AggregatedMetrics, CleanEvent


def write_cleaned_events(events: Iterable[CleanEvent], output_path: Path) -> None:
    with output_path.open("w", encoding="utf-8") as output_handle:
        for event in events:
            serialized = asdict(event)
            serialized["timestamp"] = event.timestamp.isoformat()
            output_handle.write(json.dumps(serialized) + "\n")


def write_metrics(metrics: Iterable[AggregatedMetrics], output_path: Path) -> None:
    with output_path.open("w", encoding="utf-8") as output_handle:
        for metric in metrics:
            serialized = asdict(metric)
            serialized["minute"] = metric.minute.isoformat()
            output_handle.write(json.dumps(serialized) + "\n")
