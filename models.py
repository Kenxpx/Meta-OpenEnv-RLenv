"""Typed models for the ChiefFlow environment."""

from __future__ import annotations

from typing import Any, Literal

from openenv.core.env_server.types import Action, Observation, State
from pydantic import BaseModel, Field


ActionType = Literal[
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

DifficultyType = Literal["medium", "hard"]


class DecisionOption(BaseModel):
    option_id: str = Field(..., description="Stable option identifier")
    label: str = Field(..., description="Display label")
    description: str = Field(..., description="Human-readable description")


class MessageSummary(BaseModel):
    message_id: str = Field(..., description="Stable message identifier")
    sender: str = Field(..., description="Sender display name")
    sender_role: str = Field(..., description="Sender role")
    channel: str = Field(..., description="Transport channel")
    subject: str = Field(..., description="Message subject")
    priority_hint: str = Field(..., description="Visible urgency hint")
    status: str = Field(..., description="Workflow status")
    route_to: str | None = Field(default=None, description="Current route owner")


class MessageDetail(MessageSummary):
    body: str = Field(..., description="Full message body")
    related_resource_ids: list[str] = Field(
        default_factory=list,
        description="Linked event, trip, or approval ids",
    )
    replies_sent: list[str] = Field(
        default_factory=list,
        description="Reply template ids used so far",
    )


class CalendarEventSummary(BaseModel):
    event_id: str = Field(..., description="Stable event identifier")
    title: str = Field(..., description="Calendar event title")
    owner: str = Field(..., description="Event owner")
    current_slot_id: str = Field(..., description="Current scheduled slot id")
    location: str = Field(..., description="Meeting location")
    status: str = Field(..., description="Event status")


class CalendarEventDetail(CalendarEventSummary):
    attendees: list[str] = Field(default_factory=list, description="Visible attendees")
    summary: str = Field(..., description="Event summary")
    slot_options: list[DecisionOption] = Field(
        default_factory=list,
        description="Available rescheduling slots",
    )


class TripSummary(BaseModel):
    trip_id: str = Field(..., description="Stable trip identifier")
    traveler: str = Field(..., description="Traveler name")
    purpose: str = Field(..., description="Business purpose")
    current_status: str = Field(..., description="Visible operational status")
    current_itinerary_id: str = Field(..., description="Current itinerary id")
    destination: str = Field(..., description="Destination city")


class TripDetail(TripSummary):
    origin: str = Field(..., description="Origin city")
    deadline: str = Field(..., description="Operational arrival deadline")
    booked_itinerary_id: str | None = Field(
        default=None,
        description="Itinerary selected so far",
    )
    itinerary_options: list[DecisionOption] = Field(
        default_factory=list,
        description="Alternative travel options",
    )


class PolicyExcerpt(BaseModel):
    article_id: str = Field(..., description="Policy identifier")
    title: str = Field(..., description="Policy title")
    summary: str = Field(..., description="Short policy summary")
    key_facts: list[str] = Field(
        default_factory=list,
        description="Structured policy facts",
    )


class KnownFact(BaseModel):
    fact_id: str = Field(..., description="Stable fact identifier")
    source: str = Field(..., description="clarification or verification")
    summary: str = Field(..., description="Normalized revealed fact")


class ApprovalSummary(BaseModel):
    approval_id: str = Field(..., description="Approval request identifier")
    subject: str = Field(..., description="Approval subject")
    approver: str = Field(..., description="Approver role or name")
    status: str = Field(..., description="Current approval status")


class MilestoneProgress(BaseModel):
    milestone_id: str = Field(..., description="Stable milestone identifier")
    description: str = Field(..., description="Human-readable milestone")
    weight: float = Field(..., description="Fraction of final score")
    completed: bool = Field(default=False, description="Whether milestone is complete")


class AuditFlag(BaseModel):
    flag_id: str = Field(..., description="Stable audit flag identifier")
    description: str = Field(..., description="Human-readable audit failure")
    penalty: float = Field(..., description="Sticky penalty amount")


class ChiefFlowAction(Action):
    """Single structured action sent to the environment."""

    action_type: ActionType = Field(..., description="Action to execute")
    query: str | None = Field(default=None, description="Search query text")
    message_id: str | None = Field(default=None, description="Target message id")
    event_id: str | None = Field(default=None, description="Target event id")
    trip_id: str | None = Field(default=None, description="Target trip id")
    topic: str | None = Field(default=None, description="Clarification topic")
    target_id: str | None = Field(default=None, description="Verification target id")
    check: str | None = Field(default=None, description="Verification check kind")
    plan_id: str | None = Field(default=None, description="Forecast plan identifier")
    predicted_effect_ids: list[str] = Field(
        default_factory=list,
        description="Predicted side-effect ids for a plan",
    )
    route_to: str | None = Field(default=None, description="Workflow route target")
    slot_id: str | None = Field(default=None, description="Calendar slot identifier")
    template_id: str | None = Field(default=None, description="Reply template identifier")
    approval_id: str | None = Field(default=None, description="Approval request identifier")
    subject_id: str | None = Field(default=None, description="Approval subject id")
    approver: str | None = Field(default=None, description="Approver name or role")
    itinerary_id: str | None = Field(default=None, description="Itinerary identifier")


class ChiefFlowObservation(Observation):
    """Observation returned after reset and every step."""

    task_id: str = Field(..., description="Current task identifier")
    task_title: str = Field(..., description="Task title")
    family: str = Field(..., description="Task family")
    difficulty: DifficultyType = Field(..., description="Task difficulty")
    primary_theme: str = Field(..., description="Primary hackathon theme")
    scenario: str = Field(..., description="High-level operating context")
    goal: str = Field(..., description="User-facing objective")
    instructions: list[str] = Field(
        default_factory=list,
        description="Visible operating instructions",
    )
    message_summaries: list[MessageSummary] = Field(
        default_factory=list,
        description="Visible inbox snapshot",
    )
    calendar_events: list[CalendarEventSummary] = Field(
        default_factory=list,
        description="Visible calendar snapshot",
    )
    trip_summaries: list[TripSummary] = Field(
        default_factory=list,
        description="Visible travel snapshot",
    )
    focused_message: MessageDetail | None = Field(
        default=None,
        description="Detailed message currently in focus",
    )
    focused_event: CalendarEventDetail | None = Field(
        default=None,
        description="Detailed event currently in focus",
    )
    focused_trip: TripDetail | None = Field(
        default=None,
        description="Detailed trip currently in focus",
    )
    inbox_search_results: list[MessageSummary] = Field(
        default_factory=list,
        description="Most recent inbox search results",
    )
    calendar_search_results: list[CalendarEventSummary] = Field(
        default_factory=list,
        description="Most recent calendar search results",
    )
    policy_search_results: list[PolicyExcerpt] = Field(
        default_factory=list,
        description="Most recent policy search results",
    )
    known_facts: list[KnownFact] = Field(
        default_factory=list,
        description="Facts revealed through clarification or verification",
    )
    pending_approvals: list[ApprovalSummary] = Field(
        default_factory=list,
        description="Approval requests created so far",
    )
    clarification_topics: list[DecisionOption] = Field(
        default_factory=list,
        description="Topics the agent may ask about",
    )
    verification_targets: list[DecisionOption] = Field(
        default_factory=list,
        description="Structured verification checks available",
    )
    forecast_plans: list[DecisionOption] = Field(
        default_factory=list,
        description="High-risk plans that can be forecast before execution",
    )
    reply_templates: list[DecisionOption] = Field(
        default_factory=list,
        description="Available reply templates for the current task",
    )
    route_options: list[DecisionOption] = Field(
        default_factory=list,
        description="Allowed workflow routing targets",
    )
    approver_options: list[DecisionOption] = Field(
        default_factory=list,
        description="Available approval targets",
    )
    progress: float = Field(default=0.0, description="Weighted completion before audit penalties")
    score: float = Field(default=0.0, description="Final normalized score after penalties")
    audit_penalty_total: float = Field(
        default=0.0,
        description="Sticky penalty from audit failures",
    )
    milestones: list[MilestoneProgress] = Field(
        default_factory=list,
        description="Visible progress checklist",
    )
    audit_flags: list[AuditFlag] = Field(
        default_factory=list,
        description="Triggered audit failures",
    )
    available_actions: list[str] = Field(
        default_factory=list,
        description="Action types available to the agent",
    )
    last_action_summary: str = Field(
        default="Environment reset.",
        description="Short summary of the last environment event",
    )
    last_error: str | None = Field(
        default=None,
        description="Validation or execution error from the previous action",
    )
    step_limit: int = Field(default=12, description="Maximum steps allowed")
    steps_remaining: int = Field(default=12, description="Remaining step budget")
    activity_log: list[str] = Field(
        default_factory=list,
        description="Recent environment events",
    )


class ChiefFlowState(State):
    """Internal state used for grading and diagnostics."""

    task_id: str | None = Field(default=None, description="Active task id")
    task_title: str | None = Field(default=None, description="Active task title")
    family: str | None = Field(default=None, description="Active task family")
    difficulty: DifficultyType | None = Field(default=None, description="Difficulty")
    progress_flags: dict[str, bool] = Field(
        default_factory=dict,
        description="Milestone flags",
    )
    audit_flags: list[str] = Field(
        default_factory=list,
        description="Audit flags triggered during the episode",
    )
    audit_penalty_total: float = Field(
        default=0.0,
        description="Sum of sticky penalties from audit flags",
    )
    progress: float = Field(default=0.0, description="Weighted completion before penalties")
    score: float = Field(default=0.0, description="Normalized score")
    step_limit: int = Field(default=12, description="Maximum steps for the task")
    last_action_type: str | None = Field(default=None, description="Last action type")
    messages: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Mutable inbox store",
    )
    events: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Mutable calendar store",
    )
    trips: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Mutable travel store",
    )
    policies: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Policy documents for the episode",
    )
    approvals: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Approval records created during the episode",
    )
    known_facts: dict[str, dict[str, str]] = Field(
        default_factory=dict,
        description="Facts revealed through clarification or verification",
    )
    clarified_topics: list[str] = Field(
        default_factory=list,
        description="Clarification topics asked so far",
    )
    verified_checks: list[str] = Field(
        default_factory=list,
        description="Verification checks completed so far",
    )
    successful_forecasts: list[str] = Field(
        default_factory=list,
        description="Forecast plan ids predicted correctly so far",
    )
    last_inbox_search_results: list[str] = Field(
        default_factory=list,
        description="Message ids from the latest inbox search",
    )
    last_calendar_search_results: list[str] = Field(
        default_factory=list,
        description="Event ids from the latest calendar search",
    )
    last_policy_search_results: list[str] = Field(
        default_factory=list,
        description="Policy ids from the latest policy search",
    )
    focused_message_id: str | None = Field(default=None, description="Focused message id")
    focused_event_id: str | None = Field(default=None, description="Focused event id")
    focused_trip_id: str | None = Field(default=None, description="Focused trip id")
    viewed_message_ids: list[str] = Field(
        default_factory=list,
        description="Message ids opened during the episode",
    )
    viewed_event_ids: list[str] = Field(
        default_factory=list,
        description="Event ids opened during the episode",
    )
    viewed_trip_ids: list[str] = Field(
        default_factory=list,
        description="Trip ids opened during the episode",
    )
    routed_messages: dict[str, str] = Field(
        default_factory=dict,
        description="Message routes applied so far",
    )
    replies_sent: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Reply template ids sent per message",
    )
    event_updates: dict[str, dict[str, str]] = Field(
        default_factory=dict,
        description="Event updates applied so far",
    )
    booked_itineraries: dict[str, str] = Field(
        default_factory=dict,
        description="Booked itineraries by trip id",
    )
    fired_async_ids: list[str] = Field(
        default_factory=list,
        description="Async events already injected into the visible world",
    )
    action_history: list[str] = Field(
        default_factory=list,
        description="Recent action and environment log",
    )
