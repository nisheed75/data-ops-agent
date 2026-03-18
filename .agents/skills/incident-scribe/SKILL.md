---
name: incident-scribe
description: >
  Create structured incident reports, send Slack and email alerts, and
  document data pipeline failures. Use after any pipeline healing attempt
  (successful or not), after anomaly-sentinel identifies a critical signal,
  or when escalating an issue that requires human intervention. Produces
  audit-ready incident records.
metadata:
  author: data-platform-team
  version: "1.0"
---

# Incident Scribe

## Severity Routing

| Severity   | Channel                           | Who gets paged                    |
|------------|-----------------------------------|-----------------------------------|
| info       | #data-ops-log                     | Nobody                            |
| warning    | #data-ops-alerts                  | On-call engineer (Slack only)     |
| critical   | #data-ops-critical + email        | On-call engineer + manager        |
| escalation | All channels                      | Full data team                    |

## What to Include

A complete incident record must contain:

1. **Timeline**: When was the failure detected, diagnosed, and resolved?
2. **Root cause**: From the pipeline-diagnostics output
3. **Actions taken**: Every healing action attempted, in order
4. **Outcome**: Resolved / Unresolved / Escalated
5. **Impact**: Which downstream systems, reports, or SLAs were affected
6. **Runbook used**: Name or "none"
7. **Follow-up required**: Yes / No — if yes, file a ticket

## Sending the Alert

```bash
python scripts/send_alert.py \
  --severity <severity> \
  --pipeline <pipeline_name> \
  --report-json '<json>'
```

## Templates

- Full incident report: `assets/templates/incident-report.md`
- Slack message block: `assets/templates/slack-block.json`

## Gotchas

- For `critical` severity, always include the estimated data lag — this is
  the first question stakeholders ask.
- Never include raw stack traces in Slack messages. Summarize in one sentence
  and link to the full report.
- If healing was attempted and failed, set outcome to "Escalated", not
  "Resolved". This matters for SLA reporting.
- Always log to file even if Slack/email delivery fails. The file record
  is the source of truth.
