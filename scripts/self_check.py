"""Lightweight smoke checks for the ChiefFlow benchmark."""

from __future__ import annotations

from fastapi.testclient import TestClient

from chiefflow.models import ChiefFlowAction
from chiefflow.server.app import app
from chiefflow.server.chiefflow_environment import ChiefFlowEnvironment


PROBE_ACTIONS = {
    "calendar_conflict": ChiefFlowAction(
        action_type="search_calendar",
        query="board protected time availability",
    ),
    "inbox_escalation": ChiefFlowAction(
        action_type="search_policy",
        query="EU DPA legal rollout",
    ),
    "travel_replan": ChiefFlowAction(
        action_type="search_policy",
        query="board travel rail budget approval",
    ),
}


def run_environment_smoke() -> None:
    env = ChiefFlowEnvironment()
    for task_id, probe_action in PROBE_ACTIONS.items():
        observation = env.reset(task_id=task_id)
        assert observation.task_id == task_id
        assert observation.primary_theme == "Theme #3.1 Professional Tasks"
        assert observation.available_actions

        next_observation = env.step(probe_action)
        assert next_observation.task_id == task_id
        assert next_observation.steps_remaining < observation.steps_remaining


def run_http_smoke() -> None:
    client = TestClient(app)

    reset_response = client.post("/reset", json={"task_id": "calendar_conflict"})
    assert reset_response.status_code == 200, reset_response.text

    step_response = client.post(
        "/step",
        json={
            "action": {
                "action_type": "search_calendar",
                "query": "board protected time availability",
            }
        },
    )
    assert step_response.status_code == 200, step_response.text

    state_response = client.get("/state")
    assert state_response.status_code == 200, state_response.text
    assert state_response.json()["step_count"] == 1


def main() -> None:
    run_environment_smoke()
    run_http_smoke()
    print("ChiefFlow self-check passed.")


if __name__ == "__main__":
    main()
