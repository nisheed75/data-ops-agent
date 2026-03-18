# Data Ops Agent — Multi-Skill Pipeline Automation

An autonomous data operations agent powered by [Agent Skills](https://agentskills.io).
Monitors your pipelines, diagnoses failures, executes runbooks, and only pages humans
when it genuinely cannot resolve the issue itself.

## How It Works

Five skills compose into a coordinator that routes each incident to the right expertise:

| Skill | Purpose |
|---|---|
| `pipeline-diagnostics` | Understand what broke and why |
| `pipeline-healing` | Fix it safely (plan → validate → execute) |
| `anomaly-sentinel` | Detect problems before they become failures |
| `runbook-executor` | Run your team's documented playbooks |
| `incident-scribe` | Log everything and alert the right people |

The coordinator uses **progressive disclosure**: only skill names and descriptions
load at startup (~100 tokens each). Full instructions load only when a skill activates.

## Quick Start

```bash
# 1. Clone and install
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env with your Anthropic API key, Airflow URL, Slack webhook, etc.

# 3. Run
python src/coordinator.py --pipeline orders_daily --type job_failed

# Or run the full monitor loop
python src/pipeline_monitor.py
```

## Docker

```bash
cd deployment
docker-compose up --build
```

## Adding a New Skill

1. Create `.agents/skills/your-skill-name/SKILL.md`
2. Add a clear `description` — this is the routing trigger
3. Bundle any scripts in `scripts/` and reference docs in `references/`
4. The coordinator picks it up automatically on next start

## Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
.agents/skills/          # All five skills live here
src/                     # Coordinator, monitor, scheduler
tests/                   # Test suite
deployment/              # Dockerfile and docker-compose
config/                  # Pipeline configuration
```
