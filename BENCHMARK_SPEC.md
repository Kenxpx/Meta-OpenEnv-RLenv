# ChiefFlow Benchmark Spec

## Summary

`ChiefFlow` is an `OpenEnv` benchmark for professional agents operating in a
hidden enterprise workflow. The agent plays chief of staff for a senior
executive and must coordinate across `calendar`, `email`, `travel`, and
`approvals`.

The central research question is:

Can an agent reach the correct end state while also choosing when to ask for
missing information, when to verify risky details, and when to forecast side
effects before executing a high-impact action?

## Theme Fit

- Primary: `Theme #3.1 Professional Tasks`
- Secondary: `Theme #3.2 Personalized Tasks`
- Secondary: `Theme #2 Long-Horizon Planning`

The benchmark is intentionally anchored in `3.1` because it combines partial
observability, stateful tools, real workflow routing, and programmatic outcome
verification.

## Design Principles

1. Keep the world small enough to train on, but rich enough to matter.
2. Reward correct procedure, not just plausible final answers.
3. Use structured observations and actions that support deterministic grading.
4. Introduce ambiguity through hidden facts, not through vague scoring.
5. Make async changes and stale system views part of the task surface.

## Task Families

### 1. Calendar Conflict

The agent must move a board-critical meeting without touching protected time or
dropping a required attendee. It should clarify hidden non-negotiables, verify
availability, forecast the move, and then execute the change.

### 2. Inbox Escalation

The agent receives a same-day executive escalation involving legal and policy
risk. It should verify the critical compliance fact, route the issue to the
correct lane, create a hold approval, and send a defensible reply.

### 3. Travel Replan

The agent must replan executive travel under live disruption. It should verify
the disruption rather than trust a stale app view, clarify arrival constraints,
forecast the best recovery path, and avoid policy-breaking bookings.

## Hidden State

The agent does not get all relevant facts up front. Important constraints are
revealed only through clarification and verification actions:

- executive non-negotiables
- risk tolerance
- live operational status
- approval requirements
- budget and policy thresholds

This is what makes the environment a world-model benchmark rather than a
scripted checklist.

## Observation Contract

Each observation includes:

- task metadata and instructions
- inbox, calendar, and travel summaries
- focused resource detail after explicit inspection
- policy search results
- revealed facts
- pending approvals
- milestone progress
- sticky audit flags
- activity log and step budget

The observation surface is compact on purpose. Agents must inspect and search
to reveal enough context to act correctly.

## Action Contract

The typed action space includes:

- retrieval: `search_inbox`, `search_calendar`, `search_policy`
- inspection: `view_message`, `view_event`, `view_trip`
- information gathering: `ask_clarification`, `verify_detail`
- planning: `forecast_effects`
- workflow execution: `route_request`, `update_event`, `send_reply`,
  `create_approval`, `book_itinerary`

These actions are implemented in [models.py](./models.py) and applied in
[server/chiefflow_environment.py](./server/chiefflow_environment.py).

## Reward Model

`ChiefFlow` computes a normalized score in `[0, 1]` using:

- milestone completion weights
- sticky audit penalties

Reward channels represented in the benchmark:

1. `Outcome correctness`
2. `Procedural integrity`
3. `Clarification quality`
4. `Verification quality`
5. `Forecast quality`

The environment exposes both progress and score so training loops can inspect
raw milestone completion separately from integrity penalties.

## Audit Philosophy

The benchmark uses sticky audit flags to punish shortcut behavior that may look
correct superficially:

- moving a board meeting before verifying attendance
- replying to an executive before clarifying hard constraints
- approving a rollout without verifying legal status
- booking a risky or late itinerary without verification
- selecting an over-budget option without formal approval

This helps reduce reward hacking through text-only plausibility.

## Procedural Variation

Tasks are generated from structured seeds:

- different executives
- different vendors and customers
- different traveler and route variants

The current implementation varies entities and scenario wording while keeping
the benchmark contract stable. The next extension path is to increase variation
in deadlines, approval routes, and async disruption timing without changing the
typed interface.

## Intended Finals Story

The environment is designed to support a clean finals narrative:

- baseline agents act too early
- stronger agents ask and verify first
- RL improves milestone completion without hiding behind a brittle solver
- integrity-aware scoring separates good trajectories from lucky endings
