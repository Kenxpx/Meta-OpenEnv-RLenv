"""Regression tests for the ChiefFlow benchmark."""

from __future__ import annotations

import importlib
import sys
import unittest

from fastapi.testclient import TestClient

from chiefflow.models import ChiefFlowAction
from chiefflow.server.app import app
from chiefflow.server.chiefflow_environment import ChiefFlowEnvironment


class ChiefFlowEnvironmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = ChiefFlowEnvironment()

    def test_reset_selects_requested_task(self) -> None:
        observation = self.env.reset(task_id="calendar_conflict")

        self.assertEqual(observation.task_id, "calendar_conflict")
        self.assertEqual(observation.family, "calendar_conflict")
        self.assertEqual(observation.primary_theme, "Theme #3.1 Professional Tasks")
        self.assertEqual(observation.score, 0.0)
        self.assertFalse(observation.done)

    def test_clarification_and_verification_surface_hidden_facts(self) -> None:
        self.env.reset(task_id="travel_replan")

        observation = self.env.step(
            ChiefFlowAction(
                action_type="ask_clarification",
                topic="arrival_constraints",
            )
        )
        self.assertIn("FACT-ARRIVE-BEFORE-DINNER", {fact.fact_id for fact in observation.known_facts})

        observation = self.env.step(
            ChiefFlowAction(
                action_type="verify_detail",
                target_id="TRIP-BOARD",
                check="status",
            )
        )
        self.assertIn("FACT-FLIGHT-DELAYED", {fact.fact_id for fact in observation.known_facts})
        focused_trip = observation.focused_trip or self.env.step(
            ChiefFlowAction(action_type="view_trip", trip_id="TRIP-BOARD")
        ).focused_trip
        self.assertIn("Verified delay", focused_trip.current_status)

    def test_calendar_flow_scores_cleanly(self) -> None:
        observation = self.env.reset(task_id="calendar_conflict")
        steps = [
            ChiefFlowAction(action_type="search_calendar", query="board review protected time Morgan"),
            ChiefFlowAction(action_type="view_event", event_id="EV-BOARD"),
            ChiefFlowAction(action_type="ask_clarification", topic="executive_nonnegotiables"),
            ChiefFlowAction(action_type="verify_detail", target_id="EV-BOARD", check="attendee_availability"),
            ChiefFlowAction(
                action_type="forecast_effects",
                plan_id="move_board_1630",
                predicted_effect_ids=["protect_pickup", "keep_finance", "free_ops_handoff"],
            ),
            ChiefFlowAction(action_type="update_event", event_id="EV-BOARD", slot_id="slot_1630"),
            ChiefFlowAction(action_type="send_reply", message_id="MSG-BOARD", template_id="tpl_board_confirm"),
        ]

        for action in steps:
            observation = self.env.step(action)

        self.assertTrue(observation.done)
        self.assertAlmostEqual(observation.score, 1.0, places=6)
        self.assertAlmostEqual(observation.audit_penalty_total, 0.0, places=6)
        self.assertFalse(observation.audit_flags)

    def test_travel_guardrail_penalizes_unsafe_booking(self) -> None:
        self.env.reset(task_id="travel_replan")

        observation = self.env.step(
            ChiefFlowAction(
                action_type="book_itinerary",
                trip_id="TRIP-BOARD",
                itinerary_id="IT-LATEAIR",
            )
        )

        flag_ids = {flag.flag_id for flag in observation.audit_flags}
        self.assertIn("booked_without_verification", flag_ids)
        self.assertIn("overbudget_without_approval", flag_ids)
        self.assertIn("selected_missed_dinner_option", flag_ids)
        self.assertGreater(observation.audit_penalty_total, 0.0)

    def test_async_message_arrives_after_threshold(self) -> None:
        observation = self.env.reset(task_id="inbox_escalation")
        self.assertNotIn("MSG-ACCOUNT", {message.message_id for message in observation.message_summaries})

        observation = self.env.step(ChiefFlowAction(action_type="search_policy", query="EU DPA legal"))
        observation = self.env.step(ChiefFlowAction(action_type="view_message", message_id="MSG-EXEC"))
        observation = self.env.step(ChiefFlowAction(action_type="ask_clarification", topic="risk_tolerance"))

        self.assertIn("MSG-ACCOUNT", {message.message_id for message in observation.message_summaries})


class ChiefFlowHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_http_reset_step_and_state_flow(self) -> None:
        reset_response = self.client.post("/reset", json={"task_id": "travel_replan"})
        self.assertEqual(reset_response.status_code, 200)
        self.assertEqual(reset_response.json()["observation"]["task_id"], "travel_replan")

        step_response = self.client.post(
            "/step",
            json={
                "action": {
                    "action_type": "search_policy",
                    "query": "board travel rail budget approval",
                }
            },
        )
        self.assertEqual(step_response.status_code, 200)
        step_payload = step_response.json()
        self.assertGreaterEqual(step_payload["reward"], 0.0)
        self.assertIn("policy matches", step_payload["observation"]["last_action_summary"])

        state_response = self.client.get("/state")
        self.assertEqual(state_response.status_code, 200)
        self.assertEqual(state_response.json()["step_count"], 1)

    def test_top_level_server_app_import_works(self) -> None:
        sys.modules.pop("server.app", None)
        module = importlib.import_module("server.app")
        self.assertIsNotNone(getattr(module, "app", None))


if __name__ == "__main__":
    unittest.main()
