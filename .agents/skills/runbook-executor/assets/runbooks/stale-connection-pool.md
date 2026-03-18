# Runbook: Stale Connection Pool Recovery

**When to use:** `pg_stat_activity` shows idle-in-transaction sessions blocking new connections.
**Estimated time:** 5-10 minutes
**Risk:** Medium — terminates existing DB sessions

## Checklist

- [ ] 1. Identify blocking sessions
  ```sql
  SELECT pid, usename, application_name, state, query_start, query
  FROM pg_stat_activity
  WHERE state = 'idle in transaction'
  AND query_start < NOW() - INTERVAL '5 minutes';
  ```

- [ ] 2. Validate the heal plan with pipeline-healing's validate_heal.py before terminating

- [ ] 3. Terminate stale sessions
  ```bash
  python .agents/skills/pipeline-healing/scripts/reset_pool.py --db analytics
  ```

- [ ] 4. Wait 30 seconds, re-check connection count
  ```sql
  SELECT count(*) FROM pg_stat_activity WHERE datname = 'analytics';
  ```
  Expected: < 50 active connections

- [ ] 5. Trigger a manual run of the blocked pipeline
  ```bash
  airflow dags trigger <pipeline_name>
  ```

- [ ] 6. Monitor for 5 minutes. If the failure recurs, escalate — do not repeat the reset.

## Root Cause Notes

This runbook fixes the symptom. If this recurs more than twice per week,
the root fix is increasing `max_connections` or reducing the application
connection pool size. File a ticket — do not add it to the runbook.
