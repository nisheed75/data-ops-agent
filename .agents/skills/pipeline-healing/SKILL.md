---
name: pipeline-healing
description: >
  Execute healing actions for data pipeline failures including service
  restarts, disk cleanup, connection pool resets, and process termination.
  Use AFTER pipeline-diagnostics has produced a structured diagnosis. Do NOT
  use without a confirmed root cause.
metadata:
  author: data-platform-team
  version: "1.0"
allowed-tools: Bash(systemctl:*) Bash(python:*) Bash(df:*) Bash(kill:*)
---

# Pipeline Healing

## Critical: Read Before Acting

ALWAYS read `references/heal-constraints.md` before any disk cleanup or
process termination. It lists services that must NOT be restarted during
market hours, directories that must NOT be deleted, and processes that
require a manual approval gate.

## Heal Plan Format

Before executing, produce a heal plan and validate it:

```
## Heal Plan

**Action**: [restart_service | clear_disk | reset_connection_pool | kill_process]
**Target**: [service name / path / PID]
**Justification**: [one sentence linking to the diagnosis]
**Risk**: Low / Medium / High
**Reversible**: Yes / No
```

Validate the plan:
```bash
python scripts/validate_heal.py --plan-json '<json>'
```

Only proceed if validation exits 0.

## Healing Actions

### Restart Service

```bash
bash scripts/restart_service.sh <service_name>
```

**Gotchas:**
- `airflow-scheduler` and `airflow-worker` must be restarted in this order:
  worker first, then scheduler. Reversing this causes DAG run duplication.
- Never restart `postgres` directly. Use `pg_ctl reload` for config changes.
  Full restarts require manual DBA approval (see heal-constraints.md).
- After restart, wait 90 seconds before checking health — the readiness
  probe has a 60-second warm-up delay.

### Clear Disk Space

```bash
python scripts/clear_disk.py --target <path> --free-gb <target_gb>
```

Only clears: Airflow log archives (>7 days), Spark temp files, dbt artifacts.
Will NOT touch: raw data files, processed output, or any path in heal-constraints.md.

### Reset Connection Pool

```bash
python scripts/reset_pool.py --db <database_name>
```

Terminates idle-in-transaction connections older than 10 minutes.

**Gotchas:**
- This affects ALL idle-in-transaction connections, not just the failing pipeline's.
  Confirm with the DBA oncall before running in production.

## Validation Loop

After any healing action:

1. Wait 90 seconds
2. Run: `python scripts/validate_heal.py --post-check <pipeline_name>`
3. If check fails: do NOT retry the same action. Escalate via incident-scribe.
4. If check passes: output heal summary and trigger incident-scribe for logging.

## Escalation Criteria

Escalate immediately (do NOT attempt healing) if:
- Risk is "High" in the heal plan
- Action is not reversible AND affects more than one pipeline
- The failure pattern matches `dbt_assertion_failure` (data issue, not ops issue)
- This is the second healing attempt for the same pipeline within 60 minutes
