"""
Detect anomalies in pipeline metrics using statistical methods.
Bundled as part of the anomaly-sentinel skill.
"""

import argparse
import json
import os
import statistics
from datetime import datetime, timedelta

# In production, these would come from your metrics store (Prometheus, Datadog, etc.)
# Here we show the detection logic clearly.


def get_historical_run_times(pipeline_name: str, lookback_days: int) -> list[float]:
    """Fetch historical run duration in minutes. Replace with real metrics API call."""
    # Placeholder — wire to your metrics store
    return []


def get_historical_row_counts(pipeline_name: str, lookback_days: int) -> list[int]:
    """Fetch historical row counts. Replace with real metrics API call."""
    return []


def detect_latency_trend(run_times: list[float], baseline_minutes: float) -> dict | None:
    """Linear regression to detect latency trending up."""
    if len(run_times) < 6:
        return None
    recent = run_times[-6:]
    slope = (recent[-1] - recent[0]) / len(recent)
    if slope > 0 and recent[-1] > baseline_minutes * 1.2:
        return {
            "signal": "latency_trending_up",
            "current_minutes": recent[-1],
            "baseline_minutes": baseline_minutes,
            "slope": round(slope, 2),
            "severity": "warning",
            "recommended_action": "monitor",
        }
    return None


def detect_row_count_anomaly(row_counts: list[int]) -> dict | None:
    """Z-score based anomaly detection on row counts."""
    if len(row_counts) < 7:
        return None
    history = row_counts[:-1]
    current = row_counts[-1]
    mean = statistics.mean(history)
    stdev = statistics.stdev(history) if len(history) > 1 else 0
    if stdev == 0:
        return None
    z_score = abs((current - mean) / stdev)
    if z_score > 3:
        return {
            "signal": "row_count_anomaly",
            "current": current,
            "expected_mean": round(mean, 0),
            "z_score": round(z_score, 2),
            "severity": "critical",
            "recommended_action": "page",
        }
    return None


def check_sla_risk(pipeline_name: str, sla_minutes: int, current_runtime_minutes: float) -> dict | None:
    """Warn when a pipeline has consumed 80% of its SLA window."""
    pct_used = current_runtime_minutes / sla_minutes
    if pct_used >= 0.8:
        return {
            "signal": "sla_breach_risk",
            "sla_minutes": sla_minutes,
            "current_runtime_minutes": current_runtime_minutes,
            "pct_sla_consumed": round(pct_used * 100, 1),
            "severity": "warning",
            "recommended_action": "alert",
        }
    return None


def detect_anomalies(pipeline_name: str, lookback_days: int) -> dict:
    run_times = get_historical_run_times(pipeline_name, lookback_days)
    row_counts = get_historical_row_counts(pipeline_name, lookback_days)

    anomalies = []

    latency = detect_latency_trend(run_times, baseline_minutes=60.0)
    if latency:
        anomalies.append(latency)

    row_anomaly = detect_row_count_anomaly(row_counts)
    if row_anomaly:
        anomalies.append(row_anomaly)

    return {
        "pipeline": pipeline_name,
        "checked_at": datetime.utcnow().isoformat() + "Z",
        "lookback_days": lookback_days,
        "anomalies": anomalies,
        "status": "anomalies_detected" if anomalies else "healthy",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Detect anomalies in pipeline metrics.")
    parser.add_argument("--pipeline", required=True)
    parser.add_argument("--lookback-days", type=int, default=30)
    args = parser.parse_args()

    result = detect_anomalies(args.pipeline, args.lookback_days)
    print(json.dumps(result, indent=2))
