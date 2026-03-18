"""
Send incident alerts via Slack and/or email based on severity.
Requires: SLACK_WEBHOOK_URL, ALERT_EMAIL environment variables.
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("ERROR: requests not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(1)


SEVERITY_CHANNELS = {
    "info": ["log"],
    "warning": ["slack", "log"],
    "critical": ["slack", "email", "log"],
    "escalation": ["slack", "email", "log"],
}


def send_slack(webhook_url: str, pipeline: str, severity: str, report: dict) -> bool:
    token = os.environ.get("SLACK_WEBHOOK_TOKEN")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    root_cause = report.get("root_cause", "Unknown")
    outcome = report.get("outcome", "Unknown")
    data_lag = report.get("estimated_data_lag", "unknown")

    payload = {
        "text": f":rotating_light: *{severity.upper()}* | Pipeline: `{pipeline}`",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*{severity.upper()}: {pipeline}*\n"
                        f"*Root cause:* {root_cause}\n"
                        f"*Outcome:* {outcome}\n"
                        f"*Data lag:* {data_lag}"
                    ),
                },
            }
        ],
    }

    resp = requests.post(webhook_url, json=payload, headers=headers, timeout=10)
    return resp.status_code == 200


def send_email(to_address: str, pipeline: str, severity: str, report: dict) -> bool:
    """
    Stub: replace with your email provider (SendGrid, SES, etc.)
    In production, use environment variables for credentials.
    """
    print(f"[EMAIL] Would send {severity} alert for {pipeline} to {to_address}")
    return True


def log_to_file(pipeline: str, severity: str, report: dict) -> Path:
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"incident_{pipeline}_{ts}.json"
    log_path.write_text(json.dumps({
        "pipeline": pipeline,
        "severity": severity,
        "timestamp": ts,
        "report": report,
    }, indent=2))
    return log_path


def send_alert(pipeline: str, severity: str, report: dict) -> None:
    channels = SEVERITY_CHANNELS.get(severity, ["log"])

    for channel in channels:
        if channel == "slack":
            webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
            if not webhook_url:
                print("WARNING: SLACK_WEBHOOK_URL not set — skipping Slack.", file=sys.stderr)
                continue
            ok = send_slack(webhook_url, pipeline, severity, report)
            print(f"Slack: {'sent' if ok else 'FAILED'}")

        elif channel == "email":
            to_address = os.environ.get("ALERT_EMAIL")
            if not to_address:
                print("WARNING: ALERT_EMAIL not set — skipping email.", file=sys.stderr)
                continue
            ok = send_email(to_address, pipeline, severity, report)
            print(f"Email: {'sent' if ok else 'FAILED'}")

        elif channel == "log":
            log_path = log_to_file(pipeline, severity, report)
            print(f"Logged to: {log_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send an incident alert.")
    parser.add_argument("--severity", required=True, choices=["info", "warning", "critical", "escalation"])
    parser.add_argument("--pipeline", required=True)
    parser.add_argument("--report-json", required=True, help="JSON string of the incident report")
    args = parser.parse_args()

    try:
        report = json.loads(args.report_json)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid report JSON: {e}", file=sys.stderr)
        sys.exit(1)

    send_alert(args.pipeline, args.severity, report)
