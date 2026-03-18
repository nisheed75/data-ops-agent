# Failure Patterns Reference

Load this file when logs contain: OperationalError, ConnectionRefused,
TimeoutError, memory warnings, OOM signals, retry exhaustion, or data
quality assertion failures.

---

## Pattern: connection_pool_exhausted

**Signals:** "remaining connection slots", "Connection reset by peer", "too many connections"

**Typical cause:** Long-running analytical queries holding connections during
a batch load. The pool is not leaked — it is just too small for concurrent load.

**Resolution:** Check `pg_stat_activity` for idle-in-transaction sessions.
Terminate with `SELECT pg_terminate_backend(pid)`.
Runbook: `stale-connection-pool`

---

## Pattern: oom_kill

**Signals:** OOM kill in syslog, OutOfMemoryError in Spark logs, "memory limit exceeded"

**Typical cause:** Spark executor skew — one partition is 10x larger than
the others. The job runs fine 9 times out of 10, then fails on a bad date.

**Resolution:** Check partition size distribution. Apply salting if skew > 5x.
Runbook: `oom-recovery`

---

## Pattern: dbt_assertion_failure

**Signals:** "not_null FAIL", "accepted_values FAIL", "Assertion failed"

**Typical cause:** Upstream schema change — a nullable column was made NOT NULL,
or an enum value was added in the source system.

**Resolution:** Run `dbt test --select <failing_model>+` to isolate.
Check source schema changelog before any fixes. This is a DATA issue, not
an ops issue. Do NOT attempt automated healing. Escalate.

---

## Pattern: job_hang

**Signals:** "heartbeat missed", "zombie", "Task is in running state for more than"

**Typical cause:** Deadlock on the Airflow metadata DB, or a Celery worker
that died without releasing its task lock.

**Resolution:** Run `airflow tasks clear` for the stuck task. If the worker
is dead, restart the Celery worker process.
Runbook: none — use pipeline-healing skill restart directly.
