#!/usr/bin/env python3
"""Batch ETL CLI: read, validate, transform, write partitioned output + JSON report."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from pipeline.config import load_config
from pipeline.io import read_input, write_partitioned
from pipeline.quality import QualityError, enforce_quality, evaluate_quality
from pipeline.transform import aggregate_daily, clean


def build_report(
    *,
    input_path: Path,
    output_dir: Path | None,
    raw_rows: int,
    clean_rows: int,
    quality: dict,
    partitions: list[str],
    aggregates: int,
) -> dict:
    return {
        "pipeline": "batch-data-pipeline",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": str(input_path),
        "output": str(output_dir) if output_dir else None,
        "metrics": {
            "raw_rows": raw_rows,
            "clean_rows": clean_rows,
            "partitions_written": len(partitions),
            "partition_keys": partitions,
            "aggregate_rows": aggregates,
            "quality": quality,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run batch event ETL pipeline")
    parser.add_argument("--input", "-i", type=Path, required=True, help="Input CSV/Parquet path")
    parser.add_argument("--output", "-o", type=Path, help="Partitioned output directory")
    parser.add_argument("--report", "-r", type=Path, help="JSON quality/run report path")
    parser.add_argument(
        "--config",
        "-c",
        type=Path,
        default=None,
        help="YAML config (default: config/pipeline.yaml or PIPELINE_CONFIG)",
    )
    parser.add_argument(
        "--fail-on-quality",
        action="store_true",
        help="Exit non-zero when quality thresholds fail (on raw input)",
    )
    args = parser.parse_args(argv)

    config = load_config(args.config)
    raw = read_input(args.input, config)
    raw_quality = evaluate_quality(raw, config).to_dict()

    if args.fail_on_quality:
        try:
            enforce_quality(raw, config)
        except QualityError as exc:
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                report = build_report(
                    input_path=args.input,
                    output_dir=args.output,
                    raw_rows=len(raw),
                    clean_rows=0,
                    quality={"error": str(exc), **exc.report},
                    partitions=[],
                    aggregates=0,
                )
                args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(str(exc), file=sys.stderr)
            return 1

    cleaned = clean(raw, config)
    agg = aggregate_daily(cleaned, config)

    partitions: list[str] = []
    if args.output:
        written = write_partitioned(cleaned, args.output, config)
        partitions = sorted({p.parent.name.split("=", 1)[-1] for p in written})

    report = build_report(
        input_path=args.input,
        output_dir=args.output,
        raw_rows=len(raw),
        clean_rows=len(cleaned),
        quality=raw_quality,
        partitions=partitions,
        aggregates=len(agg),
    )

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report["metrics"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())