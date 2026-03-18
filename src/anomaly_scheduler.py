"""
Anomaly scheduler — runs the anomaly-sentinel skill on a cron-like schedule.
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

from coordinator import route_alert, execute_skill_chain, log_incident

ANOMALY_CHECK_INTERVAL_SECONDS = int(os.environ.get("ANOMALY_CHECK_INTERVAL_SECONDS", "900"))  # 15 min

MONITORED_PIPELINES = [
    "orders_daily",
    "users_daily",
    "revenue_hourly",
]


def build_anomaly_check_alert(pipeline_name: str) -> dict:
    return {
        "pipeline": pipeline_name,
        "type": "anomaly_check",
        "triggered_at": datetime.utcnow().isoformat() + "Z",
        "severity": "info",
    }


def anomaly_loop() -> None:
    print(f"📡  Anomaly scheduler started — checking every {ANOMALY_CHECK_INTERVAL_SECONDS}s")

    while True:
        for pipeline_name in MONITORED_PIPELINES:
            alert = build_anomaly_check_alert(pipeline_name)
            # Route — will typically return ["anomaly-sentinel"] or
            # ["anomaly-sentinel", "incident-scribe"] if anomalies found
            skill_chain = route_alert(alert)
            if skill_chain:
                result = execute_skill_chain(alert, skill_chain)
                log_incident(alert, result)

        time.sleep(ANOMALY_CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    anomaly_loop()
