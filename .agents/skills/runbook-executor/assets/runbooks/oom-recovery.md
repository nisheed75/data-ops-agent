# Runbook: OOM Recovery

**When to use:** Spark job killed by OOM, or OutOfMemoryError in job logs.
**Estimated time:** 15-30 minutes
**Risk:** Low for inspection; Medium if repartitioning is required

## Checklist

- [ ] 1. Confirm OOM kill in syslog
  ```bash
  grep -i "out of memory\|oom kill" /var/log/syslog | tail -20
  ```

- [ ] 2. Check partition skew in the failing Spark job
  Look for executor that used significantly more memory than peers in Spark UI.

- [ ] 3. If skew confirmed: add repartition hint to the dbt/Spark model
  ```python
  df.repartition(200, partition_col)  # or apply salt key
  ```

- [ ] 4. If no skew: increase executor memory in spark-defaults.conf
  ```
  spark.executor.memory=8g  # up from default 4g
  ```

- [ ] 5. Re-trigger the failed job
  ```bash
  airflow dags trigger <pipeline_name>
  ```

- [ ] 6. Monitor Spark UI for memory usage across executors.
  Success: all executors stay below 80% memory utilization.

## Root Cause Notes

Recurring OOM on the same pipeline usually means a data volume growth
problem. Check if source row counts have grown >2x in the past 30 days.
If so, this is a capacity planning issue — file a ticket for infra review.
