from pathlib import Path

import pandas as pd
import pytest

from pipeline.config import PipelineConfig, QualityThresholds
from pipeline.quality import QualityError, enforce_quality, evaluate_quality

SAMPLE = Path(__file__).resolve().parents[1] / "samples" / "events.csv"
BAD = Path(__file__).resolve().parents[1] / "samples" / "events_bad.csv"


def test_evaluate_quality_on_sample():
    df = pd.read_csv(SAMPLE)
    report = evaluate_quality(df, PipelineConfig())
    assert report.schema_ok
    assert report.row_count == len(df)
    assert report.duplicate_rate >= 0


def test_enforce_passes_on_cleaned_subset():
    df = pd.read_csv(SAMPLE)
    cfg = PipelineConfig(
        quality=QualityThresholds(max_null_rate=0.05, max_duplicate_rate=0.05)
    )
    # Still may fail dup/null on raw; use tiny valid frame
    valid = df.dropna(subset=["value"]).drop_duplicates("event_id").head(20)
    enforce_quality(valid, cfg)


def test_fail_on_high_null_rate():
    df = pd.read_csv(BAD)
    cfg = PipelineConfig(quality=QualityThresholds(max_null_rate=0.01, max_duplicate_rate=1.0))
    with pytest.raises(QualityError) as exc:
        enforce_quality(df, cfg)
    assert "Null rate" in str(exc.value)


def test_fail_on_missing_schema():
    df = pd.DataFrame({"foo": [1, 2]})
    cfg = PipelineConfig()
    with pytest.raises(QualityError) as exc:
        enforce_quality(df, cfg)
    assert "Schema" in str(exc.value)