import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples" / "events.csv"


def test_cli_writes_report_and_partitions(tmp_path):
    out = tmp_path / "partitioned"
    report = tmp_path / "report.json"
    cmd = [
        sys.executable,
        "-m",
        "pipeline.run",
        "--input",
        str(SAMPLE),
        "--output",
        str(out),
        "--report",
        str(report),
    ]
    subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True)
    assert report.exists()
    data = json.loads(report.read_text())
    assert data["metrics"]["clean_rows"] > 0
    assert data["metrics"]["partitions_written"] >= 1
    assert any(out.glob("event_date=*/data.parquet"))