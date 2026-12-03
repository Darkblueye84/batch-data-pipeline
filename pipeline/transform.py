from __future__ import annotations

import pandas as pd

from pipeline.config import PipelineConfig


def parse_timestamps(df: pd.DataFrame, column: str = "event_ts") -> pd.DataFrame:
    out = df.copy()
    out[column] = pd.to_datetime(out[column], utc=True, errors="coerce")
    out["event_date"] = out[column].dt.strftime("%Y-%m-%d")
    return out


def clean(df: pd.DataFrame, config: PipelineConfig | None = None) -> pd.DataFrame:
    """Drop rows with null keys, coerce numerics, dedupe by configured keys."""
    config = config or PipelineConfig()
    out = df.copy()
    out.columns = [c.strip() for c in out.columns]

    if "value" in out.columns:
        out["value"] = pd.to_numeric(out["value"], errors="coerce")

    required = config.quality.required_columns or [
        "event_id",
        "device_id",
        "event_ts",
        "metric",
        "value",
    ]
    out = out.dropna(subset=[c for c in required if c in out.columns], how="any")

    out = parse_timestamps(out, config.timestamp_column)
    out = out.dropna(subset=["event_date"])

    keys = [k for k in config.dedupe_keys if k in out.columns]
    if keys:
        out = out.sort_values(config.timestamp_column).drop_duplicates(subset=keys, keep="last")

    return out.reset_index(drop=True)


def aggregate_daily(df: pd.DataFrame, config: PipelineConfig | None = None) -> pd.DataFrame:
    """Per-day, per-metric aggregates."""
    config = config or PipelineConfig()
    if df.empty:
        return pd.DataFrame(columns=["event_date", "metric", "count", "mean", "p95", "total"])

    rows: list[dict] = []
    for (event_date, metric), group in df.groupby(["event_date", "metric"], dropna=False):
        values = group["value"].dropna()
        rows.append(
            {
                "event_date": event_date,
                "metric": metric,
                "count": int(len(values)),
                "mean": float(values.mean()) if len(values) else None,
                "p95": float(values.quantile(0.95)) if len(values) else None,
                "total": float(values.sum()) if len(values) else None,
            }
        )
    return pd.DataFrame(rows)