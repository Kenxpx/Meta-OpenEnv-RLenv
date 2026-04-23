"""ChiefFlow OpenEnv client."""

from __future__ import annotations

from typing import Any, Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult

try:
    from .models import ChiefFlowAction, ChiefFlowObservation, ChiefFlowState
except ImportError:
    from models import ChiefFlowAction, ChiefFlowObservation, ChiefFlowState


class ChiefFlowEnv(EnvClient[ChiefFlowAction, ChiefFlowObservation, ChiefFlowState]):
    """Client for the ChiefFlow environment."""

    def _step_payload(self, action: ChiefFlowAction) -> Dict[str, Any]:
        return action.model_dump(exclude_none=True)

    def _parse_result(self, payload: Dict[str, Any]) -> StepResult[ChiefFlowObservation]:
        obs_data = payload.get("observation", {})
        observation = ChiefFlowObservation.model_validate(
            {
                **obs_data,
                "done": payload.get("done", False),
                "reward": payload.get("reward"),
            }
        )
        return StepResult(
            observation=observation,
            reward=payload.get("reward"),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict[str, Any]) -> ChiefFlowState:
        return ChiefFlowState.model_validate(payload)
