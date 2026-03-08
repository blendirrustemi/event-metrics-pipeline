from __future__ import annotations

from pathlib import Path
from typing import Optional

from .aggregation import aggregate_metrics
from .cleaning import clean_events
from .io import write_cleaned_events, write_metrics
from .models import AggregatedMetrics, CleanEvent
from .parsing import load_raw_events


def run_pipeline(
    input_path: Path,
    cleaned_output_path: Optional[Path] = None,
    metrics_output_path: Optional[Path] = None,
) -> tuple[list[CleanEvent], list[AggregatedMetrics]]:
    with input_path.open("r", encoding="utf-8") as handle:
        raw_events = list(load_raw_events(handle))

    cleaned = clean_events(raw_events)
    metrics = aggregate_metrics(cleaned)

    if cleaned_output_path is not None:
        write_cleaned_events(cleaned, cleaned_output_path)

    if metrics_output_path is not None:
        write_metrics(metrics, metrics_output_path)

    return cleaned, metrics


__all__ = [
    "load_raw_events",
    "clean_events",
    "aggregate_metrics",
    "run_pipeline",
]
