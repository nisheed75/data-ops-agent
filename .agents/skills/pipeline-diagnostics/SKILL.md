---
name: pipeline-diagnostics
description: >
  Diagnose data pipeline failures, slowdowns, data quality issues, and job
  hangs. Use when a pipeline job has failed, is slow, is producing bad data,
  or when investigating the root cause of an alert. Covers Airflow, dbt,
  Spark, and Postgres-based pipelines.
metadata:
  author: data-platform-team
  version: "1.0"
allowed-tools: Bash(python:*) Bash(grep:*) Bash(tail:*)
---

# Pipeline Diagnostics

## Workflow

Run this sequence for any incoming failure. Do not skip steps — step 2
frequently reveals causes that step 1 obscures.

- [ ] Step 1: Run the health check script
- [ ] Step 2: Parse recent logs for error signatures
- [ ] Step 3: Match against known failure patterns
- [ ] Step 4: Output a structured diagnosis (use the template below)

## Step 1: Health Check

```bash
bash scripts/check_health.sh <pipeline_name>
```

Outputs: service statuses, disk usage, memory, open connections, lag metrics.

**Gotchas:**
- The `/health` endpoint returns 200 even when the database is unreachable.
  Use `/ready` for a true health signal.
- Airflow's scheduler may show "running" but be stuck waiting on a zombie
  DAG run. Check `airflow dags list-runs --state running` separately.
- Memory usage above 85% on the Spark driver does NOT always cause failure.
  Watch for OOM kills in `/var/log/syslog`, not just the Spark UI.

## Step 2: Log Parsing

```bash
python scripts/parse_logs.py --pipeline <pipeline_name> --minutes 30
```

Outputs: timestamped error events, stack trace summaries, retry counts.

**Gotchas:**
- dbt logs rotate at midnight UTC, not local time. If the failure started
  before midnight, check both `dbt.log` and `dbt.log.1`.
- "Connection reset by peer" in Postgres logs almost always means the
  connection pool was exhausted, not a network problem.
- Airflow task logs and scheduler logs are different files. Task failures
  appear in `~/logs/dag_id/task_id/attempt.log`, not in `airflow-scheduler.log`.

## Step 3: Match Failure Patterns

Read `references/failure-patterns.md` if the logs contain any of:
- `OperationalError`, `ConnectionRefused`, or `TimeoutError`
- Memory warnings or OOM signals
- Retry exhaustion messages
- Data quality assertion failures

## Step 4: Diagnosis Output Template

Produce this structured output before passing to any healing or alerting skill:

```
## Diagnosis: <pipeline_name>

**Root cause**: [One sentence]
**Confidence**: High / Medium / Low
**Evidence**: [2-3 log lines or metric readings that support the conclusion]
**Affected jobs**: [list]
**Estimated data lag**: [duration or "unknown"]
**Recommended action**: restart / disk-cleanup / manual-review / escalate
**Runbook match**: [runbook name from runbook-executor skill, or "none"]
```

Do not proceed to healing without producing this output.
