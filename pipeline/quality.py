from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from pipeline.config import PipelineConfig, QualityThresholds


class QualityError(Exception):
    """Raised when dataset quality checks fail configured thresholds."""

    def __init__(self, message: str, report: dict | None = None):
        super().__init__(message)
        self.report = report or {}


@dataclass
class QualityReport:
    row_count: int
    null_rates: dict[str, float]
    duplicate_rate: float
    schema_ok: bool
    missing_columns: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def check_schema(df: pd.DataFrame, required: list[str]) -> tuple[bool, list[str]]:
    missing = [c for c in required if c not in df.columns]
    return len(missing) == 0, missing


def null_rates(df: pd.DataFrame) -> dict[str, float]:
    if df.empty:
        return {c: 0.0 for c in df.columns}
    return {col: float(df[col].isna().mean()) for col in df.columns}


def duplicate_rate(df: pd.DataFrame, keys: list[str]) -> float:
    present = [k for k in keys if k in df.columns]
    if not present or df.empty:
        return 0.0
    dupes = df.duplicated(subset=present, keep=False).sum()
    return float(dupes) / float(len(df))


def evaluate_quality(
    df: pd.DataFrame,
    config: PipelineConfig | None = None,
) -> QualityReport:
    config = config or PipelineConfig()
    required = config.quality.required_columns or [
        "event_id",
        "device_id",
        "event_ts",
        "metric",
        "value",
    ]
    schema_ok, missing = check_schema(df, required)
    rates = null_rates(df)
    dup_rate = duplicate_rate(df, config.dedupe_keys)
    return QualityReport(
        row_count=len(df),
        null_rates=rates,
        duplicate_rate=dup_rate,
        schema_ok=schema_ok,
        missing_columns=missing,
    )


def enforce_quality(
    df: pd.DataFrame,
    config: PipelineConfig | None = None,
    thresholds: QualityThresholds | None = None,
) -> QualityReport:
    config = config or PipelineConfig()
    thresholds = thresholds or config.quality
    report = evaluate_quality(df, config)

    if not report.schema_ok:
        raise QualityError(
            f"Schema check failed; missing columns: {report.missing_columns}",
            report.to_dict(),
        )

    value_null = report.null_rates.get("value", 0.0)
    if value_null > thresholds.max_null_rate:
        raise QualityError(
            f"Null rate for value {value_null:.3f} exceeds max {thresholds.max_null_rate}",
            report.to_dict(),
        )

    if report.duplicate_rate > thresholds.max_duplicate_rate:
        raise QualityError(
            f"Duplicate rate {report.duplicate_rate:.3f} exceeds max {thresholds.max_duplicate_rate}",
            report.to_dict(),
        )

    return report