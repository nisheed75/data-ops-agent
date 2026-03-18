"""
Reset stale database connection pool by terminating idle-in-transaction sessions.
Requires DATABASE_URL environment variable.
"""

import argparse
import os
import sys

try:
    import psycopg2
except ImportError:
    print("ERROR: psycopg2 not installed. Run: pip install psycopg2-binary", file=sys.stderr)
    sys.exit(1)


IDLE_THRESHOLD_MINUTES = 10

TERMINATE_QUERY = """
SELECT pid, usename, application_name, state, query_start,
       pg_terminate_backend(pid) AS terminated
FROM pg_stat_activity
WHERE state = 'idle in transaction'
  AND query_start < NOW() - INTERVAL '{threshold} minutes'
  AND pid <> pg_backend_pid();
"""


def reset_pool(database_url: str, threshold_minutes: int = IDLE_THRESHOLD_MINUTES) -> list[dict]:
    conn = psycopg2.connect(database_url)
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(TERMINATE_QUERY.format(threshold=threshold_minutes))
    rows = cur.fetchall()
    cur.close()
    conn.close()

    terminated = [
        {"pid": r[0], "user": r[1], "app": r[2], "state": r[3], "since": str(r[4])}
        for r in rows
        if r[5]  # pg_terminate_backend returned True
    ]
    return terminated


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Terminate idle-in-transaction DB sessions.")
    parser.add_argument("--db", required=True, help="Database name (uses DATABASE_URL env var)")
    parser.add_argument("--threshold-minutes", type=int, default=IDLE_THRESHOLD_MINUTES)
    args = parser.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL environment variable not set.", file=sys.stderr)
        sys.exit(1)

    terminated = reset_pool(db_url, args.threshold_minutes)
    print(f"Terminated {len(terminated)} idle-in-transaction sessions:")
    for t in terminated:
        print(f"  PID {t['pid']} ({t['user']} / {t['app']}) — idle since {t['since']}")
