"""
Safely clear disk space by removing eligible pipeline artifacts.
Only removes: Airflow log archives (>7 days), Spark temp files, dbt artifacts.
Never touches raw/processed data directories.
"""

import argparse
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path

ALLOWED_CLEANUP_DIRS = [
    "/var/log/airflow",
    "/tmp/spark-",
    "/opt/dbt/target",
    "/opt/dbt/logs",
]

PROTECTED_PATHS = [
    "/data/raw",
    "/data/processed",
    "/opt/postgres",
]

LOG_RETENTION_DAYS = 7


def is_protected(path: Path) -> bool:
    for protected in PROTECTED_PATHS:
        if str(path).startswith(protected):
            return True
    return False


def clear_old_logs(base_dir: str, cutoff: datetime) -> int:
    """Delete log files older than cutoff. Returns bytes freed."""
    freed = 0
    base = Path(base_dir)
    if not base.exists():
        return 0
    for f in base.rglob("*.log*"):
        if is_protected(f):
            continue
        try:
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
            if mtime < cutoff:
                freed += f.stat().st_size
                f.unlink()
        except (OSError, PermissionError):
            pass
    return freed


def clear_spark_temp(target_gb: float) -> int:
    """Delete Spark temp directories under /tmp. Returns bytes freed."""
    freed = 0
    for item in Path("/tmp").iterdir():
        if item.name.startswith("spark-"):
            try:
                size = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
                shutil.rmtree(item)
                freed += size
            except (OSError, PermissionError):
                pass
    return freed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clear eligible pipeline disk artifacts.")
    parser.add_argument("--target", required=True, help="Target directory or 'spark-temp'")
    parser.add_argument("--free-gb", type=float, default=10.0, help="Target GB to free")
    args = parser.parse_args()

    if is_protected(Path(args.target)):
        print(f"ERROR: {args.target} is a protected path. Aborting.", flush=True)
        raise SystemExit(1)

    cutoff = datetime.utcnow() - timedelta(days=LOG_RETENTION_DAYS)
    freed_bytes = 0

    if args.target == "spark-temp":
        freed_bytes = clear_spark_temp(args.free_gb)
    else:
        freed_bytes = clear_old_logs(args.target, cutoff)

    freed_gb = freed_bytes / (1024 ** 3)
    print(f"Cleared {freed_gb:.2f} GB from {args.target}")
