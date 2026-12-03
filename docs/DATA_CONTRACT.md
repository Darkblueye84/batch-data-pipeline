# Data contract — device events

## Input schema

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `event_id` | string | yes | Unique logical event identifier |
| `device_id` | string | yes | Emitting device id |
| `event_ts` | ISO-8601 UTC | yes | Event timestamp (`...Z` or offset) |
| `metric` | string | yes | Metric name (`latency_ms`, `throughput`, …) |
| `value` | number | yes | Observation; nulls fail quality threshold |

## Transform rules

1. Rows with null **required** fields are dropped during `clean()`.
2. Invalid timestamps are dropped; valid rows get derived `event_date` (`YYYY-MM-DD`).
3. Dedupe on `event_id`, keeping the latest `event_ts`.
4. `value` coerced to numeric; non-numeric becomes null and row may be dropped.

## Quality thresholds (default)

Configured in `config/pipeline.yaml`:

| Check | Default |
|-------|---------|
| Max null rate (`value`) | 5% |
| Max duplicate rate (`event_id`) | 2% |
| Required columns | all five input columns present |

Failures raise `QualityError` when `--fail-on-quality` is set.

## Output layout

Partitioned directory structure:

```
output/
  event_date=2024-11-01/
    data.parquet
  event_date=2024-11-02/
    data.parquet
```

Each partition file retains input columns plus `event_date`.

## Aggregates (library)

`aggregate_daily()` produces per-`event_date` / per-`metric` stats: `count`, `mean`, `p95`, `total` for downstream reporting or BI loads.