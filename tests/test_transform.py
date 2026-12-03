from pathlib import Path

import pandas as pd

from pipeline.config import load_config
from pipeline.io import write_partitioned
from pipeline.transform import aggregate_daily, clean

SAMPLE = Path(__file__).resolve().parents[1] / "samples" / "events.csv"


def test_clean_dedupes_and_parses_dates():
    config = load_config()
    raw = pd.read_csv(SAMPLE)
    cleaned = clean(raw, config)
    assert cleaned["event_id"].is_unique
    assert cleaned["event_date"].notna().all()
    assert (cleaned["value"].notna()).all()
    assert len(cleaned) < len(raw)


def test_daily_aggregates():
    config = load_config()
    raw = pd.read_csv(SAMPLE)
    cleaned = clean(raw, config)
    metrics = aggregate_daily(cleaned, config)
    assert set(metrics.columns) >= {"event_date", "metric", "count", "mean", "p95", "total"}
    assert len(metrics) >= 1
    assert metrics["count"].sum() == len(cleaned)


def test_partitioned_output(tmp_path):
    config = load_config()
    cleaned = clean(pd.read_csv(SAMPLE), config)
    paths = write_partitioned(cleaned, tmp_path / "out", config)
    assert paths
    for p in paths:
        assert "event_date=" in str(p.parent)