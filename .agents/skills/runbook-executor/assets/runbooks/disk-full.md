# Runbook: Disk Full Recovery

**When to use:** Disk usage >90% on a pipeline host causing write failures.
**Estimated time:** 10-20 minutes
**Risk:** Low — only removes eligible artifacts

## Checklist

- [ ] 1. Identify which mount is full
  ```bash
  df -h
  ```

- [ ] 2. Check what is consuming space
  ```bash
  du -sh /var/log/airflow/* | sort -rh | head -20
  du -sh /tmp/spark-* | sort -rh | head -10
  du -sh /opt/dbt/target /opt/dbt/logs
  ```

- [ ] 3. Clear old Airflow logs (>7 days)
  ```bash
  python .agents/skills/pipeline-healing/scripts/clear_disk.py \
    --target /var/log/airflow \
    --free-gb 10
  ```

- [ ] 4. Clear Spark temp files
  ```bash
  python .agents/skills/pipeline-healing/scripts/clear_disk.py \
    --target spark-temp \
    --free-gb 5
  ```

- [ ] 5. Verify disk is now below 80% usage
  ```bash
  df -h
  ```

- [ ] 6. Re-trigger the failed pipeline job.

## Root Cause Notes

If disk fills up weekly, the log retention policy needs adjustment.
Check the Airflow log rotation config. File a ticket for infra to increase
disk or implement automated log cleanup via a scheduled DAG.
