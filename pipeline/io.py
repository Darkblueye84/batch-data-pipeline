from __future__ import annotations

from pathlib import Path

import pandas as pd

from pipeline.config import PipelineConfig


def read_input(path: Path, config: PipelineConfig | None = None) -> pd.DataFrame:
    config = config or PipelineConfig()
    if config.input_format == "parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def write_partitioned(
    df: pd.DataFrame,
    output_dir: Path,
    config: PipelineConfig | None = None,
) -> list[Path]:
    """Write one file per event_date partition."""
    config = config or PipelineConfig()
    output_dir.mkdir(parents=True, exist_ok=True)
    part_col = config.partition_column
    if part_col not in df.columns:
        raise ValueError(f"Partition column {part_col!r} not in dataframe")

    written: list[Path] = []
    for event_date, group in df.groupby(part_col):
        part_dir = output_dir / f"{part_col}={event_date}"
        part_dir.mkdir(parents=True, exist_ok=True)
        if config.output_format == "parquet":
            target = part_dir / "data.parquet"
            group.to_parquet(target, index=False)
        else:
            target = part_dir / "data.csv"
            group.to_csv(target, index=False)
        written.append(target)
    return written