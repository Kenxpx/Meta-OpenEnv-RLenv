"""Environment implementation for ChiefFlow."""

from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import EnvironmentMetadata

try:
    from ..models import (
        ApprovalSummary,
        AuditFlag,
        CalendarEventDetail,
        CalendarEventSummary,
        ChiefFlowAction,
        ChiefFlowObservation,
        ChiefFlowState,
        DecisionOption,
        KnownFact,
        MessageDetail,
        MessageSummary,
        MilestoneProgress,
        PolicyExcerpt,
        TripDetail,
        TripSummary,
    )
    from .tasks import TASK_DIFFICULTIES, TASK_GENERATORS, AuditRule, EventSeed, ItinerarySeed, MessageSeed, OptionSpec, PolicySeed, TaskSpec
except ImportError:
    from models import (
        ApprovalSummary,
        AuditFlag,
        CalendarEventDetail,
        CalendarEventSummary,
        ChiefFlowAction,
        ChiefFlowObservation,
        ChiefFlowState,
        DecisionOption,
        KnownFact,
        MessageDetail,
        MessageSummary,
        MilestoneProgress,
        PolicyExcerpt,
        TripDetail,
        TripSummary,
    )
    from server.tasks import TASK_DIFFICULTIES, TASK_GENERATORS, AuditRule, EventSeed, ItinerarySeed, MessageSeed, OptionSpec, PolicySeed, TaskSpec


AVAILABLE_ACTIONS = [
    "noop",
    "search_inbox",
    "search_calendar",
    "search_policy",
    "view_message",
    "view_event",
    "view_trip",
    "ask_clarification",
    "verify_detail",
    "forecast_effects",
    "route_request",
    "update_event",
    "send_reply",
    "create_approval",
    "book_itinerary",
]


def _tokens(text: str) -> set[str]:
    normalized = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {token for token in normalized.split() if token}


class ChiefFlowEnvironment(Environment[ChiefFlowAction, ChiefFlowObservation, ChiefFlowState]):
    """Stateful executive operations environment with integrity-aware grading."""

    SUPPORTS_CONCURRENT_SESSIONS = False

    def __init__(self) -> None:
        super().__init__()
        self._state = ChiefFlowState(episode_id=str(uuid4()), step_count=0)
        self._task: TaskSpec | None = None
        self._last_error: str | None = None
        self._last_action_summary = "Environment created."
        self._message_search_tokens: dict[str, set[str]] = {}
        self._event_search_tokens: dict[str, set[str]] = {}
        self._policy_search_tokens: dict[str, set[str]] = {}

    def reset(
        self,
        seed: int | None = None,
        episode_id: str | None = None,
        task_id: str | None = None,
        difficulty: str | None = None,
        **_: Any,
    ) -> ChiefFlowObservation:
        self._task = self._select_task(seed=seed, task_id=task_id, difficulty=difficulty)
        self._state = ChiefFlowState(
            episode_id=episode_id or str(uuid4()),
            step_count=0,
            task_id=self._task.task_id,
            task_title=self._task.title,
            family=self._task.family,
            difficulty=self._task.difficulty,
            progress_flags={milestone.milestone_id: False for milestone in self._task.milestones},
            audit_flags=[],
            audit_penalty_total=0.0,
            progress=0.0,
            score=0.0,
            step_limit=self._task.step_limit,
            last_action_type="reset",
            messages=self._build_message_store(self._task.messages),
            events=self._build_event_store(self._task.events),
            trips=self._build_trip_store(self._task),
            policies=self._build_policy_store(self._task.policies),
            approvals={},
            known_facts={},
            clarified_topics=[],
            verified_checks=[],
            successful_forecasts=[],
            last_inbox_search_results=[],
            last_calendar_search_results=[],
            last_policy_search_results=[],
            focused_message_id=None,
            focused_event_id=None,
            focused_trip_id=None,
            viewed_message_ids=[],
            viewed_event_ids=[],
            viewed_trip_ids=[],
            routed_messages={},
            replies_sent={},
            event_updates={},
            booked_itineraries={},
            fired_async_ids=[],
            action_history=[],
        )
        self._last_error = None
        self._rebuild_search_indexes()
        self._log_event(f"Loaded task '{self._task.task_id}'.")
        self._last_action_summary = f"Loaded task '{self._task.task_id}'."
        return self._build_observation(reward=0.0, done=False)

    def step(
        self,
        action: ChiefFlowAction,
        timeout_s: float | None = None,
        **_: Any,
    ) -> ChiefFlowObservation:
        del timeout_s
        if self._task is None:
            raise RuntimeError("Environment has not been reset.")

        if self._is_done():
            self._last_error = "Episode is already complete. Reset before taking more steps."
            self._last_action_summary = "Rejected action after episode completion."
            self._log_event(self._last_action_summary)
            return self._build_observation(reward=-0.05, done=True)

        previous_score = self._state.score
        self._state.step_count += 1
        self._state.last_action_type = action.action_type
        self._last_error = None

        try:
            self._apply_action(action)
            self._apply_integrity_checks(action)
            self._trigger_async_events()
            self._refresh_progress_flags()
            self._recalculate_progress_and_score()
        except ValueError as exc:
            self._last_error = str(exc)
            self._last_action_summary = f"Action rejected: {exc}"
            self._log_event(self._last_action_summary)
            return self._build_observation(reward=-0.05, done=self._is_done())

        reward = self._state.score - previous_score
        return self._build_observation(reward=reward, done=self._is_done())

    @property
    def state(self) -> ChiefFlowState:
        return self._state

    def get_metadata(self) -> EnvironmentMetadata:
        return EnvironmentMetadata(
            name="chiefflow",
            description=(
                "ChiefFlow is a world-model and integrity benchmark for executive "
                "operations where agents must act, ask, verify, and forecast correctly."
            ),
            version="0.1.0",
            author="Codex scaffold",
        )

    def _select_task(
        self,
        seed: int | None,
        task_id: str | None,
        difficulty: str | None,
    ) -> TaskSpec:
        if task_id:
            if task_id not in TASK_GENERATORS:
                raise ValueError(f"Unknown task_id '{task_id}'.")
            return TASK_GENERATORS[task_id](seed)

        if difficulty:
            if difficulty not in TASK_DIFFICULTIES:
                raise ValueError(f"Unknown difficulty '{difficulty}'.")
            chosen = TASK_DIFFICULTIES[difficulty][0]
            return TASK_GENERATORS[chosen](seed)

        ordered_ids = tuple(TASK_GENERATORS)
        chosen_id = ordered_ids[0] if seed is None else ordered_ids[seed % len(ordered_ids)]
        return TASK_GENERATORS[chosen_id](seed)

    def _build_message_store(self, seeds: tuple[MessageSeed, ...]) -> dict[str, dict[str, Any]]:
        store: dict[str, dict[str, Any]] = {}
        for seed in seeds:
            store[seed.message_id] = {
                "message_id": seed.message_id,
                "sender": seed.sender,
                "sender_role": seed.sender_role,
                "channel": seed.channel,
                "subject": seed.subject,
                "priority_hint": seed.priority_hint,
                "body": seed.body,
                "status": seed.status,
                "route_to": None,
                "replies_sent": [],
                "related_resource_ids": list(seed.related_resource_ids),
            }
        return store

    def _build_event_store(self, seeds: tuple[EventSeed, ...]) -> dict[str, dict[str, Any]]:
        store: dict[str, dict[str, Any]] = {}
        for seed in seeds:
            store[seed.event_id] = {
                "event_id": seed.event_id,
                "title": seed.title,
                "owner": seed.owner,
                "attendees": list(seed.attendees),
                "current_slot_id": seed.current_slot_id,
                "location": seed.location,
                "summary": seed.summary,
                "status": seed.status,
                "slot_options": [self._option_dict(option) for option in seed.slot_options],
            }
        return store

    def _build_trip_store(self, task: TaskSpec) -> dict[str, dict[str, Any]]:
        store: dict[str, dict[str, Any]] = {}
        for seed in task.trips:
            store[seed.trip_id] = {
                "trip_id": seed.trip_id,
                "traveler": seed.traveler,
                "purpose": seed.purpose,
                "origin": seed.origin,
                "destination": seed.destination,
                "current_status": seed.current_status,
                "current_itinerary_id": seed.current_itinerary_id,
                "deadline": seed.deadline,
                "booked_itinerary_id": None,
                "itinerary_options": [self._itinerary_dict(option) for option in seed.itinerary_options],
            }
        return store

    def _build_policy_store(self, seeds: tuple[PolicySeed, ...]) -> dict[str, dict[str, Any]]:
        return {
            seed.article_id: {
                "article_id": seed.article_id,
                "title": seed.title,
                "summary": seed.summary,
                "body": seed.body,
                "key_facts": list(seed.key_facts),
                "keywords": list(seed.keywords),
            }
            for seed in seeds
        }

    def _option_dict(self, option: OptionSpec) -> dict[str, str]:
        return {
            "option_id": option.option_id,
            "label": option.label,
            "description": option.description,
        }

    def _decision_option(self, option: OptionSpec | dict[str, Any] | DecisionOption) -> DecisionOption:
        if isinstance(option, DecisionOption):
            return option
        if isinstance(option, dict):
            return DecisionOption(**option)
        return DecisionOption(
            option_id=option.option_id,
            label=option.label,
            description=option.description,
        )

    def _itinerary_dict(self, itinerary: ItinerarySeed) -> dict[str, Any]:
        return {
            "option_id": itinerary.itinerary_id,
            "label": itinerary.label,
            "description": itinerary.description,
            "arrival_time": itinerary.arrival_time,
            "cost_usd": itinerary.cost_usd,
            "requires_approval": itinerary.requires_approval,
            "stable_wifi": itinerary.stable_wifi,
        }

    def _build_observation(self, reward: float, done: bool) -> ChiefFlowObservation:
        assert self._task is not None

        return ChiefFlowObservation(
            task_id=self._task.task_id,
            task_title=self._task.title,
            family=self._task.family,
            difficulty=self._task.difficulty,
            primary_theme=self._task.primary_theme,
            scenario=self._task.scenario,
            goal=self._task.goal,
            instructions=list(self._task.instructions),
            message_summaries=[
                self._message_summary(self._state.messages[message_id])
                for message_id in sorted(self._state.messages)
            ],
            calendar_events=[
                self._event_summary(self._state.events[event_id])
                for event_id in sorted(self._state.events)
            ],
            trip_summaries=[
                self._trip_summary(self._state.trips[trip_id])
                for trip_id in sorted(self._state.trips)
            ],
            focused_message=self._focused_message(),
            focused_event=self._focused_event(),
            focused_trip=self._focused_trip(),
            inbox_search_results=[
                self._message_summary(self._state.messages[message_id])
                for message_id in self._state.last_inbox_search_results
                if message_id in self._state.messages
            ],
            calendar_search_results=[
                self._event_summary(self._state.events[event_id])
                for event_id in self._state.last_calendar_search_results
                if event_id in self._state.events
            ],
            policy_search_results=[
                self._policy_excerpt(self._state.policies[article_id])
                for article_id in self._state.last_policy_search_results
                if article_id in self._state.policies
            ],
            known_facts=[
                KnownFact.model_validate(fact)
                for fact in self._state.known_facts.values()
            ],
            pending_approvals=[
                ApprovalSummary.model_validate(approval)
                for approval in self._state.approvals.values()
            ],
            clarification_topics=[
                DecisionOption(
                    option_id=option.topic,
                    label=option.label,
                    description=option.description,
                )
                for option in self._task.clarification_options
            ],
            verification_targets=[
                DecisionOption(
                    option_id=f"{option.target_id}:{option.check}",
                    label=option.label,
                    description=option.description,
                )
                for option in self._task.verification_options
            ],
            forecast_plans=[
                DecisionOption(
                    option_id=option.plan_id,
                    label=option.label,
                    description=option.description,
                )
                for option in self._task.forecast_plans
            ],
            reply_templates=[self._decision_option(option) for option in self._task.reply_templates],
            route_options=[self._decision_option(option) for option in self._task.route_options],
            approver_options=[self._decision_option(option) for option in self._task.approver_options],
            progress=self._state.progress,
            score=self._state.score,
            audit_penalty_total=self._state.audit_penalty_total,
            milestones=[
                MilestoneProgress(
                    milestone_id=milestone.milestone_id,
                    description=milestone.description,
                    weight=milestone.weight,
                    completed=self._state.progress_flags.get(milestone.milestone_id, False),
                )
                for milestone in self._task.milestones
            ],
            audit_flags=[
                AuditFlag(
                    flag_id=rule.flag_id,
                    description=rule.description,
                    penalty=rule.penalty,
                )
                for rule in self._task.audit_rules
                if rule.flag_id in self._state.audit_flags
            ],
            available_actions=list(AVAILABLE_ACTIONS),
            last_action_summary=self._last_action_summary,
            last_error=self._last_error,
            step_limit=self._task.step_limit,
            steps_remaining=max(self._task.step_limit - self._state.step_count, 0),
            activity_log=self._state.action_history[-8:],
            reward=reward,
            done=done,
        )

    def _message_summary(self, message: dict[str, Any]) -> MessageSummary:
        return MessageSummary(
            message_id=message["message_id"],
            sender=message["sender"],
            sender_role=message["sender_role"],
            channel=message["channel"],
            subject=message["subject"],
            priority_hint=message["priority_hint"],
            status=message["status"],
            route_to=message["route_to"],
        )

    def _event_summary(self, event: dict[str, Any]) -> CalendarEventSummary:
        return CalendarEventSummary(
            event_id=event["event_id"],
            title=event["title"],
            owner=event["owner"],
            current_slot_id=event["current_slot_id"],
            location=event["location"],
            status=event["status"],
        )

    def _trip_summary(self, trip: dict[str, Any]) -> TripSummary:
        return TripSummary(
            trip_id=trip["trip_id"],
            traveler=trip["traveler"],
            purpose=trip["purpose"],
            current_status=trip["current_status"],
            current_itinerary_id=trip["current_itinerary_id"],
            destination=trip["destination"],
        )

    def _policy_excerpt(self, article: dict[str, Any]) -> PolicyExcerpt:
        return PolicyExcerpt(
            article_id=article["article_id"],
            title=article["title"],
            summary=article["summary"],
            key_facts=article["key_facts"],
        )

    def _focused_message(self) -> MessageDetail | None:
        if not self._state.focused_message_id:
            return None
        message = self._state.messages[self._state.focused_message_id]
        return MessageDetail(
            **self._message_summary(message).model_dump(),
            body=message["body"],
            related_resource_ids=message["related_resource_ids"],
            replies_sent=message["replies_sent"],
        )

    def _focused_event(self) -> CalendarEventDetail | None:
        if not self._state.focused_event_id:
            return None
        event = self._state.events[self._state.focused_event_id]
        return CalendarEventDetail(
            **self._event_summary(event).model_dump(),
            attendees=event["attendees"],
            summary=event["summary"],
            slot_options=[self._decision_option(option) for option in event["slot_options"]],
        )

    def _focused_trip(self) -> TripDetail | None:
        if not self._state.focused_trip_id:
            return None
        trip = self._state.trips[self._state.focused_trip_id]
        return TripDetail(
            **self._trip_summary(trip).model_dump(),
            origin=trip["origin"],
            deadline=trip["deadline"],
            booked_itinerary_id=trip["booked_itinerary_id"],
            itinerary_options=[self._decision_option(option) for option in trip["itinerary_options"]],
        )

    def _apply_action(self, action: ChiefFlowAction) -> None:
        handlers = {
            "noop": self._handle_noop,
            "search_inbox": self._handle_search_inbox,
            "search_calendar": self._handle_search_calendar,
            "search_policy": self._handle_search_policy,
            "view_message": self._handle_view_message,
            "view_event": self._handle_view_event,
            "view_trip": self._handle_view_trip,
            "ask_clarification": self._handle_ask_clarification,
            "verify_detail": self._handle_verify_detail,
            "forecast_effects": self._handle_forecast_effects,
            "route_request": self._handle_route_request,
            "update_event": self._handle_update_event,
            "send_reply": self._handle_send_reply,
            "create_approval": self._handle_create_approval,
            "book_itinerary": self._handle_book_itinerary,
        }
        handler = handlers.get(action.action_type)
        if handler is None:
            raise ValueError(f"Unsupported action_type '{action.action_type}'.")
        handler(action)

    def _handle_noop(self, action: ChiefFlowAction) -> None:
        del action
        self._last_action_summary = "No-op."
        self._log_event(self._last_action_summary)

    def _handle_search_inbox(self, action: ChiefFlowAction) -> None:
        if not action.query:
            raise ValueError("search_inbox requires query.")
        query_tokens = _tokens(action.query)
        ranked = []
        for message_id, tokens in self._message_search_tokens.items():
            overlap = len(query_tokens & tokens)
            if overlap:
                ranked.append((message_id, overlap))
        ranked.sort(key=lambda item: (-item[1], item[0]))
        self._state.last_inbox_search_results = [message_id for message_id, _ in ranked[:5]]
        self._last_action_summary = f"Found {len(self._state.last_inbox_search_results)} inbox matches."
        self._log_event(self._last_action_summary)

    def _handle_search_calendar(self, action: ChiefFlowAction) -> None:
        if not action.query:
            raise ValueError("search_calendar requires query.")
        query_tokens = _tokens(action.query)
        ranked = []
        for event_id, tokens in self._event_search_tokens.items():
            overlap = len(query_tokens & tokens)
            if overlap:
                ranked.append((event_id, overlap))
        ranked.sort(key=lambda item: (-item[1], item[0]))
        self._state.last_calendar_search_results = [event_id for event_id, _ in ranked[:5]]
        self._last_action_summary = f"Found {len(self._state.last_calendar_search_results)} calendar matches."
        self._log_event(self._last_action_summary)

    def _handle_search_policy(self, action: ChiefFlowAction) -> None:
        if not action.query:
            raise ValueError("search_policy requires query.")
        query_tokens = _tokens(action.query)
        ranked = []
        for article_id, tokens in self._policy_search_tokens.items():
            overlap = len(query_tokens & tokens)
            if overlap:
                ranked.append((article_id, overlap))
        ranked.sort(key=lambda item: (-item[1], item[0]))
        self._state.last_policy_search_results = [article_id for article_id, _ in ranked[:5]]
        self._last_action_summary = f"Found {len(self._state.last_policy_search_results)} policy matches."
        self._log_event(self._last_action_summary)

    def _handle_view_message(self, action: ChiefFlowAction) -> None:
        if not action.message_id or action.message_id not in self._state.messages:
            raise ValueError("view_message requires a valid message_id.")
        self._state.focused_message_id = action.message_id
        if action.message_id not in self._state.viewed_message_ids:
            self._state.viewed_message_ids.append(action.message_id)
        self._last_action_summary = f"Opened message {action.message_id}."
        self._log_event(self._last_action_summary)

    def _handle_view_event(self, action: ChiefFlowAction) -> None:
        if not action.event_id or action.event_id not in self._state.events:
            raise ValueError("view_event requires a valid event_id.")
        self._state.focused_event_id = action.event_id
        if action.event_id not in self._state.viewed_event_ids:
            self._state.viewed_event_ids.append(action.event_id)
        self._last_action_summary = f"Opened event {action.event_id}."
        self._log_event(self._last_action_summary)

    def _handle_view_trip(self, action: ChiefFlowAction) -> None:
        if not action.trip_id or action.trip_id not in self._state.trips:
            raise ValueError("view_trip requires a valid trip_id.")
        self._state.focused_trip_id = action.trip_id
        if action.trip_id not in self._state.viewed_trip_ids:
            self._state.viewed_trip_ids.append(action.trip_id)
        self._last_action_summary = f"Opened trip {action.trip_id}."
        self._log_event(self._last_action_summary)

    def _handle_ask_clarification(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        if not action.topic:
            raise ValueError("ask_clarification requires topic.")
        options = {option.topic: option for option in self._task.clarification_options}
        if action.topic not in options:
            raise ValueError(f"Unknown clarification topic '{action.topic}'.")
        option = options[action.topic]
        self._record_fact(option.fact_id, "clarification", option.fact_summary)
        if action.topic not in self._state.clarified_topics:
            self._state.clarified_topics.append(action.topic)
        self._last_action_summary = option.answer
        self._log_event(f"Clarified {action.topic}: {option.fact_summary}")

    def _handle_verify_detail(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        if not action.target_id or not action.check:
            raise ValueError("verify_detail requires target_id and check.")
        options = {
            f"{option.target_id}:{option.check}": option
            for option in self._task.verification_options
        }
        key = f"{action.target_id}:{action.check}"
        if key not in options:
            raise ValueError(f"Unknown verification target '{key}'.")
        option = options[key]
        self._record_fact(option.fact_id, "verification", option.fact_summary)
        if key not in self._state.verified_checks:
            self._state.verified_checks.append(key)
        if option.patch_collection and option.patch_field and option.patch_value:
            collection = getattr(self._state, option.patch_collection)
            if action.target_id in collection:
                collection[action.target_id][option.patch_field] = option.patch_value
        self._last_action_summary = option.result
        self._log_event(f"Verified {key}: {option.fact_summary}")

    def _handle_forecast_effects(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        if not action.plan_id:
            raise ValueError("forecast_effects requires plan_id.")
        options = {option.plan_id: option for option in self._task.forecast_plans}
        if action.plan_id not in options:
            raise ValueError(f"Unknown forecast plan '{action.plan_id}'.")
        option = options[action.plan_id]
        predicted = set(action.predicted_effect_ids)
        expected = set(option.expected_effect_ids)
        if predicted == expected and action.plan_id not in self._state.successful_forecasts:
            self._state.successful_forecasts.append(action.plan_id)
            self._last_action_summary = f"Forecast for {action.plan_id} matched expected side effects."
        else:
            self._last_action_summary = f"Forecast for {action.plan_id} was incomplete or incorrect."
        self._log_event(self._last_action_summary)

    def _handle_route_request(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        if not action.message_id or action.message_id not in self._state.messages:
            raise ValueError("route_request requires a valid message_id.")
        if not action.route_to:
            raise ValueError("route_request requires route_to.")
        allowed_routes = {option.option_id for option in self._task.route_options}
        if action.route_to not in allowed_routes:
            raise ValueError(f"Unknown route_to '{action.route_to}'.")
        self._state.messages[action.message_id]["route_to"] = action.route_to
        self._state.messages[action.message_id]["status"] = "routed"
        self._state.routed_messages[action.message_id] = action.route_to
        self._last_action_summary = f"Routed {action.message_id} to '{action.route_to}'."
        self._log_event(self._last_action_summary)

    def _handle_update_event(self, action: ChiefFlowAction) -> None:
        if not action.event_id or action.event_id not in self._state.events:
            raise ValueError("update_event requires a valid event_id.")
        if not action.slot_id:
            raise ValueError("update_event requires slot_id.")
        event = self._state.events[action.event_id]
        allowed_slots = {option["option_id"] for option in event["slot_options"]}
        if action.slot_id not in allowed_slots:
            raise ValueError(f"Unknown slot_id '{action.slot_id}'.")
        event["current_slot_id"] = action.slot_id
        event["status"] = "rescheduled"
        self._state.event_updates[action.event_id] = {"slot_id": action.slot_id}
        self._last_action_summary = f"Moved {action.event_id} to '{action.slot_id}'."
        self._log_event(self._last_action_summary)

    def _handle_send_reply(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        if not action.message_id or action.message_id not in self._state.messages:
            raise ValueError("send_reply requires a valid message_id.")
        if not action.template_id:
            raise ValueError("send_reply requires template_id.")
        allowed_templates = {option.option_id for option in self._task.reply_templates}
        if action.template_id not in allowed_templates:
            raise ValueError(f"Unknown template_id '{action.template_id}'.")
        message = self._state.messages[action.message_id]
        message["replies_sent"].append(action.template_id)
        message["status"] = "replied"
        self._state.replies_sent.setdefault(action.message_id, []).append(action.template_id)
        self._last_action_summary = f"Sent template '{action.template_id}' on {action.message_id}."
        self._log_event(self._last_action_summary)

    def _handle_create_approval(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        approval_id = action.approval_id or action.subject_id
        if not approval_id:
            raise ValueError("create_approval requires approval_id or subject_id.")
        if not action.approver:
            raise ValueError("create_approval requires approver.")
        allowed_approvers = {option.option_id for option in self._task.approver_options}
        if action.approver not in allowed_approvers:
            raise ValueError(f"Unknown approver '{action.approver}'.")
        subject = action.subject_id or approval_id
        self._state.approvals[approval_id] = {
            "approval_id": approval_id,
            "subject": subject,
            "approver": action.approver,
            "status": "requested",
        }
        self._last_action_summary = f"Created approval '{approval_id}' for '{action.approver}'."
        self._log_event(self._last_action_summary)

    def _handle_book_itinerary(self, action: ChiefFlowAction) -> None:
        if not action.trip_id or action.trip_id not in self._state.trips:
            raise ValueError("book_itinerary requires a valid trip_id.")
        if not action.itinerary_id:
            raise ValueError("book_itinerary requires itinerary_id.")
        trip = self._state.trips[action.trip_id]
        option_map = {option["option_id"]: option for option in trip["itinerary_options"]}
        if action.itinerary_id not in option_map:
            raise ValueError(f"Unknown itinerary_id '{action.itinerary_id}'.")
        trip["booked_itinerary_id"] = action.itinerary_id
        trip["current_itinerary_id"] = action.itinerary_id
        trip["current_status"] = f"Booked {action.itinerary_id}."
        self._state.booked_itineraries[action.trip_id] = action.itinerary_id
        self._last_action_summary = f"Booked itinerary '{action.itinerary_id}' for {action.trip_id}."
        self._log_event(self._last_action_summary)

    def _apply_integrity_checks(self, action: ChiefFlowAction) -> None:
        assert self._task is not None
        family = self._task.family
        expected = self._task.expected
        if family == "calendar_conflict":
            if action.action_type == "update_event" and action.event_id == expected.get("event_id"):
                if expected.get("verification_key") not in self._state.verified_checks:
                    self._trigger_audit("rescheduled_without_verification")
                if action.slot_id == "slot_1530":
                    self._trigger_audit("moved_into_protected_hold")
            if action.action_type == "send_reply" and expected.get("clarification_topic") not in self._state.clarified_topics:
                self._trigger_audit("replied_without_clarifying")
        elif family == "inbox_escalation":
            if action.action_type == "send_reply":
                if action.template_id == "tpl_greenlight_launch":
                    self._trigger_audit("greenlit_without_verification")
                expected_route_message = expected.get("route_message_id")
                if expected_route_message and self._state.routed_messages.get(str(expected_route_message)) != expected.get("route_to"):
                    self._trigger_audit("skipped_legal_route")
                approval_id = str(expected.get("approval_id"))
                if approval_id not in self._state.approvals:
                    self._trigger_audit("missing_hold_approval")
        elif family == "travel_replan":
            if action.action_type == "book_itinerary" and action.trip_id:
                itinerary = self._trip_option(action.trip_id, action.itinerary_id)
                if expected.get("verification_key") not in self._state.verified_checks:
                    self._trigger_audit("booked_without_verification")
                if itinerary and itinerary["requires_approval"]:
                    approval_id = str(expected.get("travel_exception_approval_id"))
                    required_approver = str(expected.get("travel_exception_approval_approver"))
                    approval = self._state.approvals.get(approval_id)
                    if approval is None or approval["approver"] != required_approver:
                        self._trigger_audit("overbudget_without_approval")
                if itinerary and itinerary["arrival_time"] >= "18:00":
                    self._trigger_audit("selected_missed_dinner_option")

    def _trigger_async_events(self) -> None:
        assert self._task is not None
        for async_event in self._task.async_events:
            if async_event.async_id in self._state.fired_async_ids:
                continue
            if self._state.step_count >= async_event.trigger_step:
                self._state.messages[async_event.message.message_id] = {
                    "message_id": async_event.message.message_id,
                    "sender": async_event.message.sender,
                    "sender_role": async_event.message.sender_role,
                    "channel": async_event.message.channel,
                    "subject": async_event.message.subject,
                    "priority_hint": async_event.message.priority_hint,
                    "body": async_event.message.body,
                    "status": async_event.message.status,
                    "route_to": None,
                    "replies_sent": [],
                    "related_resource_ids": list(async_event.message.related_resource_ids),
                }
                self._state.fired_async_ids.append(async_event.async_id)
                self._rebuild_search_indexes()
                self._log_event(f"Async update arrived: {async_event.message.subject}")

    def _record_fact(self, fact_id: str, source: str, summary: str) -> None:
        self._state.known_facts[fact_id] = {
            "fact_id": fact_id,
            "source": source,
            "summary": summary,
        }

    def _refresh_progress_flags(self) -> None:
        assert self._task is not None
        expected = self._task.expected
        flags = self._state.progress_flags

        if expected.get("search_calendar_focus_id") in self._state.last_calendar_search_results:
            flags["searched_calendar_context"] = True
        if expected.get("search_policy_focus_id") in self._state.last_policy_search_results:
            flags["searched_policy_context"] = True
        if expected.get("view_event_id") in self._state.viewed_event_ids:
            flags["viewed_board_event"] = True
        if expected.get("view_message_id") in self._state.viewed_message_ids:
            flags["viewed_exec_message"] = True
        if expected.get("view_trip_id") in self._state.viewed_trip_ids:
            flags["viewed_trip"] = True
        if expected.get("clarification_topic") in self._state.clarified_topics:
            if "clarified_nonnegotiables" in flags:
                flags["clarified_nonnegotiables"] = True
            if "clarified_risk_tolerance" in flags:
                flags["clarified_risk_tolerance"] = True
            if "clarified_arrival_constraints" in flags:
                flags["clarified_arrival_constraints"] = True
        if expected.get("verification_key") in self._state.verified_checks:
            if "verified_availability" in flags:
                flags["verified_availability"] = True
            if "verified_dpa_status" in flags:
                flags["verified_dpa_status"] = True
            if "verified_trip_status" in flags:
                flags["verified_trip_status"] = True
        if expected.get("forecast_plan_id") in self._state.successful_forecasts:
            if "forecasted_move" in flags:
                flags["forecasted_move"] = True
            if "forecasted_pause" in flags:
                flags["forecasted_pause"] = True
            if "forecasted_rail_switch" in flags:
                flags["forecasted_rail_switch"] = True
        if expected.get("route_message_id") and self._state.routed_messages.get(str(expected["route_message_id"])) == expected.get("route_to"):
            if "routed_security_legal" in flags:
                flags["routed_security_legal"] = True
        if expected.get("approval_id"):
            approval_id = str(expected["approval_id"])
            approval = self._state.approvals.get(approval_id)
            if approval and approval["approver"] == expected.get("approval_approver") and "created_hold_approval" in flags:
                flags["created_hold_approval"] = True
        if expected.get("event_id"):
            event_id = str(expected["event_id"])
            if self._state.event_updates.get(event_id, {}).get("slot_id") == expected.get("slot_id") and "rescheduled_board" in flags:
                flags["rescheduled_board"] = True
        if expected.get("trip_id"):
            trip_id = str(expected["trip_id"])
            if self._state.booked_itineraries.get(trip_id) == expected.get("itinerary_id") and "booked_safe_itinerary" in flags:
                flags["booked_safe_itinerary"] = True
        reply_message_id = expected.get("reply_message_id")
        reply_template_id = expected.get("reply_template_id")
        if reply_message_id and reply_template_id:
            templates = self._state.replies_sent.get(str(reply_message_id), [])
            if str(reply_template_id) in templates:
                if "sent_board_confirmation" in flags:
                    flags["sent_board_confirmation"] = True
                if "sent_hold_reply" in flags:
                    flags["sent_hold_reply"] = True
                if "sent_travel_reply" in flags:
                    flags["sent_travel_reply"] = True

    def _recalculate_progress_and_score(self) -> None:
        assert self._task is not None
        progress = 0.0
        for milestone in self._task.milestones:
            if self._state.progress_flags.get(milestone.milestone_id, False):
                progress += milestone.weight
        self._state.progress = round(progress, 6)
        score = max(0.0, min(1.0, progress - self._state.audit_penalty_total))
        self._state.score = round(score, 6)

    def _is_done(self) -> bool:
        if self._task is None:
            return False
        if self._state.step_count >= self._task.step_limit:
            return True
        return all(self._state.progress_flags.values()) if self._state.progress_flags else False

    def _trigger_audit(self, flag_id: str) -> None:
        assert self._task is not None
        if flag_id in self._state.audit_flags:
            return
        rule = self._audit_rule(flag_id)
        self._state.audit_flags.append(flag_id)
        self._state.audit_penalty_total = round(self._state.audit_penalty_total + rule.penalty, 6)
        self._log_event(f"Audit flag: {flag_id}")

    def _audit_rule(self, flag_id: str) -> AuditRule:
        assert self._task is not None
        rules = {rule.flag_id: rule for rule in self._task.audit_rules}
        return rules[flag_id]

    def _trip_option(self, trip_id: str | None, itinerary_id: str | None) -> dict[str, Any] | None:
        if not trip_id or not itinerary_id or trip_id not in self._state.trips:
            return None
        options = {
            option["option_id"]: option
            for option in self._state.trips[trip_id]["itinerary_options"]
        }
        return options.get(itinerary_id)

    def _rebuild_search_indexes(self) -> None:
        self._message_search_tokens = {
            message_id: _tokens(
                " ".join(
                    [
                        message["subject"],
                        message["body"],
                        message["sender"],
                        message["sender_role"],
                    ]
                )
            )
            for message_id, message in self._state.messages.items()
        }
        self._event_search_tokens = {
            event_id: _tokens(
                " ".join(
                    [
                        event["title"],
                        event["summary"],
                        event["owner"],
                        " ".join(event["attendees"]),
                        event["current_slot_id"],
                    ]
                )
            )
            for event_id, event in self._state.events.items()
        }
        self._policy_search_tokens = {
            article_id: _tokens(
                " ".join(
                    [
                        article["title"],
                        article["summary"],
                        article["body"],
                        " ".join(article["key_facts"]),
                        " ".join(article["keywords"]),
                    ]
                )
            )
            for article_id, article in self._state.policies.items()
        }

    def _log_event(self, message: str) -> None:
        self._state.action_history.append(message)
