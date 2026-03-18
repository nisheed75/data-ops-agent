"""
Tests for the coordinator's skill routing and execution logic.
"""

import json
import pytest
from unittest.mock import patch, MagicMock

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


class TestSkillRouting:

    def _mock_claude_response(self, chain: list[str]):
        mock = MagicMock()
        mock.content = [MagicMock(text=json.dumps(chain))]
        return mock

    def test_failure_alert_routes_diagnostics_before_healing(self):
        """pipeline-diagnostics must always precede pipeline-healing."""
        from coordinator import route_alert

        alert = {
            "pipeline": "orders_daily",
            "type": "job_failed",
            "error_signature": "Out of memory",
        }
        with patch("coordinator.client") as mock_client:
            mock_client.messages.create.return_value = self._mock_claude_response(
                ["pipeline-diagnostics", "pipeline-healing", "incident-scribe"]
            )
            chain = route_alert(alert)

        assert chain.index("pipeline-diagnostics") < chain.index("pipeline-healing"), \
            "Diagnostics must run before healing"
        assert "incident-scribe" in chain, \
            "All failures must produce an incident record"

    def test_anomaly_alert_does_not_trigger_healing(self):
        """Anomaly warnings should not route to healing."""
        from coordinator import route_alert

        alert = {
            "pipeline": "revenue_hourly",
            "type": "anomaly_check",
            "severity": "warning",
        }
        with patch("coordinator.client") as mock_client:
            mock_client.messages.create.return_value = self._mock_claude_response(
                ["anomaly-sentinel", "incident-scribe"]
            )
            chain = route_alert(alert)

        assert "pipeline-healing" not in chain, \
            "Anomaly detection should not trigger healing"

    def test_data_quality_failure_skips_healing(self):
        """dbt assertion failures must not auto-heal."""
        from coordinator import route_alert

        alert = {
            "pipeline": "users_daily",
            "type": "job_failed",
            "error_signature": "not_null FAIL",
        }
        with patch("coordinator.client") as mock_client:
            mock_client.messages.create.return_value = self._mock_claude_response(
                ["pipeline-diagnostics", "incident-scribe"]
            )
            chain = route_alert(alert)

        assert "pipeline-healing" not in chain, \
            "Data quality failures must escalate, not auto-heal"

    def test_incident_scribe_is_last_in_chain(self):
        """incident-scribe should always be the final skill."""
        from coordinator import route_alert

        alert = {
            "pipeline": "orders_daily",
            "type": "job_failed",
            "error_signature": "connection pool exhausted",
        }
        with patch("coordinator.client") as mock_client:
            mock_client.messages.create.return_value = self._mock_claude_response(
                ["pipeline-diagnostics", "pipeline-healing", "incident-scribe"]
            )
            chain = route_alert(alert)

        if "incident-scribe" in chain:
            assert chain[-1] == "incident-scribe", \
                "incident-scribe must be the last skill in the chain"


class TestSkillExecution:

    def test_context_passes_between_skills(self):
        """Each skill must receive outputs from all previous skills."""
        from coordinator import execute_skill_chain

        alert = {"pipeline": "orders_daily", "type": "job_failed"}
        skill_chain = ["pipeline-diagnostics", "pipeline-healing"]

        call_count = 0
        captured_prompts = []

        def mock_create(**kwargs):
            nonlocal call_count
            call_count += 1
            captured_prompts.append(kwargs["messages"][0]["content"])
            mock = MagicMock()
            mock.content = [MagicMock(text=f"Output from skill {call_count}")]
            return mock

        with patch("coordinator.load_skill_body", return_value="## Mock skill instructions"), \
             patch("coordinator.client") as mock_client:
            mock_client.messages.create.side_effect = mock_create
            result = execute_skill_chain(alert, skill_chain)

        # The second skill's prompt should reference the first skill's output
        assert "pipeline-diagnostics" in captured_prompts[1], \
            "Second skill prompt must include first skill name for context"
        assert len(result["outputs"]) == 2

    def test_missing_skill_is_skipped_gracefully(self):
        """A missing skill should not crash the chain."""
        from coordinator import execute_skill_chain

        alert = {"pipeline": "orders_daily", "type": "job_failed"}
        skill_chain = ["nonexistent-skill"]

        result = execute_skill_chain(alert, skill_chain)
        assert "nonexistent-skill" in result["outputs"]
        assert "ERROR" in result["outputs"]["nonexistent-skill"]


class TestHealPlanValidation:

    def test_protected_path_is_blocked(self):
        sys.path.insert(0, str(Path(__file__).parent.parent / ".agents/skills/pipeline-healing/scripts"))
        from validate_heal import validate_plan

        plan = {"action": "clear_disk", "target": "/data/raw/orders/", "risk": "Low", "reversible": "Yes"}
        errors = validate_plan(plan)
        assert any("protected" in e.lower() for e in errors)

    def test_approval_required_service_is_blocked(self):
        from validate_heal import validate_plan

        plan = {"action": "restart_service", "target": "postgres", "risk": "High", "reversible": "Yes"}
        errors = validate_plan(plan)
        assert any("approval" in e.lower() for e in errors)

    def test_valid_plan_passes(self):
        from validate_heal import validate_plan

        plan = {
            "action": "restart_service",
            "target": "airflow-worker",
            "risk": "Low",
            "reversible": "Yes",
        }
        errors = validate_plan(plan)
        assert errors == []
