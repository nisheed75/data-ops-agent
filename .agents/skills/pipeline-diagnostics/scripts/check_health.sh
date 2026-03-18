#!/usr/bin/env bash
# Health check script for a named pipeline.
# Usage: bash check_health.sh <pipeline_name>
# NOTE: The /health endpoint lies — always use /ready for real status.

set -euo pipefail

PIPELINE_NAME="${1:-}"
if [[ -z "$PIPELINE_NAME" ]]; then
  echo "Usage: $0 <pipeline_name>" >&2
  exit 1
fi

echo "=== Health Check: $PIPELINE_NAME ==="
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

echo "--- Service Status ---"
for service in airflow-scheduler airflow-worker postgres; do
  if systemctl is-active --quiet "$service" 2>/dev/null; then
    echo "  $service: RUNNING"
  else
    echo "  $service: DOWN (or not managed by systemctl)"
  fi
done

echo ""
echo "--- Disk Usage ---"
df -h / /var/log /opt/dbt 2>/dev/null | tail -n +2 | awk '{print "  "$6": "$5" used ("$4" free)"}'

echo ""
echo "--- Memory ---"
free -h | awk '/^Mem:/ {print "  Total: "$2"  Used: "$3"  Free: "$4}'

echo ""
echo "--- Readiness Check (use /ready, not /health) ---"
AIRFLOW_URL="${AIRFLOW_URL:-http://localhost:8080}"
if curl -sf "$AIRFLOW_URL/ready" > /dev/null 2>&1; then
  echo "  Airflow /ready: OK"
else
  echo "  Airflow /ready: FAIL"
fi

echo ""
echo "--- Open DB Connections ---"
if command -v psql &>/dev/null && [[ -n "${DATABASE_URL:-}" ]]; then
  psql "$DATABASE_URL" -tAc \
    "SELECT count(*) || ' connections (' || state || ')' FROM pg_stat_activity GROUP BY state;" \
    2>/dev/null || echo "  Could not query pg_stat_activity"
else
  echo "  psql not available or DATABASE_URL not set"
fi

echo ""
echo "--- Airflow Zombie Check ---"
if command -v airflow &>/dev/null; then
  airflow dags list-runs --state running 2>/dev/null | tail -n +2 | \
    awk '{print "  Running DAG run: "$0}' || true
else
  echo "  airflow CLI not available"
fi

echo ""
echo "=== Health Check Complete ==="
