from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class QualityThresholds:
    max_null_rate: float = 0.05
    max_duplicate_rate: float = 0.02
    required_columns: list[str] = field(default_factory=list)


@dataclass
class PipelineConfig:
    input_format: str = "csv"
    output_format: str = "parquet"
    partition_column: str = "event_date"
    quality: QualityThresholds = field(default_factory=QualityThresholds)
    dedupe_keys: list[str] = field(default_factory=lambda: ["event_id"])
    timestamp_column: str = "event_ts"
    aggregate_metrics: list[str] = field(default_factory=lambda: ["latency_ms", "throughput"])

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PipelineConfig:
        q = data.get("quality", {})
        quality = QualityThresholds(
            max_null_rate=float(q.get("max_null_rate", 0.05)),
            max_duplicate_rate=float(q.get("max_duplicate_rate", 0.02)),
            required_columns=list(q.get("required_columns", [])),
        )
        return cls(
            input_format=str(data.get("input_format", "csv")),
            output_format=str(data.get("output_format", "parquet")),
            partition_column=str(data.get("partition_column", "event_date")),
            quality=quality,
            dedupe_keys=list(data.get("dedupe_keys", ["event_id"])),
            timestamp_column=str(data.get("timestamp_column", "event_ts")),
            aggregate_metrics=list(data.get("aggregate_metrics", ["latency_ms", "throughput"])),
        )


def load_config(path: Path | None = None) -> PipelineConfig:
    config_path = path or Path(os.getenv("PIPELINE_CONFIG", "config/pipeline.yaml"))
    if config_path.exists():
        with config_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        return PipelineConfig.from_dict(data)
    return PipelineConfig()