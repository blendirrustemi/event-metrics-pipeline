# Data Engineering Home Assignment

## Purpose
This project implements the assignment requirements from `HomeAssignment.pdf`.
It focuses on correctness, clear reasoning, and production-style code structure.

The solution covers:
- Part 1: Data ingestion, validation, cleaning, and aggregation
- Part 2: Storage/modeling design decisions
- Part 3: FastAPI endpoint over processed data
- Part 4: Reliability, monitoring, and scaling considerations

## Scope and constraints
- Language: Python
- No real GCP infrastructure is used (BigQuery/Bigtable are discussed as design choices only)
- API is local and in memory for the assignment scope

## Repository structure
- `HomeAssignmentEvents.jsonl`: input dataset used by the pipeline/API
- `events_pipeline/models.py`: domain models (`RawEvent`, `CleanEvent`, `AggregatedMetrics`)
- `events_pipeline/parsing.py`: JSONL parsing and raw event loading
- `events_pipeline/cleaning.py`: validation and normalization
- `events_pipeline/aggregation.py`: per-service/per-minute metrics aggregation
- `events_pipeline/io.py`: optional JSONL writers for cleaned and aggregated outputs
- `events_pipeline/pipeline.py`: orchestration entrypoint (`run_pipeline`)
- `api/main.py`: FastAPI app exposing `/metrics`
- `tests/test_pipeline.py`: pipeline unit tests
- `tests/test_api.py`: API tests

## Run locally
Install dependencies:

```bash
pip install -r requirements.txt
```

Run tests:

```bash
pytest
```

Start the API:

```bash
uvicorn api.main:app --reload
```

Example request:

```bash
curl 'http://localhost:8000/metrics?service=checkout&from=2025-01-12T10:00:00Z&to=2025-01-12T11:00:00Z'
```

## Part 1: Ingestion and transformation

### Input handling
`load_raw_events` reads JSONL line by line and skips empty lines.
Invalid JSON rows are ignored.

### Validation and cleaning rules
Validation is intentionally strict for fields required to compute reliable service-level metrics.

- `event_id`: required string
- `timestamp`: required ISO timestamp; parsed and normalized (UTC when timezone is present), microseconds removed
- `service`: required non-empty string; normalized with `strip().lower()`
- `event_type`: required non-empty string; normalized with `strip().lower()`
- `latency_ms`: optional; coerced to int when possible; negative values become `None`
- `status_code`: optional; coerced to int when possible; invalid values become `None`
- `user_id`: optional string; non-string values become `None`

### Drop vs keep policy
Drop only events that cannot be reliably attributed or bucketed (`timestamp`, `service`, `event_type` invalid).
Keep partially valid events and null only the invalid optional fields (`latency_ms`, `status_code`, `user_id`).

### Aggregations produced
Metrics are aggregated by `(service, minute)` where minute is `timestamp` truncated to minute precision.

For each bucket:
- `request_count`: number of events
- `avg_latency_ms`: average of valid integer latencies; `None` if no valid latency
- `error_rate`: proportion of status codes outside `200..299`; `None` if no valid status code

Output is sorted by `(service, minute)`.

### Outputs
`run_pipeline(...)` returns:
- cleaned events (`list[CleanEvent]`)
- aggregated metrics (`list[AggregatedMetrics]`)

Optional output paths can persist both outputs as JSONL.

## Part 2: Storage and modeling (design)

### Recommended storage layout
Raw events:
- Store in BigQuery table `events.raw_events`
- Partition by event date (`DATE(timestamp)`)
- Cluster by `service`, `event_type`

Aggregated metrics:
- BigQuery table `metrics.service_minute_metrics` for analytics/history
- Optional Bigtable table for low-latency operational dashboards

### Which data goes where
- BigQuery raw table: source of truth, backfills, ad-hoc analysis
- BigQuery metrics table: historical reporting and downstream analytics

### Schema evolution approach
- Prefer additive schema changes, new nullable columns
- Keep backward compatibility via stable views/contracts
- Version transformations when semantics change
- Monitor invalid-field and null-rate drift to detect producer-side schema issues early

## Part 3: Simple data API

Endpoint implemented:
- `GET /metrics`

Query parameters:
- `service` (optional): service filter
- `from` (optional): inclusive start timestamp
- `to` (optional): inclusive end timestamp

Behavior:
- API loads aggregated data at startup from local dataset via pipeline
- Filters are applied in memory
- Validation returns `400` if `from > to`

No auth/deployment is included by design (per assignment scope).

## Part 4: Code quality and reliability

### What to monitor in production
- Ingestion volume, drop rate, and drop reasons
- Parse/clean error distribution by field
- Pipeline freshness (event time vs processing time lag)
- API latency/error rate and request volume by endpoint
- Metric-level anomalies (latency spikes, error-rate spikes)

### What can break as volume grows
- In-memory processing and startup-time recomputation become bottlenecks
- Single-file input does not scale for throughput or backfills
- In-memory API filtering becomes too expensive for wide time ranges/high cardinality

### Next improvements with more time
- Move aggregation to a streaming runtime (Beam/Dataflow style windows)
- Add richer metrics (percentiles p50/p95/p99, status class, event-type dimensions)
- Add data quality checks and alerting (schema drift, null-rate changes, invalid ratios)

## Testing
Current tests cover:
- pipeline cleaning and aggregation behavior
- API service filtering and time-range validation

Test suite:

```bash
pytest
```

## AI usage disclosure
I used an LLM assistant in two ways:
- Documentation support: improve README structure, wording, and clarity.
- Code support: refactor code organization (split pipeline concerns into parsing/cleaning/aggregation/io modules), migrate FastAPI startup to lifespan/app-factory style, and simplify test setup with fixtures.

The final behavior, validation rules, and design trade-offs were verified against the assignment requirements and test results.
