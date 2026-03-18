---
name: anomaly-sentinel
description: >
  Detect early warning signals in data pipeline metrics before failures occur.
  Use when monitoring pipeline latency trends, row count anomalies, schema
  drift, SLA breach risk, or unusual resource consumption patterns. Runs
  proactively on a schedule or when triggered by metric collection.
metadata:
  author: data-platform-team
  version: "1.0"
---

# Anomaly Sentinel

## What This Skill Detects

Load thresholds from `references/thresholds.yaml` at activation.

| Signal               | Detection Method                          | Severity                      |
|----------------------|-------------------------------------------|-------------------------------|
| Pipeline latency     | Linear regression over last 6 runs        | Warning if slope > 1.2x       |
| Row count anomaly    | Z-score > 3 vs. 30-day window             | Critical                      |
| Schema drift         | Column count / type comparison            | Critical                      |
| SLA breach risk      | Projected completion vs. SLA deadline     | Warning at 80% of window      |
| Disk growth rate     | Hourly delta trend                        | Warning if full within 48h    |

## Detection Script

```bash
python scripts/detect_anomalies.py --pipeline <pipeline_name> --lookback-days 30
```

Output: JSON with detected anomalies, severity, trend data, and recommended action.

## Anomaly Report Template

```
## Anomaly Report: <pipeline_name>

**Detected at**: [timestamp]
**Signal**: [signal type]
**Current value**: [X]
**Expected range**: [Y-Z based on 30-day window]
**Trend**: [description]
**SLA risk**: Yes / No
**Recommended pre-action**: [monitor | diagnose | alert | page]
```

## Routing Logic

- `monitor`: Log only, re-check in 15 minutes
- `diagnose`: Trigger `pipeline-diagnostics` skill on this pipeline
- `alert`: Trigger `incident-scribe` skill with severity=warning
- `page`: Trigger `incident-scribe` with severity=critical AND wake engineer

## Gotchas

- Month-end and quarter-end dates always produce legitimate row count spikes.
  Check `references/thresholds.yaml` for business calendar exceptions before
  flagging a row count anomaly as critical.
- The `users_daily` pipeline legitimately runs 2-4 hours late on Mondays
  (weekend backfill). Do not page for Monday latency on this pipeline.
- Schema drift detection will false-positive on views — compare against
  base table schemas only.
