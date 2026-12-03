"""
Optional PySpark twin of the batch transform.

Run only when Apache Spark is installed:

  spark-submit pipeline/spark_job.py --input samples/events.csv --output /tmp/out
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Spark ETL (optional)")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    try:
        from pyspark.sql import SparkSession
        from pyspark.sql import functions as F
    except ImportError:
        print("PySpark not installed; use pipeline/run.py for pandas ETL.", file=sys.stderr)
        return 2

    spark = SparkSession.builder.appName("batch-data-pipeline").getOrCreate()
    df = spark.read.option("header", True).csv(args.input)
    df = df.withColumn("event_ts", F.to_timestamp("event_ts"))
    df = df.withColumn("event_date", F.date_format("event_ts", "yyyy-MM-dd"))
    df = df.dropDuplicates(["event_id"])
    df.write.partitionBy("event_date").mode("overwrite").parquet(args.output)
    spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())