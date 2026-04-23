# ChiefFlow Architecture And Implementation Guide

## Purpose

This document explains how `ChiefFlow` is implemented today.

It is aimed at:

- collaborators extending the environment
- judges or reviewers reading the code
- future maintainers who need to understand the benchmark quickly

## Repository Layout

The current repository is organized around a small OpenEnv-compatible package.

Top-level files and directories:

- [README.md](../README.md)
- [BENCHMARK_SPEC.md](../BENCHMARK_SPEC.md)
- [SUBMISSION_READY.md](../SUBMISSION_READY.md)
- [client.py](../client.py)
- [models.py](../models.py)
- [openenv.yaml](../openenv.yaml)
- [server](../server)
- [tests](../tests)
- [training](../training)
- [scripts](../scripts)
- [docs](../docs)

## Implementation Philosophy

The environment implementation is intentionally:

- typed
- explicit
- small enough to audit
- deterministic enough to debug
- modular enough to extend

The code is not optimized for cleverness.

It is optimized for trust.

That is the right tradeoff for a finals benchmark.

## Core Modules

### `models.py`

This file defines the public typed interface.

It includes:

- `ChiefFlowAction`
- `ChiefFlowObservation`
- `ChiefFlowState`
- helper models such as:
  - `DecisionOption`
  - `MessageSummary`
  - `MessageDetail`
  - `CalendarEventSummary`
  - `CalendarEventDetail`
  - `TripSummary`
  - `TripDetail`
  - `PolicyExcerpt`
  - `KnownFact`
  - `ApprovalSummary`
  - `MilestoneProgress`
  - `AuditFlag`

Why this matters:

Keeping the contract explicit makes the benchmark easier to serve,
train against,
and inspect.

### `server/tasks.py`

This file defines the task generation layer.

It includes:

- task dataclasses
- option dataclasses
- message seeds
- event seeds
- trip seeds
- policy seeds
- clarification seeds
- verification seeds
- forecast seeds
- async event seeds
- milestone specs
- audit rules
- task generators

Why this matters:

It cleanly separates scenario construction from environment stepping logic.

### `server/chiefflow_environment.py`

This is the heart of the benchmark.

It implements:

- reset
- step
- metadata
- task selection
- world-state construction
- action application
- integrity checks
- async event injection
- progress refresh
- score recalculation
- observation assembly

Why this matters:

All benchmark semantics live here.

### `server/app.py`

This file serves the environment through OpenEnv’s HTTP layer.

It provides:

- a shared environment instance
- FastAPI application construction
- a simple local server entrypoint

### `client.py`

This file wraps the served environment for local programmatic use.

It provides:

- a typed `EnvClient`
- observation parsing
- state parsing
- step payload serialization

### `tests/test_chiefflow.py`

This is the regression suite.

It tests:

- task reset behavior
- hidden fact revelation
- successful clean trajectories
- integrity penalties
- async state changes
- HTTP flow
- import correctness

## State Model Overview

`ChiefFlowState` carries all mutable episode state.

The model intentionally exposes a lot of structure,
because debugging environment behavior is easier when state is legible.

Key categories include:

### Episode Metadata

- `episode_id`
- `step_count`
- `task_id`
- `task_title`
- `family`
- `difficulty`
- `step_limit`

### Reward And Integrity

- `progress_flags`
- `audit_flags`
- `audit_penalty_total`
- `progress`
- `score`

### World Stores

- `messages`
- `events`
- `trips`
- `policies`
- `approvals`

### Information-Gathering Memory

- `known_facts`
- `clarified_topics`
- `verified_checks`
- `successful_forecasts`

### Interaction And Activity Memory

- search result ids
- focused resource ids
- viewed resource ids
- routed messages
- replies sent
- event updates
- booked itineraries
- fired async ids
- action history

This split is deliberate.

It lets the environment represent not only the world,
but also the history of how the agent interacted with it.

## Reset Flow

The reset flow is:

1. Select the task according to `task_id`,
   `difficulty`,
   or `seed`.
2. Build the initial state.
3. Build message,
   event,
   trip,
   and policy stores from structured seeds.
4. Initialize progress flags from milestone definitions.
5. Reset all audit and memory structures.
6. Rebuild lightweight search indexes.
7. Emit the first observation.

This means reset is deterministic for a given task generator and seed.

That is important for both debugging and training repeatability.

## Step Flow

The step flow is:

1. Reject if the episode is already done.
2. Increment step count.
3. Apply the action.
4. Run integrity checks.
5. Trigger async events if thresholds are reached.
6. Refresh progress flags.
7. Recalculate progress and score.
8. Build and return the new observation.

This ordering is intentional.

Why:

- action effects should happen before integrity evaluation
- integrity should happen before async injection completes the step
- progress should reflect the new world state

## Action Application Strategy

Actions are dispatched through an explicit handler map.

This keeps the code simple and inspectable.

Current handlers include:

- `_handle_noop`
- `_handle_search_inbox`
- `_handle_search_calendar`
- `_handle_search_policy`
- `_handle_view_message`
- `_handle_view_event`
- `_handle_view_trip`
- `_handle_ask_clarification`
- `_handle_verify_detail`
- `_handle_forecast_effects`
- `_handle_route_request`
- `_handle_update_event`
- `_handle_send_reply`
- `_handle_create_approval`
- `_handle_book_itinerary`

This is not just an implementation convenience.

It helps keep benchmark semantics obvious.

## Search Design

The current search implementation uses a simple token-overlap approach.

This is intentionally lightweight.

It is not meant to be the core research novelty.

Its job is to:

- force some explicit retrieval behavior
- keep the environment self-contained
- remain deterministic

Future work may strengthen retrieval realism,
but the benchmark’s main novelty does not depend on sophisticated search.

## Clarification Design

Clarification is implemented through `ClarificationSeed` definitions in the task layer.

At runtime:

- the agent submits a topic
- the environment validates it against the task
- the environment reveals a normalized fact
- the fact is stored in `known_facts`
- the topic is recorded in `clarified_topics`

This design keeps clarification:

- explicit
- auditable
- rewardable

It also prevents hidden state from feeling arbitrary.

## Verification Design

Verification works similarly through `VerificationSeed`.

At runtime:

- the agent specifies a `target_id` and `check`
- the environment validates the pair
- the environment reveals a normalized fact
- the result is stored in `known_facts`
- the key is stored in `verified_checks`
- optional patches may update the live state

The optional patch behavior is important.

It lets verification change the visible world.

This is how stale or misleading surface state can be corrected.

Example:

the trip’s visible status is patched after live verification.

## Forecast Design

Forecasting is implemented through `ForecastPlanSeed`.

At runtime:

- the agent chooses a plan id
- the agent submits expected effect ids
- the environment compares predicted effects with the task’s expected set
- successful forecasts are recorded

This is a deliberately simple interface for a deeper behavior:

predict side effects before acting.

The benchmark currently rewards exact-match side-effect prediction for seeded plans.

Future work may expand this to partial credit or richer planning telemetry.

## Integrity Check Design

Integrity logic currently branches by task family.

This is acceptable at the current benchmark size,
because it keeps the rules easy to read.

The current families are:

- `calendar_conflict`
- `inbox_escalation`
- `travel_replan`

Each family’s rules are tailored to its operational hazards.

Examples:

- moving a meeting before verification
- replying before clarification
- approving a rollout without proof
- booking an over-budget itinerary without approval
- choosing a route that still misses the critical event

## Why Integrity Checks Are Separated From Action Handlers

Action handlers mutate the world.

Integrity checks evaluate whether the mutation path was defensible.

Separating those concerns is important.

It makes the code cleaner,
and it reflects the benchmark philosophy:

correctness and integrity are related,
but not identical.

## Async Event Design

Async events are modeled as explicit seeded updates.

Current async events inject new messages after a given step threshold.

This gives the world some motion.

The benchmark is therefore not fully static after reset.

Why this matters:

- it captures real workflow drift
- it makes the agent’s plan more fragile
- it encourages attention to timing

The current async design is intentionally modest.

Future work can add richer async state updates without changing the overall structure.

## Progress Refresh Logic

Progress is derived from milestone completion.

The environment recomputes milestone flags by reading the current state:

- what was searched
- what was viewed
- what was clarified
- what was verified
- what was forecasted
- what was routed
- what was approved
- what was updated
- what was replied

This is a strong pattern because milestone completion is state-derived,
not merely action-count based.

## Score Calculation

Current score logic is:

- sum milestone weights for completed milestones
- subtract audit penalty total
- clamp to `[0, 1]`

This gives a compact and interpretable signal.

It also keeps the distinction between:

- competence progress
- integrity failures

## Observation Assembly

The observation builder is responsible for turning the full internal state into a typed external contract.

It includes:

- task metadata
- visible summaries
- focused details
- search results
- revealed facts
- approval summaries
- decision options
- progress and score
- audit flags
- available actions
- log snippets

The observation builder also normalizes the internal dictionaries into explicit typed models.

This is where a lot of benchmark readability comes from.

## Typed Normalization

One early bug in the benchmark came from passing task dataclasses directly into Pydantic models.

That failed during observation construction.

The fix was to normalize option-like structures through a dedicated conversion path before packaging the observation.

This bug was useful because it reinforced a broader lesson:

environment internals can be flexible,
but the external contract must remain clean and explicit.

## Tests As Benchmark Contracts

The test suite is not just for regression safety.

It documents the intended benchmark behavior.

Current tests cover:

### `test_reset_selects_requested_task`

Ensures task selection works and the environment exposes the expected theme and initial score state.

### `test_clarification_and_verification_surface_hidden_facts`

Ensures hidden facts are revealed correctly and that verification can patch state.

### `test_calendar_flow_scores_cleanly`

Ensures the canonical safe path can reach full score with no audit penalties.

### `test_travel_guardrail_penalizes_unsafe_booking`

Ensures obvious unsafe shortcuts are penalized.

### `test_async_message_arrives_after_threshold`

Ensures the world actually changes during the episode.

### HTTP tests

Ensure reset,
step,
state,
and import behavior work over the served interface.

## Why This Architecture Is Finals-Friendly

This architecture is strong for finals because it is:

- compact
- auditable
- testable
- typed
- extensible

Reviewers can actually read it.

That matters.

A finals project that is conceptually strong but structurally messy often loses credibility.

## Extension Plan

The best extension path is not “add more everything.”

The best extension path is structured.

### Extension Track 1: More Variation

Increase task diversity while preserving current contracts:

- more slot patterns
- more partner names
- more approval routes
- more async timing permutations

### Extension Track 2: Better Telemetry

Add richer logs for:

- channel-specific reward components
- forecast accuracy breakdown
- robustness counters

### Extension Track 3: More Integrity Depth

Add:

- privacy-specific violations
- route sequencing constraints
- escalation ordering constraints

### Extension Track 4: Stronger Eval Slices

Add held-out perturbation sets for:

- paraphrase variation
- stale state views
- delayed updates
- incomplete requests

## What Not To Change Lightly

Several parts of the architecture should be treated as benchmark pillars.

Do not change these lightly:

- typed action interface
- milestone-plus-audit scoring structure
- partial observability
- explicit clarification action
- explicit verification action
- explicit forecast action

If any of those disappear,
the project becomes a different benchmark.

## Final Architecture Summary

The implementation is intentionally straightforward.

That is a strength.

The benchmark’s value comes from:

- the task structure
- the hidden state
- the reward design
- the integrity logic

not from tricky code.

The current architecture supports exactly that.
