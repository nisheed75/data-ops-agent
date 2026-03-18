---
name: runbook-executor
description: >
  Execute documented runbooks for known data pipeline failure scenarios
  including OOM recovery, stale connection pool reset, disk-full recovery,
  and Airflow zombie task cleanup. Use when the pipeline-diagnostics skill
  has identified a failure pattern that matches a known runbook.
metadata:
  author: data-platform-team
  version: "1.0"
allowed-tools: Bash(python:*) Bash(bash:*) Bash(airflow:*)
---

# Runbook Executor

## Available Runbooks

Read only the runbook that matches the diagnosed failure pattern.

| Pattern                    | Runbook                                    |
|----------------------------|--------------------------------------------|
| oom_kill                   | assets/runbooks/oom-recovery.md            |
| connection_pool_exhausted  | assets/runbooks/stale-connection-pool.md   |
| disk_full                  | assets/runbooks/disk-full.md               |
| job_hang                   | No runbook — use pipeline-healing directly |

## Execution Protocol

1. Read the matching runbook file
2. Identify its checklist
3. Execute steps in order using bundled scripts where indicated
4. Mark each checklist item done as you go
5. If any step fails, STOP and escalate — do not improvise

## Progress Tracking

Keep this checklist updated in your response as you execute:

```
Runbook: <name>
Started: <timestamp>

- [ ] Step 1
- [ ] Step 2
- [ ] Step 3
```

Update checkboxes to [x] as each step completes.

## After Runbook Completion

Pass results to `incident-scribe` with:
- Which runbook was executed
- Each step result (pass / fail / skipped)
- Time to resolution
- Any deviation from the standard runbook steps
