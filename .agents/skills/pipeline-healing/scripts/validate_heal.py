"""
Validate a heal plan before execution, and verify pipeline health post-heal.
Bundled as part of the pipeline-healing skill.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

PROTECTED_PATHS = [
    "/data/raw/",
    "/data/processed/",
    "/opt/postgres/",
]

SERVICES_REQUIRING_APPROVAL = [
    "postgres",
    "kafka",
    "zookeeper",
]

HIGH_RISK_IRREVERSIBLE_BLOCKED = True


def validate_plan(plan: dict) -> list[str]:
    errors = []

    action = plan.get("action", "")
    target = plan.get("target", "")
    risk = plan.get("risk", "Low")
    reversible = plan.get("reversible", "Yes")

    if action == "clear_disk":
        for protected in PROTECTED_PATHS:
            if target.startswith(protected):
                errors.append(f"BLOCKED: '{target}' is a protected path and cannot be cleared.")

    if action == "restart_service":
        if target in SERVICES_REQUIRING_APPROVAL:
            errors.append(f"BLOCKED: Restarting '{target}' requires manual DBA approval.")

    if risk == "High" and reversible == "No" and HIGH_RISK_IRREVERSIBLE_BLOCKED:
        errors.append("BLOCKED: High-risk irreversible actions require human approval.")

    return errors


def post_check(pipeline_name: str) -> bool:
    """Run the diagnostics health check script and return True if pipeline is healthy."""
    health_script = Path(".agents/skills/pipeline-diagnostics/scripts/check_health.sh")
    if not health_script.exists():
        print(f"Warning: health check script not found at {health_script}", file=sys.stderr)
        return False

    result = subprocess.run(
        ["bash", str(health_script), pipeline_name],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
    return result.returncode == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate a heal plan or run a post-heal check.")
    parser.add_argument("--plan-json", help="JSON string of the heal plan to validate")
    parser.add_argument("--post-check", help="Pipeline name to check after healing")
    args = parser.parse_args()

    if args.plan_json:
        try:
            plan = json.loads(args.plan_json)
        except json.JSONDecodeError as e:
            print(f"ERROR: Invalid JSON: {e}", file=sys.stderr)
            sys.exit(1)

        errors = validate_plan(plan)
        if errors:
            for err in errors:
                print(err, file=sys.stderr)
            sys.exit(1)

        print("Plan validated OK — safe to proceed.")
        sys.exit(0)

    if args.post_check:
        ok = post_check(args.post_check)
        if ok:
            print(f"Post-heal check PASSED for {args.post_check}")
        else:
            print(f"Post-heal check FAILED for {args.post_check} — escalate.", file=sys.stderr)
        sys.exit(0 if ok else 1)

    parser.print_help()
    sys.exit(1)
