"""
Pipeline monitor — continuously polls for failures and triggers the coordinator.
"""

import os
import time
from datetime import datetime

try:
    import requests
except ImportError:
    raise SystemExit("requests is required: pip install requests")

from coordinator import handle_alert

POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "60"))
AIRFLOW_URL = os.environ.get("AIRFLOW_URL", "http://localhost:8080")
AIRFLOW_BASIC_AUTH = os.environ.get("AIRFLOW_BASIC_AUTH", "")

MONITORED_PIPELINES = [
    "orders_daily",
    "users_daily",
    "revenue_hourly",
]


def get_failed_runs(pipeline_name: str) -> list[dict]:
    url = f"{AIRFLOW_URL}/api/v1/dags/{pipeline_name}/dagRuns"
    headers = {}
    if AIRFLOW_BASIC_AUTH:
        import base64
        encoded = base64.b64encode(AIRFLOW_BASIC_AUTH.encode()).decode()
        headers["Authorization"] = f"Basic {encoded}"

    try:
        resp = requests.get(
            url,
            params={"state": "failed", "limit": 1, "order_by": "-start_date"},
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("dag_runs", [])
    except requests.RequestException as e:
        print(f"  Warning: could not check {pipeline_name}: {e}")
        return []


def build_alert(pipeline_name: str, run: dict) -> dict:
    return {
        "pipeline": pipeline_name,
        "type": "job_failed",
        "run_id": run.get("dag_run_id"),
        "failed_at": run.get("end_date"),
        "severity": "critical",
        "error_signature": "",  # Coordinator + diagnostics skill will determine this
    }


def monitor_loop() -> None:
    print(f"🔍  Pipeline monitor started — polling every {POLL_INTERVAL_SECONDS}s")
    seen_failures: set[str] = set()

    while True:
        for pipeline_name in MONITORED_PIPELINES:
            failed_runs = get_failed_runs(pipeline_name)
            for run in failed_runs:
                key = f"{pipeline_name}:{run.get('dag_run_id')}"
                if key not in seen_failures:
                    seen_failures.add(key)
                    alert = build_alert(pipeline_name, run)
                    handle_alert(alert)

        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    monitor_loop()
