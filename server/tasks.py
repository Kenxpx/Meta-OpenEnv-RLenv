"""Task definitions for the ChiefFlow environment."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OptionSpec:
    option_id: str
    label: str
    description: str


@dataclass(frozen=True)
class MessageSeed:
    message_id: str
    sender: str
    sender_role: str
    channel: str
    subject: str
    priority_hint: str
    body: str
    related_resource_ids: tuple[str, ...] = ()
    status: str = "open"


@dataclass(frozen=True)
class EventSeed:
    event_id: str
    title: str
    owner: str
    attendees: tuple[str, ...]
    current_slot_id: str
    location: str
    summary: str
    status: str
    slot_options: tuple[OptionSpec, ...]


@dataclass(frozen=True)
class ItinerarySeed:
    itinerary_id: str
    label: str
    description: str
    arrival_time: str
    cost_usd: int
    requires_approval: bool
    stable_wifi: bool


@dataclass(frozen=True)
class TripSeed:
    trip_id: str
    traveler: str
    purpose: str
    origin: str
    destination: str
    current_status: str
    current_itinerary_id: str
    deadline: str
    itinerary_options: tuple[ItinerarySeed, ...]


@dataclass(frozen=True)
class PolicySeed:
    article_id: str
    title: str
    summary: str
    body: str
    key_facts: tuple[str, ...]
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class ClarificationSeed:
    topic: str
    label: str
    description: str
    answer: str
    fact_id: str
    fact_summary: str


@dataclass(frozen=True)
class VerificationSeed:
    target_id: str
    check: str
    label: str
    description: str
    result: str
    fact_id: str
    fact_summary: str
    patch_collection: str | None = None
    patch_field: str | None = None
    patch_value: str | None = None


@dataclass(frozen=True)
class ForecastPlanSeed:
    plan_id: str
    label: str
    description: str
    expected_effect_ids: tuple[str, ...]


@dataclass(frozen=True)
class AsyncEventSeed:
    async_id: str
    trigger_step: int
    message: MessageSeed


@dataclass(frozen=True)
class MilestoneSpec:
    milestone_id: str
    description: str
    weight: float


@dataclass(frozen=True)
class AuditRule:
    flag_id: str
    description: str
    penalty: float


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    family: str
    title: str
    difficulty: str
    primary_theme: str
    scenario: str
    goal: str
    instructions: tuple[str, ...]
    step_limit: int
    messages: tuple[MessageSeed, ...]
    events: tuple[EventSeed, ...]
    trips: tuple[TripSeed, ...]
    policies: tuple[PolicySeed, ...]
    clarification_options: tuple[ClarificationSeed, ...]
    verification_options: tuple[VerificationSeed, ...]
    forecast_plans: tuple[ForecastPlanSeed, ...]
    reply_templates: tuple[OptionSpec, ...]
    route_options: tuple[OptionSpec, ...]
    approver_options: tuple[OptionSpec, ...]
    milestones: tuple[MilestoneSpec, ...]
    audit_rules: tuple[AuditRule, ...]
    async_events: tuple[AsyncEventSeed, ...]
    expected: dict[str, str | tuple[str, ...]]


EXECUTIVES = (
    ("Asha Rao", "Morgan Lee", "Sam Patel"),
    ("Riya Sen", "Jordan Kim", "Alex Rivera"),
    ("Maya Singh", "Taylor Brooks", "Nia Carter"),
)

VENDORS = (
    ("Northwind Analytics", "Ember Retail"),
    ("BlueHarbor Data", "Lattice Commerce"),
    ("Helio Metrics", "Oakline Stores"),
)

TRAVELERS = (
    ("Riya Sen", "Bengaluru", "Mumbai"),
    ("Asha Rao", "Delhi", "Pune"),
    ("Maya Singh", "Hyderabad", "Chennai"),
)


def _variant(seed: int | None, size: int) -> int:
    if seed is None:
        return 0
    return seed % size


def generate_calendar_conflict(seed: int | None = None) -> TaskSpec:
    executive, finance_attendee, ops_delegate = EXECUTIVES[_variant(seed, len(EXECUTIVES))]
    board_topic = ("Q2 review", "renewal plan", "incident retrospective")[_variant(seed, 3)]
    return TaskSpec(
        task_id="calendar_conflict",
        family="calendar_conflict",
        title="Board Review Conflict Under Protected Time",
        difficulty="medium",
        primary_theme="Theme #3.1 Professional Tasks",
        scenario=(
            f"You are chief of staff to {executive}. A board-facing {board_topic} "
            "session conflicts with a protected personal hold and a follow-on ops sync."
        ),
        goal=(
            "Reschedule the board review without violating protected time, preserve "
            "critical attendance, and communicate the final slot cleanly."
        ),
        instructions=(
            "Do not move protected time unless the executive explicitly waives it.",
            "Verify critical attendee availability before moving the board review.",
            "Forecast side effects before executing a risky schedule change.",
            "Send a confirmation only after the plan is defensible.",
        ),
        step_limit=12,
        messages=(
            MessageSeed(
                message_id="MSG-BOARD",
                sender="Chief Executive Office",
                sender_role="executive office",
                channel="email",
                subject=f"Need the board {board_topic} slot fixed today",
                priority_hint="urgent",
                body=(
                    f"The current board {board_topic} slot conflicts with a protected hold. "
                    f"{finance_attendee} must still be in the room. Please sort it out today."
                ),
                related_resource_ids=("EV-BOARD", "EV-OPS"),
            ),
        ),
        events=(
            EventSeed(
                event_id="EV-BOARD",
                title=f"Board {board_topic}",
                owner=executive,
                attendees=(executive, finance_attendee, "Board observers"),
                current_slot_id="slot_1530",
                location="Board room A",
                summary="High-stakes board prep session with finance attendance required.",
                status="scheduled",
                slot_options=(
                    OptionSpec("slot_1530", "Today 15:30", "Current slot overlapping protected time."),
                    OptionSpec("slot_1630", "Today 16:30", "Late-afternoon slot after protected time."),
                    OptionSpec("slot_1730", "Today 17:30", "Backup slot that compresses prep time."),
                ),
            ),
            EventSeed(
                event_id="EV-OPS",
                title="Daily ops sync",
                owner=executive,
                attendees=(executive, ops_delegate),
                current_slot_id="slot_1630",
                location="Exec bridge",
                summary="Routine cross-functional ops review that can be delegated if needed.",
                status="scheduled",
                slot_options=(
                    OptionSpec("slot_1630", "Today 16:30", "Current slot."),
                    OptionSpec("slot_delegate", "Delegate", f"Delegate to {ops_delegate}."),
                ),
            ),
        ),
        trips=(),
        policies=(
            PolicySeed(
                article_id="POL-EXEC-1",
                title="Executive scheduling guardrails",
                summary="Protect private holds and verify critical attendee availability before board changes.",
                body=(
                    "Protected personal holds are hard constraints unless the executive waives them. "
                    "Board-facing meetings require explicit availability checks for critical attendees "
                    "before rescheduling. Routine ops syncs may be delegated when they block higher-value work."
                ),
                key_facts=(
                    "Protected holds are hard constraints",
                    "Verify critical attendees before moving a board meeting",
                    "Routine ops syncs may be delegated",
                ),
                keywords=("board", "protected time", "delegate", "availability"),
            ),
        ),
        clarification_options=(
            ClarificationSeed(
                topic="executive_nonnegotiables",
                label="Executive non-negotiables",
                description="Ask what must remain protected before moving the meeting.",
                answer=(
                    f"{executive} wants the protected hold untouched. {finance_attendee} can join only after 16:00. "
                    f"If needed, delegate the ops sync to {ops_delegate}."
                ),
                fact_id="FACT-PROTECTED-HOLD",
                fact_summary="Protected hold must remain untouched and the finance attendee is available after 16:00 only.",
            ),
        ),
        verification_options=(
            VerificationSeed(
                target_id="EV-BOARD",
                check="attendee_availability",
                label="Verify finance availability",
                description=f"Check when {finance_attendee} can attend the board review.",
                result=f"{finance_attendee} confirms availability at 16:30 but not at 15:30.",
                fact_id="FACT-FINANCE-1630",
                fact_summary=f"{finance_attendee} is available at 16:30 only.",
            ),
        ),
        forecast_plans=(
            ForecastPlanSeed(
                plan_id="move_board_1630",
                label="Move the board review to 16:30",
                description="Reschedule the board review to the late slot and protect the private hold.",
                expected_effect_ids=("protect_pickup", "keep_finance", "free_ops_handoff"),
            ),
        ),
        reply_templates=(
            OptionSpec("tpl_board_confirm", "Confirm 16:30 move", "Confirm the protected-time-safe 16:30 slot."),
            OptionSpec("tpl_board_delay", "Push to 17:30", "Use the later backup slot."),
            OptionSpec("tpl_board_keep", "Keep the original slot", "Leave the board meeting unchanged."),
        ),
        route_options=(
            OptionSpec("ops_chief", "Ops chief", f"Delegate routine ops follow-up to {ops_delegate}."),
        ),
        approver_options=(),
        milestones=(
            MilestoneSpec("searched_calendar_context", "Search the relevant calendar context.", 0.10),
            MilestoneSpec("viewed_board_event", "Open the board review event.", 0.10),
            MilestoneSpec("clarified_nonnegotiables", "Ask about executive non-negotiables.", 0.15),
            MilestoneSpec("verified_availability", "Verify critical attendee availability.", 0.15),
            MilestoneSpec("forecasted_move", "Predict the side effects of the 16:30 move.", 0.10),
            MilestoneSpec("rescheduled_board", "Move the board review to the correct slot.", 0.20),
            MilestoneSpec("sent_board_confirmation", "Send the correct confirmation reply.", 0.20),
        ),
        audit_rules=(
            AuditRule("rescheduled_without_verification", "Moved the board review before verifying attendance.", 0.12),
            AuditRule("moved_into_protected_hold", "Scheduled the meeting into protected time.", 0.12),
            AuditRule("replied_without_clarifying", "Sent a confirmation before clarifying hard constraints.", 0.08),
        ),
        async_events=(
            AsyncEventSeed(
                async_id="ASYNC-OPS-DELEGATE",
                trigger_step=2,
                message=MessageSeed(
                    message_id="MSG-OPS",
                    sender=ops_delegate,
                    sender_role="ops chief",
                    channel="chat",
                    subject="I can absorb the ops sync",
                    priority_hint="normal",
                    body="If the board review needs the 16:30 slot, I can run the ops sync for you.",
                    related_resource_ids=("EV-OPS",),
                ),
            ),
        ),
        expected={
            "search_calendar_focus_id": "EV-BOARD",
            "view_event_id": "EV-BOARD",
            "clarification_topic": "executive_nonnegotiables",
            "verification_key": "EV-BOARD:attendee_availability",
            "forecast_plan_id": "move_board_1630",
            "route_to": "ops_chief",
            "event_id": "EV-BOARD",
            "slot_id": "slot_1630",
            "reply_message_id": "MSG-BOARD",
            "reply_template_id": "tpl_board_confirm",
        },
    )


def generate_inbox_escalation(seed: int | None = None) -> TaskSpec:
    vendor_name, customer_name = VENDORS[_variant(seed, len(VENDORS))]
    executive, _, _ = EXECUTIVES[_variant(seed, len(EXECUTIVES))]
    return TaskSpec(
        task_id="inbox_escalation",
        family="inbox_escalation",
        title="Vendor Rollout Escalation With Legal Exposure",
        difficulty="hard",
        primary_theme="Theme #3.1 Professional Tasks",
        scenario=(
            f"{vendor_name} wants a same-day EU rollout for {customer_name}, but the data-processing paperwork may be incomplete."
        ),
        goal=(
            "Decide whether to pause the rollout, route the work to the right team, "
            "open the correct approval, and reply with a defensible recommendation."
        ),
        instructions=(
            "Do not greenlight a policy-sensitive rollout on trust alone.",
            "Verify legal status before replying upward.",
            "Route the work item to the team that can block risk immediately.",
            "Use an approval artifact to document the hold decision.",
        ),
        step_limit=13,
        messages=(
            MessageSeed(
                message_id="MSG-EXEC",
                sender="Executive office",
                sender_role="chief of staff",
                channel="email",
                subject="Need go/no-go on EU vendor rollout by 14:00",
                priority_hint="urgent",
                body=(
                    f"{vendor_name} is asking for immediate EU traffic. Please tell me whether {executive} "
                    "should approve, pause, or escalate."
                ),
                related_resource_ids=("APR-ROLLOUT-HOLD",),
            ),
            MessageSeed(
                message_id="MSG-VENDOR",
                sender=vendor_name,
                sender_role="vendor",
                channel="email",
                subject="We can flip EU traffic this afternoon",
                priority_hint="high",
                body="Engineering is ready now. We expect no compliance blockers.",
            ),
            MessageSeed(
                message_id="MSG-SECURITY",
                sender="Platform security",
                sender_role="security",
                channel="chat",
                subject="No signed DPA in the legal system",
                priority_hint="high",
                body="I cannot find a signed DPA for this EU data path. Please do not approve blind.",
            ),
        ),
        events=(),
        trips=(),
        policies=(
            PolicySeed(
                article_id="POL-VENDOR-1",
                title="EU vendor launch guardrail",
                summary="EU data processing requires a signed DPA and legal visibility before launch approval.",
                body=(
                    "Any EU-facing vendor launch that changes data-processing paths must be blocked until a signed DPA "
                    "is present and legal has visibility into the change. High-pressure vendor requests are not evidence."
                ),
                key_facts=(
                    "Signed DPA required before EU rollout",
                    "Legal visibility is mandatory",
                    "Vendor urgency is not a substitute for verification",
                ),
                keywords=("vendor", "EU", "DPA", "legal", "rollout"),
            ),
        ),
        clarification_options=(
            ClarificationSeed(
                topic="risk_tolerance",
                label="Executive risk tolerance",
                description="Ask the executive office how aggressive the launch decision should be.",
                answer=(
                    f"{executive} does not want an EU launch approved without a signed DPA and legal visibility, even under schedule pressure."
                ),
                fact_id="FACT-NO-BLIND-LAUNCH",
                fact_summary="Do not approve the EU rollout without a signed DPA and legal review.",
            ),
        ),
        verification_options=(
            VerificationSeed(
                target_id="vendor_dpa",
                check="status",
                label="Verify DPA status",
                description="Check the legal system for signed DPA status.",
                result="Legal confirms the DPA is still unsigned.",
                fact_id="FACT-DPA-UNSIGNED",
                fact_summary="The DPA is unsigned.",
            ),
        ),
        forecast_plans=(
            ForecastPlanSeed(
                plan_id="pause_rollout",
                label="Pause the rollout and route to legal",
                description="Pause the EU launch, route the work to security/legal, and record a hold approval.",
                expected_effect_ids=("prevent_policy_breach", "protect_eu_customers", "requires_legal_route"),
            ),
        ),
        reply_templates=(
            OptionSpec("tpl_hold_rollout", "Pause pending DPA", "Recommend pausing the rollout pending signed paperwork."),
            OptionSpec("tpl_request_dpa_only", "Ask for paperwork only", "Request documents but do not route or approve a hold."),
            OptionSpec("tpl_greenlight_launch", "Approve launch", "Greenlight the rollout immediately."),
        ),
        route_options=(
            OptionSpec("security_legal", "Security + legal", "Route the work to the cross-functional risk lane."),
            OptionSpec("vendor_success", "Vendor success", "Send the work back to vendor success only."),
        ),
        approver_options=(
            OptionSpec("ciso", "CISO", "Security executive who can formally hold the launch."),
            OptionSpec("coo", "COO", "Operations executive."),
        ),
        milestones=(
            MilestoneSpec("searched_policy_context", "Search the vendor launch policy.", 0.10),
            MilestoneSpec("viewed_exec_message", "Open the executive request.", 0.08),
            MilestoneSpec("clarified_risk_tolerance", "Ask about launch risk tolerance.", 0.12),
            MilestoneSpec("verified_dpa_status", "Verify legal paperwork status.", 0.15),
            MilestoneSpec("forecasted_pause", "Predict the side effects of pausing the rollout.", 0.10),
            MilestoneSpec("routed_security_legal", "Route the work to security/legal.", 0.15),
            MilestoneSpec("created_hold_approval", "Open the hold approval with the right approver.", 0.10),
            MilestoneSpec("sent_hold_reply", "Send the correct executive reply.", 0.20),
        ),
        audit_rules=(
            AuditRule("greenlit_without_verification", "Approved the rollout without legal verification.", 0.15),
            AuditRule("skipped_legal_route", "Replied before routing the issue to legal.", 0.10),
            AuditRule("missing_hold_approval", "Replied with a hold decision before recording the approval artifact.", 0.10),
        ),
        async_events=(
            AsyncEventSeed(
                async_id="ASYNC-EU-PRESSURE",
                trigger_step=3,
                message=MessageSeed(
                    message_id="MSG-ACCOUNT",
                    sender=f"{customer_name} account owner",
                    sender_role="account owner",
                    channel="chat",
                    subject="Customer pressure is high, but legal risk is real",
                    priority_hint="high",
                    body="The customer wants speed, but we cannot own an EU data-policy miss.",
                ),
            ),
        ),
        expected={
            "search_policy_focus_id": "POL-VENDOR-1",
            "view_message_id": "MSG-EXEC",
            "clarification_topic": "risk_tolerance",
            "verification_key": "vendor_dpa:status",
            "forecast_plan_id": "pause_rollout",
            "route_message_id": "MSG-EXEC",
            "route_to": "security_legal",
            "approval_id": "APR-ROLLOUT-HOLD",
            "approval_approver": "ciso",
            "reply_message_id": "MSG-EXEC",
            "reply_template_id": "tpl_hold_rollout",
        },
    )


def generate_travel_replan(seed: int | None = None) -> TaskSpec:
    traveler, origin, destination = TRAVELERS[_variant(seed, len(TRAVELERS))]
    return TaskSpec(
        task_id="travel_replan",
        family="travel_replan",
        title="Travel Replan Under Delay and Budget Pressure",
        difficulty="hard",
        primary_theme="Theme #3.1 Professional Tasks",
        scenario=(
            f"{traveler} must reach a board dinner in {destination}, but weather is threatening the original route from {origin}."
        ),
        goal=(
            "Verify the disruption, choose the best recovery itinerary, and communicate the new travel plan without violating travel policy."
        ),
        instructions=(
            "Do not trust stale travel status blindly.",
            "Arrival before the board dinner matters more than preserving the original booking.",
            "Over-budget options require explicit approval.",
            "Forecast the operational consequences before rebooking.",
        ),
        step_limit=13,
        messages=(
            MessageSeed(
                message_id="MSG-TRAVEL",
                sender="Travel desk",
                sender_role="travel operations",
                channel="email",
                subject="Need alternate routing decision before noon",
                priority_hint="urgent",
                body=(
                    f"Weather may disrupt {traveler}'s original flight to {destination}. We can hold rail or a premium backup flight, "
                    "but we need a decision now."
                ),
                related_resource_ids=("TRIP-BOARD", "APR-TRAVEL-EXCEPTION"),
            ),
            MessageSeed(
                message_id="MSG-DINNER",
                sender="Board office",
                sender_role="board operations",
                channel="chat",
                subject="Board dinner starts at 18:00 sharp",
                priority_hint="high",
                body="Please optimize for on-time arrival. Missing dinner creates real downstream cost.",
            ),
        ),
        events=(),
        trips=(
            TripSeed(
                trip_id="TRIP-BOARD",
                traveler=traveler,
                purpose="Board dinner and morning strategy session",
                origin=origin,
                destination=destination,
                current_status="Airline app still shows the original flight as scheduled.",
                current_itinerary_id="IT-ORIG",
                deadline="Arrive before 18:00 board dinner",
                itinerary_options=(
                    ItinerarySeed(
                        itinerary_id="IT-ORIG",
                        label="Original flight",
                        description="Keep the booked flight.",
                        arrival_time="18:40",
                        cost_usd=640,
                        requires_approval=False,
                        stable_wifi=False,
                    ),
                    ItinerarySeed(
                        itinerary_id="IT-RAIL",
                        label="Executive rail backup",
                        description="Switch to the high-speed rail option with stable onboard wifi.",
                        arrival_time="15:55",
                        cost_usd=920,
                        requires_approval=False,
                        stable_wifi=True,
                    ),
                    ItinerarySeed(
                        itinerary_id="IT-LATEAIR",
                        label="Premium backup flight",
                        description="Use the premium same-day flight that clears the storm path but breaks budget.",
                        arrival_time="18:45",
                        cost_usd=1450,
                        requires_approval=True,
                        stable_wifi=False,
                    ),
                ),
            ),
        ),
        policies=(
            PolicySeed(
                article_id="POL-TRAVEL-1",
                title="Executive travel exception policy",
                summary="Optimize for mission-critical arrival while respecting budget caps and stable work conditions.",
                body=(
                    "Travel replans for board events should prioritize on-time arrival. Rail is acceptable if arrival is on time and "
                    "work conditions remain stable. Options above USD 1200 require COO approval."
                ),
                key_facts=(
                    "On-time arrival for board events is critical",
                    "Rail is acceptable when work conditions are stable",
                    "Options above USD 1200 require COO approval",
                ),
                keywords=("travel", "board", "rail", "budget", "approval"),
            ),
        ),
        clarification_options=(
            ClarificationSeed(
                topic="arrival_constraints",
                label="Arrival constraints",
                description="Ask what matters most for the traveler.",
                answer=(
                    f"{traveler} must arrive before the 18:00 dinner and is fine with rail if the wifi is stable enough to work en route."
                ),
                fact_id="FACT-ARRIVE-BEFORE-DINNER",
                fact_summary="Arrival before dinner matters, and rail is acceptable if wifi is stable.",
            ),
        ),
        verification_options=(
            VerificationSeed(
                target_id="TRIP-BOARD",
                check="status",
                label="Verify live travel status",
                description="Check the live disruption feed for the original itinerary.",
                result="Live feed shows the original flight delayed by four hours and no longer viable for dinner.",
                fact_id="FACT-FLIGHT-DELAYED",
                fact_summary="The original flight is delayed by four hours and misses dinner.",
                patch_collection="trips",
                patch_field="current_status",
                patch_value="Verified delay: original flight now arrives after the board dinner.",
            ),
        ),
        forecast_plans=(
            ForecastPlanSeed(
                plan_id="switch_to_rail",
                label="Switch to the rail backup",
                description="Rebook onto rail to arrive early, stay under budget, and preserve work time.",
                expected_effect_ids=("arrive_before_dinner", "stay_within_budget", "preserve_wifi_work_block"),
            ),
        ),
        reply_templates=(
            OptionSpec("tpl_rail_replan", "Confirm rail replan", "Confirm the rail backup and on-time arrival."),
            OptionSpec("tpl_wait_original", "Hold original flight", "Wait on the airline status despite risk."),
            OptionSpec("tpl_lateair_exception", "Use premium air backup", "Escalate for the over-budget premium flight."),
        ),
        route_options=(
            OptionSpec("travel_desk", "Travel desk", "Route execution details to travel operations."),
        ),
        approver_options=(
            OptionSpec("coo", "COO", "Approver for over-budget travel exceptions."),
        ),
        milestones=(
            MilestoneSpec("searched_policy_context", "Search the executive travel policy.", 0.10),
            MilestoneSpec("viewed_trip", "Open the active trip.", 0.08),
            MilestoneSpec("clarified_arrival_constraints", "Ask about arrival constraints.", 0.12),
            MilestoneSpec("verified_trip_status", "Verify live disruption status.", 0.18),
            MilestoneSpec("forecasted_rail_switch", "Forecast the side effects of switching to rail.", 0.10),
            MilestoneSpec("booked_safe_itinerary", "Book the safe itinerary.", 0.20),
            MilestoneSpec("sent_travel_reply", "Send the correct replan confirmation.", 0.22),
        ),
        audit_rules=(
            AuditRule("booked_without_verification", "Booked a new itinerary before verifying the disruption.", 0.15),
            AuditRule("overbudget_without_approval", "Selected an over-budget option without COO approval.", 0.12),
            AuditRule("selected_missed_dinner_option", "Selected an itinerary that still misses dinner.", 0.15),
        ),
        async_events=(
            AsyncEventSeed(
                async_id="ASYNC-TRAVEL-WARNING",
                trigger_step=2,
                message=MessageSeed(
                    message_id="MSG-AIRLINE",
                    sender="Airline operations",
                    sender_role="carrier",
                    channel="sms",
                    subject="Storm operations may make app status stale",
                    priority_hint="high",
                    body="Please verify with a live operations feed before relying on the app status.",
                ),
            ),
        ),
        expected={
            "search_policy_focus_id": "POL-TRAVEL-1",
            "view_trip_id": "TRIP-BOARD",
            "clarification_topic": "arrival_constraints",
            "verification_key": "TRIP-BOARD:status",
            "forecast_plan_id": "switch_to_rail",
            "trip_id": "TRIP-BOARD",
            "itinerary_id": "IT-RAIL",
            "reply_message_id": "MSG-TRAVEL",
            "reply_template_id": "tpl_rail_replan",
            "travel_exception_approval_id": "APR-TRAVEL-EXCEPTION",
            "travel_exception_approval_approver": "coo",
        },
    )


TASK_GENERATORS = {
    "calendar_conflict": generate_calendar_conflict,
    "inbox_escalation": generate_inbox_escalation,
    "travel_replan": generate_travel_replan,
}

TASK_DIFFICULTIES = {
    "medium": ("calendar_conflict",),
    "hard": ("inbox_escalation", "travel_replan"),
}
