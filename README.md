# Batch Data Pipeline

Python batch **ETL** pipeline for cleaning device event feeds, enforcing data quality, and writing **partitioned Parquet** output by `event_date`. Optional **PySpark** job included for larger volumes.

## Layout

```
pipeline/
  config.py      # YAML + env configuration
  transform.py   # clean, dedupe, daily aggregates
  quality.py     # null/duplicate/schema checks (QualityError)
  io.py          # CSV/Parquet read + partitioned write
  run.py         # CLI entrypoint
  spark_job.py   # optional Spark twin
config/pipeline.yaml
samples/events.csv        # ~210 rows, intentional bad rows
samples/events_bad.csv    # high null rate for quality tests
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m pipeline.run \
  --input samples/events.csv \
  --output /tmp/out \
  --report /tmp/report.json
```

### CLI flags

| Flag | Description |
|------|-------------|
| `--input` | Source CSV or Parquet |
| `--output` | Directory for `event_date=YYYY-MM-DD/` partitions |
| `--report` | JSON metrics report path |
| `--config` | Override `config/pipeline.yaml` |
| `--fail-on-quality` | Exit `1` if raw input fails quality thresholds |

## Data flow

1. **Read** input (`io.read_input`).
2. **Quality** evaluate raw data; optional hard fail (`quality.enforce_quality`).
3. **Transform** drop invalid rows, parse timestamps, dedupe on `event_id`, add `event_date`.
4. **Write** partitioned Parquet (or CSV) under `--output`.
5. **Report** JSON with row counts, partition list, and quality metrics.

## Reports

Example `report.json` shape:

```json
{
  "metrics": {
    "raw_rows": 210,
    "clean_rows": 200,
    "partitions_written": 12,
    "quality": { "duplicate_rate": 0.01, "null_rates": { "value": 0.02 } }
  }
}
```

## Tests

```bash
make test
```

## Docker

```bash
docker build -t batch-data-pipeline .
docker run --rm -v /tmp/data:/data batch-data-pipeline \
  --input samples/events.csv --output /data/out --report /data/report.json
```

## Contract

See [docs/DATA_CONTRACT.md](docs/DATA_CONTRACT.md).

## License

MIT — see [LICENSE](LICENSE).