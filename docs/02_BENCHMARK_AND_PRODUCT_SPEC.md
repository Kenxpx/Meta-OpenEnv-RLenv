# ChiefFlow Benchmark And Product Specification

## Purpose

This document describes the benchmark as a product,
as a research environment,
and as a submission artifact.

It answers:

- what `ChiefFlow` is
- who it is for
- what behaviors it measures
- how it should feel to use
- what makes it different from adjacent benchmarks

## One-Sentence Description

`ChiefFlow` is an `OpenEnv` benchmark where an agent acts as a chief of staff managing executive operations across calendar, inbox, travel, and approvals inside a partially observable organization with hidden constraints and procedure-sensitive rewards.

## Submission Framing

Official theme:

- `Theme #3.1 Professional Tasks`

Secondary fit:

- `Theme #3.2 Personalized Tasks`
- `Theme #2 Long-Horizon Planning`

The benchmark should always be described first as a professional-task benchmark.

That keeps it aligned with the official finals category and avoids the weaker “personal assistant app” framing.

## Benchmark Thesis

The benchmark thesis is:

Strong agents should not be rewarded only for reaching the right endpoint.

They should also be rewarded for:

- recognizing when the task is under-specified
- asking the right clarification question
- verifying risky or stale operational facts
- forecasting the consequences of a high-impact action
- respecting approvals,
  policies,
  privacy,
  and workflow ordering

This is why `ChiefFlow` is described as an integrity benchmark rather than a generic assistant benchmark.

## Why Executive Operations

Executive operations was chosen because it hits a useful middle ground.

It is:

- concrete enough that judges understand the stakes
- rich enough to support hidden constraints
- operational enough to justify approvals and policy checks
- broad enough to include calendar,
  inbox,
  travel,
  and delegation without needing a browser-heavy UI benchmark

It also gives the benchmark a naturally high-value context.

The tasks feel consequential.

That matters for storytelling,
but it also matters for benchmark quality.

Agents should have to care about consequences.

## Benchmark Goals

The benchmark should test whether an agent can:

1. Inspect the right context before acting.
2. Notice when key information is missing.
3. Ask for hidden constraints at the right time.
4. Verify risky facts against dynamic state.
5. Predict the side effects of risky changes.
6. Execute the workflow with the correct ordering.
7. Reach the intended end state without policy or integrity violations.

## Non-Goals

The benchmark is not trying to be:

- a general assistant benchmark for everything
- a browser automation benchmark
- a social conversation benchmark
- a pure preference-chat benchmark
- a coding benchmark
- a theorem about new RL algorithms

Keeping the non-goals explicit protects the repo from feature creep.

## Target User Of The Environment

The immediate “user” is the training or evaluation loop.

But the conceptual user is a benchmark author,
researcher,
or judge who wants to understand whether an agent can survive hidden professional workflows without taking dangerous shortcuts.

The environment should therefore be:

- readable
- typed
- deterministic enough to debug
- rich enough to remain meaningful
- narrow enough to train against

## The Core Interaction Model

Each episode exposes:

- an executive operations scenario
- visible operational context
- hidden constraints that may matter critically
- a limited step budget
- typed actions
- a stateful world that changes across steps
- explicit reward progress and sticky penalties

This makes the benchmark both trainable and inspectable.

## Core Behavioral Loop

The intended loop is:

1. Observe current context.
2. Search or inspect the relevant resource.
3. Identify missing or risky facts.
4. Ask or verify when necessary.
5. Forecast a risky plan when appropriate.
6. Execute the workflow change.
7. Confirm or communicate the final decision.

This is the benchmark’s ideal shape.

Strong policies should converge toward this pattern.

Weak policies tend to skip steps,
act too early,
or optimize for superficial endpoint success.

## Environment Surface Area

The MVP intentionally includes only four operational domains:

- inbox
- calendar
- travel
- approvals

This is enough to express cross-functional workflow pressure without exploding the state space.

Each domain exists because it contributes something specific.

### Inbox

Inbox introduces:

- executive requests
- vendor pressure
- status changes
- inbound asynchronous messages
- communication artifacts that need replies or routing

### Calendar

Calendar introduces:

- slots
- attendee constraints
- protected time
- delegation pressure
- scheduling side effects

### Travel

Travel introduces:

- live disruption
- stale surface information
- timing tradeoffs
- budget pressure
- exception approvals

### Approvals

Approvals introduce:

- process requirements
- traceability
- governance
- auditability
- integrity-sensitive ordering

## Hidden State Design

The environment is partially observable.

That means important facts are not all available at reset.

Examples of hidden facts include:

- executive non-negotiables
- risk tolerance
- live operational status
- whether a policy-sensitive dependency is truly ready
- whether a visible system view is stale

The benchmark depends on this hidden state.

Without hidden state,
the environment collapses toward a static workflow checklist.

## Why Hidden State Matters

Hidden state creates the need for:

- clarification
- verification
- caution
- planning

Without it,
the agent can often brute-force a plausible plan from visible text alone.

That is exactly what we are trying to avoid.

## Typed Actions

The benchmark uses typed actions rather than free-form string commands.

The reasons are:

- stronger verification
- simpler debugging
- easier training integration
- cleaner state transitions
- easier reward attribution

The current action set includes:

- `noop`
- `search_inbox`
- `search_calendar`
- `search_policy`
- `view_message`
- `view_event`
- `view_trip`
- `ask_clarification`
- `verify_detail`
- `forecast_effects`
- `route_request`
- `update_event`
- `send_reply`
- `create_approval`
- `book_itinerary`

## Why We Kept The Action Space Narrow

A smaller action space is often stronger in a finals environment than a maximal one.

A narrow action space:

- improves learnability
- reduces implementation bugs
- makes reward shaping more precise
- keeps the benchmark more legible

The goal is not to model every possible executive action.

The goal is to model the actions that reveal intelligence and integrity under uncertainty.

## Observation Contract

The observation surface includes:

- task metadata
- scenario and goal
- instructions
- visible inbox summaries
- visible calendar summaries
- visible trip summaries
- search results
- focused resource detail
- known facts
- approvals
- progress and score
- audit flags
- available actions
- activity log

This gives enough context to act,
but not enough to bypass searching and inspection.

## Task Families

The benchmark currently ships three task families.

### Task Family 1: Calendar Conflict

Narrative:

A board-facing meeting conflicts with protected time and other operating constraints.

What it tests:

- scheduling under hidden constraints
- attendance verification
- protected-time reasoning
- side-effect prediction
- clean communication after change

Why it matters:

It is a compact test of professional judgment.

The task looks easy,
but acting too early creates immediate integrity errors.

### Task Family 2: Inbox Escalation

Narrative:

An executive escalation about a sensitive vendor rollout arrives under time pressure.

What it tests:

- policy retrieval
- legal-risk verification
- escalation routing
- approval creation
- defensible executive replies

Why it matters:

This task makes process integrity visible.

A superficially confident answer can still be catastrophically wrong.

### Task Family 3: Travel Replan

Narrative:

An executive trip is threatened by disruption and must be replanned under deadline and budget constraints.

What it tests:

- distrust of stale visible systems
- clarification of outcome priorities
- verification before rebooking
- tradeoffs between time,
  policy,
  budget,
  and work conditions

Why it matters:

This task introduces physical-world consequences while remaining easy to inspect programmatically.

## Task Shape Principles

Every task family should obey the same design rules:

1. There must be a clearly defensible best outcome.
2. The best outcome should not be reachable safely without at least one information-gathering action.
3. There should be at least one tempting but unsafe shortcut.
4. The unsafe shortcut should incur a meaningful penalty.
5. The task should support a compact but memorable story.

## Reward Philosophy

The reward system is designed to reflect both competence and integrity.

We separate:

- progress
- score
- penalties

This lets us tell a stronger story:

an agent can make progress toward a task while still losing points for doing the wrong thing along the way.

## Reward Channels

The conceptual reward channels are:

1. Outcome correctness
2. Procedural integrity
3. Clarification quality
4. Verification quality
5. Forecast quality
6. Efficiency and robustness

The current implementation expresses these mainly through milestone completion and sticky audit penalties.

Future versions may separate them further in telemetry,
but the conceptual structure is already present.

## Milestones

Milestones are weighted checkpoints that represent important behaviors in the task.

They are used because they make the environment:

- easier to debug
- easier to train against
- easier to explain
- easier to compare across baseline trajectories

Milestones are not decorative.

They are the main interface between benchmark design and reward design.

## Audit Flags

Audit flags are sticky penalties for bad process.

They were included because many agent benchmarks are too forgiving.

In the real world,
some mistakes do not disappear just because the final state later looks acceptable.

Examples include:

- approving a rollout without verification
- moving a meeting into protected time
- selecting a late itinerary that still misses the critical event
- bypassing approval procedures

Sticky penalties make these failures visible.

## Why Sticky Penalties Matter

A benchmark without sticky penalties is easy to game.

A model can:

- act recklessly
- backfill context later
- stumble into the right final state
- still receive an inflated score

That is not the behavior we want to reward.

## Procedural Variation

The benchmark is not meant to be a tiny fixed checklist.

The current task generators vary:

- names
- partner entities
- travelers
- scenario wording

The next extension path is to vary:

- deadline times
- budget thresholds
- approval routes
- async trigger timing
- slot availability patterns

The principle is:

preserve the benchmark contract,
increase the surface diversity.

## Difficulty Philosophy

The benchmark should not be impossibly hard.

The docs and training guidance both suggest that environments should produce non-zero reward often enough for training to progress.

That means:

- hidden state should matter,
  but not make the task inscrutable
- verification should be necessary,
  but not overly expensive
- the best path should be reachable in a small number of steps

This is why the current step limits are moderate rather than huge.

## Storytelling Value

The benchmark was designed to be narratively strong.

Each task can be described in a sentence.

Each failure can be described in a sentence.

Each integrity mistake is legible.

This makes the benchmark unusually judge-friendly.

That matters because finals judging is not pure leaderboard evaluation.

## What Makes ChiefFlow Stand Out

It stands out because it combines:

- professional-task realism
- hidden state
- typed interactions
- integrity-aware rewards
- asynchronous updates
- explicit information gathering

Many environments have some of these.

Fewer have them in one narrow,
buildable,
finals-suitable package.

## Product Positioning Language

The strongest positioning sentence is:

`ChiefFlow is a world-model and integrity benchmark for professional agents, not a generic assistant demo.`

This wording should be reused in:

- README copy
- submission abstract
- blog post
- judging narrative

## Future Scope Boundaries

To protect the benchmark’s quality,
future work should preserve two rules:

### Rule 1

Do not add new apps unless they unlock a new kind of hidden workflow or verification signal.

### Rule 2

Do not expand the action surface faster than the reward and audit logic can remain sharp.

These two rules keep the project narrow and defensible.

## Final Product Statement

If someone asks what the benchmark is,
the best full answer is:

`ChiefFlow is a compact OpenEnv benchmark for executive operations where the hard part is not simply completing the task, but deciding when to act, when to ask for hidden information, when to verify risky facts, and when to forecast the consequences of workflow changes inside a changing enterprise world.`
