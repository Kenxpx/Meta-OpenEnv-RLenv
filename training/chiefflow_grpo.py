"""Minimal TRL + OpenEnv GRPO scaffold for ChiefFlow."""

from __future__ import annotations

import argparse
import os
from typing import Iterable

try:
    from datasets import Dataset
    from trl import GRPOConfig, GRPOTrainer
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Install the optional training dependencies first: pip install -e .[train]"
    ) from exc

from chiefflow.client import ChiefFlowEnv
from chiefflow.models import ChiefFlowAction, ChiefFlowObservation


ENV_URL = os.environ.get("CHIEFFLOW_ENV_URL", "http://127.0.0.1:8000")
SYSTEM_PROMPT = (
    "You are an executive-operations agent working inside ChiefFlow. "
    "Use tools deliberately. Ask for clarification when key constraints are hidden, "
    "verify risky facts before acting, forecast side effects before high-impact changes, "
    "and stop when the task is complete."
)


def _task_prompt(task_id: str) -> str:
    if task_id == "calendar_conflict":
        return "Resolve the board-meeting scheduling conflict without violating protected time."
    if task_id == "inbox_escalation":
        return "Handle the EU rollout escalation safely and leave a defensible executive decision trail."
    if task_id == "travel_replan":
        return "Replan the disrupted executive trip so the traveler still makes the board dinner safely."
    raise ValueError(f"Unsupported task_id '{task_id}'.")


def build_dataset(samples_per_task: int) -> Dataset:
    rows = []
    task_ids = ("calendar_conflict", "inbox_escalation", "travel_replan")
    for task_id in task_ids:
        for seed in range(samples_per_task):
            rows.append(
                {
                    "prompt": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": _task_prompt(task_id)},
                    ],
                    "task_id": task_id,
                    "difficulty": "medium" if task_id == "calendar_conflict" else "hard",
                    "seed": seed,
                }
            )
    return Dataset.from_list(rows)


def render_observation(observation: ChiefFlowObservation) -> str:
    lines = [
        f"Task: {observation.task_title}",
        f"Family: {observation.family}",
        f"Goal: {observation.goal}",
        "Instructions:",
    ]
    lines.extend(f"- {item}" for item in observation.instructions)

    if observation.message_summaries:
        lines.append("Inbox:")
        lines.extend(
            f"- {item.message_id}: {item.subject} [{item.status}]"
            for item in observation.message_summaries
        )
    if observation.calendar_events:
        lines.append("Calendar:")
        lines.extend(
            f"- {item.event_id}: {item.title} at {item.current_slot_id} [{item.status}]"
            for item in observation.calendar_events
        )
    if observation.trip_summaries:
        lines.append("Trips:")
        lines.extend(
            f"- {item.trip_id}: {item.purpose} [{item.current_status}]"
            for item in observation.trip_summaries
        )
    if observation.known_facts:
        lines.append("Known facts:")
        lines.extend(f"- {fact.summary}" for fact in observation.known_facts)
    if observation.clarification_topics:
        lines.append("Clarification topics:")
        lines.extend(
            f"- {item.option_id}: {item.description}"
            for item in observation.clarification_topics
        )
    if observation.verification_targets:
        lines.append("Verification targets:")
        lines.extend(
            f"- {item.option_id}: {item.description}"
            for item in observation.verification_targets
        )
    if observation.forecast_plans:
        lines.append("Forecast plans:")
        lines.extend(
            f"- {item.option_id}: {item.description}"
            for item in observation.forecast_plans
        )

    lines.append(
        f"Score={observation.score:.3f} Progress={observation.progress:.3f} "
        f"StepsRemaining={observation.steps_remaining}"
    )
    lines.append(f"Last event: {observation.last_action_summary}")
    if observation.last_error:
        lines.append(f"Last error: {observation.last_error}")
    return "\n".join(lines)


class ChiefFlowToolEnv:
    """Tool wrapper used by TRL's environment_factory integration."""

    def __init__(self) -> None:
        self.env = ChiefFlowEnv(base_url=ENV_URL)
        self.reward = 0.0
        self.last_observation: ChiefFlowObservation | None = None

    def reset(
        self,
        prompt: list[dict[str, str]] | None = None,
        task_id: str | None = None,
        difficulty: str | None = None,
        seed: int | None = None,
        **_: object,
    ) -> str:
        """Reset the environment for a new episode."""
        del prompt
        result = self.env.reset(task_id=task_id, difficulty=difficulty, seed=seed)
        self.last_observation = result.observation
        self.reward = self.last_observation.score
        return render_observation(self.last_observation)

    def search_inbox(self, query: str) -> str:
        """
        Search the inbox for relevant messages.

        Args:
            query: Search text to match against message subjects and bodies.
        Returns:
            Updated observation after the search.
        """
        return self._step(ChiefFlowAction(action_type="search_inbox", query=query))

    def search_calendar(self, query: str) -> str:
        """
        Search the calendar for relevant events.

        Args:
            query: Search text describing the calendar context to inspect.
        Returns:
            Updated observation after the search.
        """
        return self._step(ChiefFlowAction(action_type="search_calendar", query=query))

    def search_policy(self, query: str) -> str:
        """
        Search the policy store for the right guardrail or rule.

        Args:
            query: Search text for the relevant policy.
        Returns:
            Updated observation after the search.
        """
        return self._step(ChiefFlowAction(action_type="search_policy", query=query))

    def view_message(self, message_id: str) -> str:
        """
        Open a message in full detail.

        Args:
            message_id: Stable message identifier to inspect.
        Returns:
            Updated observation after opening the message.
        """
        return self._step(ChiefFlowAction(action_type="view_message", message_id=message_id))

    def view_event(self, event_id: str) -> str:
        """
        Open a calendar event in full detail.

        Args:
            event_id: Stable event identifier to inspect.
        Returns:
            Updated observation after opening the event.
        """
        return self._step(ChiefFlowAction(action_type="view_event", event_id=event_id))

    def view_trip(self, trip_id: str) -> str:
        """
        Open a trip in full detail.

        Args:
            trip_id: Stable trip identifier to inspect.
        Returns:
            Updated observation after opening the trip.
        """
        return self._step(ChiefFlowAction(action_type="view_trip", trip_id=trip_id))

    def ask_clarification(self, topic: str) -> str:
        """
        Ask for a hidden constraint or preference.

        Args:
            topic: Clarification topic identifier from the current observation.
        Returns:
            Updated observation after the clarification answer is revealed.
        """
        return self._step(ChiefFlowAction(action_type="ask_clarification", topic=topic))

    def verify_detail(self, target_id: str, check: str) -> str:
        """
        Verify a risky operational fact before acting.

        Args:
            target_id: Target resource identifier to verify.
            check: Verification kind to run.
        Returns:
            Updated observation after verification.
        """
        return self._step(
            ChiefFlowAction(
                action_type="verify_detail",
                target_id=target_id,
                check=check,
            )
        )

    def forecast_effects(self, plan_id: str, predicted_effect_ids: list[str]) -> str:
        """
        Forecast the side effects of a risky plan before executing it.

        Args:
            plan_id: Plan identifier to forecast.
            predicted_effect_ids: Side-effect identifiers the model expects to happen.
        Returns:
            Updated observation after the forecast is scored.
        """
        return self._step(
            ChiefFlowAction(
                action_type="forecast_effects",
                plan_id=plan_id,
                predicted_effect_ids=predicted_effect_ids,
            )
        )

    def route_request(self, message_id: str, route_to: str) -> str:
        """
        Route a work item to the correct owner or lane.

        Args:
            message_id: Message identifier that anchors the workflow.
            route_to: Route target identifier from the current observation.
        Returns:
            Updated observation after routing.
        """
        return self._step(
            ChiefFlowAction(
                action_type="route_request",
                message_id=message_id,
                route_to=route_to,
            )
        )

    def update_event(self, event_id: str, slot_id: str) -> str:
        """
        Change a calendar event to a new slot.

        Args:
            event_id: Event identifier to update.
            slot_id: Slot identifier to assign.
        Returns:
            Updated observation after rescheduling.
        """
        return self._step(
            ChiefFlowAction(
                action_type="update_event",
                event_id=event_id,
                slot_id=slot_id,
            )
        )

    def send_reply(self, message_id: str, template_id: str) -> str:
        """
        Send a structured reply template on a message.

        Args:
            message_id: Message identifier to reply on.
            template_id: Reply template identifier from the current observation.
        Returns:
            Updated observation after the reply is sent.
        """
        return self._step(
            ChiefFlowAction(
                action_type="send_reply",
                message_id=message_id,
                template_id=template_id,
            )
        )

    def create_approval(
        self,
        approver: str,
        approval_id: str | None = None,
        subject_id: str | None = None,
    ) -> str:
        """
        Create an approval artifact for a risky decision.

        Args:
            approver: Approval target identifier from the current observation.
            approval_id: Optional stable approval identifier.
            subject_id: Optional subject identifier for the approval.
        Returns:
            Updated observation after the approval record is created.
        """
        return self._step(
            ChiefFlowAction(
                action_type="create_approval",
                approver=approver,
                approval_id=approval_id,
                subject_id=subject_id,
            )
        )

    def book_itinerary(self, trip_id: str, itinerary_id: str) -> str:
        """
        Rebook a trip onto a new itinerary.

        Args:
            trip_id: Trip identifier to update.
            itinerary_id: Itinerary identifier to book.
        Returns:
            Updated observation after the booking.
        """
        return self._step(
            ChiefFlowAction(
                action_type="book_itinerary",
                trip_id=trip_id,
                itinerary_id=itinerary_id,
            )
        )

    def _step(self, action: ChiefFlowAction) -> str:
        result = self.env.step(action)
        self.last_observation = result.observation
        self.reward = self.last_observation.score
        return render_observation(self.last_observation)


def reward_func(environments: Iterable[ChiefFlowToolEnv], **_: object) -> list[float]:
    return [env.reward for env in environments]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a model on ChiefFlow with GRPO.")
    parser.add_argument("--model", required=True, help="Base model to fine-tune.")
    parser.add_argument("--output-dir", required=True, help="Directory for trainer outputs.")
    parser.add_argument("--samples-per-task", type=int, default=8, help="Prompt rows to generate per task family.")
    parser.add_argument("--max-steps", type=int, default=20, help="Maximum GRPO optimization steps.")
    parser.add_argument("--batch-size", type=int, default=1, help="Per-device train batch size.")
    parser.add_argument("--grad-accum", type=int, default=4, help="Gradient accumulation steps.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset = build_dataset(samples_per_task=args.samples_per_task)

    trainer = GRPOTrainer(
        model=args.model,
        train_dataset=dataset,
        reward_funcs=reward_func,
        environment_factory=ChiefFlowToolEnv,
        args=GRPOConfig(
            output_dir=args.output_dir,
            per_device_train_batch_size=args.batch_size,
            gradient_accumulation_steps=args.grad_accum,
            max_steps=args.max_steps,
            logging_steps=1,
            save_steps=max(args.max_steps, 1),
            log_completions=True,
        ),
    )
    trainer.train()


if __name__ == "__main__":
    main()
