"""Executes a multi-statement SQL script in BigQuery (default project = GCP_PROJECT_ID).

Usage:
    GCP_PROJECT_ID=my-project python scripts/bigquery/run_sql.py scripts/bigquery/02_analytics_mart_views.sql
    python scripts/bigquery/run_sql.py --dry-run <file.sql>   # validates without execution or cost
"""
import argparse
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sql_file")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    project = os.getenv("GCP_PROJECT_ID")
    if not project:
        print("Please define GCP_PROJECT_ID", file=sys.stderr)
        return 2

    from google.cloud import bigquery

    client = bigquery.Client(project=project, location=os.getenv("BQ_LOCATION", "US"))
    sql = Path(args.sql_file).read_text(encoding="utf-8")
    job = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=args.dry_run, use_query_cache=False))
    if args.dry_run:
        print(f"[DRY-RUN OK] {args.sql_file}: {job.total_bytes_processed or 0:,} estimated bytes processed")
        return 0
    job.result()
    print(f"[OK] {args.sql_file} (job {job.job_id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
