# Heal Constraints

Read this file before any disk cleanup, process termination, or service restart.

## Services Requiring DBA Approval Before Restart

- `postgres` — never restart directly; use `pg_ctl reload` for config changes
- `kafka` — requires coordinated rolling restart; contact infra team
- `zookeeper` — same as kafka; do not restart independently

## Paths That Must Never Be Deleted

- `/data/raw/` — source-of-truth raw ingestion data
- `/data/processed/` — downstream-serving processed data
- `/opt/postgres/` — postgres data directory

## Market-Hours Restrictions (09:00–17:00 ET, Mon–Fri)

Do not restart these services during market hours without explicit approval:
- `airflow-scheduler`
- `airflow-worker`

## Second-Attempt Rule

If healing has already been attempted once for the same pipeline within the
last 60 minutes, do NOT attempt a second heal automatically. Escalate to
the on-call engineer via the incident-scribe skill.

## Data Quality Failures — Never Auto-Heal

If the failure pattern is `dbt_assertion_failure`, do not attempt any
automated healing. This is a data correctness issue, not an ops issue.
Always escalate.
