"""
Coordinator agent — routes pipeline alerts to the right skills.

Uses progressive disclosure: loads only name + description at startup,
then activates full skill instructions when a task matches.
"""

import json
import os
from pathlib import Path

from anthropic import Anthropic

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
SKILLS_DIR = Path(".agents/skills")


# ---------------------------------------------------------------------------
# Skill loading
# ---------------------------------------------------------------------------

def parse_skill_header(skill_md: Path) -> tuple[str, str]:
    """Extract name and description from SKILL.md YAML frontmatter."""
    try:
        import yaml
    except ImportError:
        raise SystemExit("pyyaml is required: pip install pyyaml")

    content = skill_md.read_text()
    parts = content.split("---", 2)
    if len(parts) < 3:
        return skill_md.parent.name, ""
    frontmatter = yaml.safe_load(parts[1])
    return frontmatter.get("name", ""), frontmatter.get("description", "")


def load_skill_registry() -> list[dict]:
    """
    Discovery phase: load only name + description from each skill.
    ~100 tokens per skill — this is the routing table.
    """
    registry = []
    if not SKILLS_DIR.exists():
        return registry
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        name, description = parse_skill_header(skill_md)
        registry.append({
            "name": name,
            "description": description,
            "path": str(skill_dir),
        })
    return registry


def load_skill_body(skill_name: str) -> str:
    """
    Activation phase: load full SKILL.md body when a skill is matched.
    """
    skill_md = SKILLS_DIR / skill_name / "SKILL.md"
    if not skill_md.exists():
        raise FileNotFoundError(f"Skill not found: {skill_name}")
    return skill_md.read_text()


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------

def build_routing_prompt(registry: list[dict], alert: dict) -> str:
    skill_list = "\n".join(
        f"- **{s['name']}**: {s['description'].strip()}" for s in registry
    )
    return f"""You are a data operations coordinator with access to these skills:

{skill_list}

An alert has been received:
```json
{json.dumps(alert, indent=2)}
```

Determine which skills to activate and in what order to resolve this alert.
Rules:
- pipeline-diagnostics must always run before pipeline-healing
- pipeline-healing must never run for dbt_assertion_failure patterns (data issue, not ops)
- incident-scribe should almost always be the last skill in the chain
- anomaly-sentinel is for proactive detection, not active failures
- runbook-executor only runs if diagnostics identifies a matching runbook pattern

Output ONLY a JSON array of skill names in execution order.
Example: ["pipeline-diagnostics", "runbook-executor", "incident-scribe"]
"""


def route_alert(alert: dict) -> list[str]:
    """Use Claude to route the alert to the right skill chain."""
    registry = load_skill_registry()
    prompt = build_routing_prompt(registry, alert)

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


# ---------------------------------------------------------------------------
# Execution
# ---------------------------------------------------------------------------

def execute_skill_chain(alert: dict, skill_chain: list[str]) -> dict:
    """
    Execute a chain of skills in order, passing full context between each.
    Each skill receives the alert + all previous skill outputs.
    """
    context: dict = {"alert": alert, "outputs": {}}

    for skill_name in skill_chain:
        print(f"\n▶  Activating: {skill_name}")

        try:
            skill_body = load_skill_body(skill_name)
        except FileNotFoundError as e:
            print(f"   WARNING: {e} — skipping")
            context["outputs"][skill_name] = f"ERROR: skill not found: {skill_name}"
            continue

        prompt = f"""You are executing the **{skill_name}** skill.

## Skill Instructions
{skill_body}

## Current Incident Context

**Alert:**
```json
{json.dumps(alert, indent=2)}
```

**Previous skill outputs:**
```json
{json.dumps(context['outputs'], indent=2)}
```

Follow the skill instructions exactly. For script executions, output the
exact command you would run. For structured outputs (diagnoses, heal plans,
incident reports), produce the full structured text using the templates
defined in the skill.
"""

        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )

        output = response.content[0].text
        context["outputs"][skill_name] = output
        print(f"   ✓ {skill_name} complete")

    return context


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def handle_alert(alert: dict) -> dict:
    """Full pipeline: discover skills → route → execute chain → log."""
    print(f"\n{'='*60}")
    print(f"🚨  Alert: {alert.get('pipeline')} | {alert.get('type')}")
    print(f"{'='*60}")

    skill_chain = route_alert(alert)
    print(f"\n📋  Skill chain: {' → '.join(skill_chain)}")

    result = execute_skill_chain(alert, skill_chain)
    log_incident(alert, result)

    return result


def log_incident(alert: dict, result: dict) -> None:
    from datetime import datetime
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"incident_{alert.get('pipeline', 'unknown')}_{ts}.json"
    log_path.write_text(json.dumps({"alert": alert, "result": result}, indent=2))
    print(f"\n📝  Incident logged → {log_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Route a pipeline alert through the skill chain.")
    parser.add_argument("--alert-json", help="JSON string of the alert")
    parser.add_argument("--pipeline", help="Pipeline name (for quick test)")
    parser.add_argument("--type", default="job_failed", dest="alert_type")
    parser.add_argument("--error", default="", dest="error_signature")
    args = parser.parse_args()

    if args.alert_json:
        alert = json.loads(args.alert_json)
    elif args.pipeline:
        alert = {
            "pipeline": args.pipeline,
            "type": args.alert_type,
            "error_signature": args.error_signature,
            "severity": "critical",
        }
    else:
        # Default demo alert
        alert = {
            "pipeline": "orders_daily",
            "type": "job_failed",
            "error_signature": "remaining connection slots are reserved",
            "severity": "critical",
        }

    handle_alert(alert)
