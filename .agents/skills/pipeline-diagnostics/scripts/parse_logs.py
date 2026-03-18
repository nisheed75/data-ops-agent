"""
Parse pipeline logs for error signatures and failure patterns.
Bundled as part of the pipeline-diagnostics skill.
"""

import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ERROR_SIGNATURES = {
    "connection_pool_exhausted": [
        r"remaining connection slots are reserved",
        r"Connection reset by peer",
        r"too many connections",
    ],
    "oom_kill": [
        r"Out of memory: Kill process",
        r"java\.lang\.OutOfMemoryError",
        r"memory limit exceeded",
    ],
    "dbt_assertion_failure": [
        r"Assertion failed",
        r"accepted_values",
        r"not_null.*FAIL",
    ],
    "job_hang": [
        r"Task is in running state for more than",
        r"heartbeat missed",
        r"zombie",
    ],
}


def discover_log_paths(pipeline_name: str) -> list[str]:
    """Returns log paths for Airflow, dbt, and Spark for this pipeline."""
    return [
        f"/var/log/airflow/dag_{pipeline_name}/scheduler.log",
        f"/var/log/airflow/dag_{pipeline_name}/scheduler.log.1",
        f"/home/airflow/logs/{pipeline_name}/",
        f"/opt/dbt/logs/dbt.log",
        f"/opt/dbt/logs/dbt.log.1",
    ]


def is_recent(line: str, cutoff: datetime) -> bool:
    timestamp_pattern = r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
    match = re.search(timestamp_pattern, line)
    if not match:
        return True  # Include lines without timestamps
    try:
        ts = datetime.fromisoformat(match.group().replace(" ", "T"))
        return ts >= cutoff
    except ValueError:
        return True


def parse_logs(pipeline_name: str, minutes: int) -> dict:
    cutoff = datetime.utcnow() - timedelta(minutes=minutes)
    log_paths = discover_log_paths(pipeline_name)
    findings = {
        "pipeline": pipeline_name,
        "window_minutes": minutes,
        "errors": [],
        "matched_patterns": [],
        "retry_count": 0,
        "logs_checked": [],
    }

    for log_path in log_paths:
        if not Path(log_path).exists():
            continue

        findings["logs_checked"].append(log_path)
        with open(log_path) as f:
            for line in f:
                if not is_recent(line, cutoff):
                    continue
                if "retry" in line.lower():
                    findings["retry_count"] += 1
                for pattern_name, signatures in ERROR_SIGNATURES.items():
                    for sig in signatures:
                        if re.search(sig, line, re.IGNORECASE):
                            findings["errors"].append(line.strip())
                            if pattern_name not in findings["matched_patterns"]:
                                findings["matched_patterns"].append(pattern_name)

    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse pipeline logs for error signatures.")
    parser.add_argument("--pipeline", required=True, help="Pipeline name")
    parser.add_argument("--minutes", type=int, default=30, help="Lookback window in minutes")
    args = parser.parse_args()

    result = parse_logs(args.pipeline, args.minutes)
    print(json.dumps(result, indent=2))
