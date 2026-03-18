#!/usr/bin/env bash
# Restart a pipeline service safely.
# Usage: bash restart_service.sh <service_name>
# IMPORTANT: restart airflow-worker BEFORE airflow-scheduler.

set -euo pipefail

SERVICE="${1:-}"
if [[ -z "$SERVICE" ]]; then
  echo "Usage: $0 <service_name>" >&2
  exit 1
fi

echo "Restarting service: $SERVICE"
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"

if ! systemctl is-enabled "$SERVICE" &>/dev/null; then
  echo "ERROR: $SERVICE is not a known systemctl service." >&2
  exit 1
fi

systemctl restart "$SERVICE"
echo "Restart issued. Waiting 90 seconds for readiness probe..."
sleep 90

if systemctl is-active --quiet "$SERVICE"; then
  echo "SUCCESS: $SERVICE is active."
else
  echo "FAILURE: $SERVICE did not come up after restart." >&2
  systemctl status "$SERVICE" --no-pager >&2
  exit 1
fi
