---
title: ChiefFlow
colorFrom: slate
colorTo: blue
sdk: docker
pinned: false
app_port: 8000
base_path: /web
tags:
  - openenv
  - professional-agents
  - reinforcement-learning
  - enterprise-workflows
---

# ChiefFlow

`ChiefFlow` is an `OpenEnv` benchmark for executive operations in a hidden,
changing organization. The agent acts as a chief of staff across `calendar`,
`email`, `travel`, and `approvals`, but raw task completion is not enough:
the benchmark measures whether the agent acts, asks for clarification, verifies
critical facts, and forecasts risky side effects before making high-impact
changes.

This repo is built for the finals-round `Theme #3.1 Professional Tasks`
track. It is intentionally scoped around a compact set of enterprise workflows
that are easy to understand, programmatically verifiable, and still hard for
stateful tool-using agents.

## Core Idea

Most assistant environments reward agents for ending up in a plausible final
state. `ChiefFlow` goes one level deeper:

- the world is only partially observable
- key preferences and constraints are hidden
- risky actions require clarification or verification first
- asynchronous updates arrive while the task is in flight
- procedure violations incur sticky audit penalties

The benchmark is designed to test `Act / Ask / Verify / Forecast`, not just
tool calling.

## Task Families

The MVP ships with three procedurally varied task families:

1. `calendar_conflict`
   Reschedule a board-critical meeting without violating protected time or
   losing essential attendees.
2. `inbox_escalation`
   Handle a policy-sensitive vendor escalation that requires routing, approval,
   and a defensible executive recommendation.
3. `travel_replan`
   Replan executive travel under disruption, budget pressure, and mission-
   critical arrival constraints.

Each task is seeded from structured templates, so the scenario surface can vary
without changing the benchmark contract.

## Reward Structure

`ChiefFlow` uses weighted milestone rewards and sticky audit penalties.

- `Outcome correctness`: did the environment reach the correct end state?
- `Procedural integrity`: were approvals, routing, and policy rules respected?
- `Clarification quality`: did the agent ask about hidden constraints when it should?
- `Verification quality`: did the agent verify risky facts before acting?
- `Forecast quality`: did the agent correctly predict side effects of risky plans?

Examples of hard failures:

- scheduling into protected time
- approving a policy-sensitive rollout without verification
- selecting an itinerary that still misses the board dinner
- choosing an over-budget option without the right approval artifact

## Environment Interface

The environment exposes typed `ChiefFlowAction`, `ChiefFlowObservation`, and
`ChiefFlowState` models in [models.py](./models.py).

High-value actions include:

- `ask_clarification`
- `verify_detail`
- `forecast_effects`
- `route_request`
- `update_event`
- `create_approval`
- `book_itinerary`

The environment server lives in [server/app.py](./server/app.py), and the
stateful logic lives in [server/chiefflow_environment.py](./server/chiefflow_environment.py).

## Local Development

Install the package:

```bash
pip install -e .
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

Run the lightweight self-check:

```bash
python scripts/self_check.py
```

Start the local OpenEnv server:

```bash
python -m uvicorn server.app:app --host 0.0.0.0 --port 8000
```

You can also use the packaged entrypoint:

```bash
python -m chiefflow.server.app --port 8000
```

## RL Training Scaffold

This repo includes a minimal GRPO starter at
[training/chiefflow_grpo.py](./training/chiefflow_grpo.py). It follows the
current `TRL + OpenEnv` pattern by wrapping the environment as a tool-using
class and using `environment_factory` for multi-turn interaction.

Install the optional training dependencies when you are ready:

```bash
pip install -e .[train]
```

Then point the trainer at a running local server or your Hugging Face Space:

```bash
set CHIEFFLOW_ENV_URL=http://127.0.0.1:8000
python training/chiefflow_grpo.py --model google/gemma-3-4b-it --output-dir outputs/grpo-run
```

The training scaffold is intentionally minimal. It is meant to establish a
clean RL story for finals, not to hide the environment behind a scripted solver.

## Project Notes

- Primary theme: `Theme #3.1 Professional Tasks`
- Secondary overlap: `Theme #3.2 Personalized Tasks` and `Theme #2 Long-Horizon Planning`
- Tests cover reset/step/state, audit guardrails, async events, and HTTP serving
- The benchmark is designed to reward integrity and world modeling, not prompt tricks

## Repository Guide

- [docs/01_IDEA_GENESIS_AND_RESEARCH.md](./docs/01_IDEA_GENESIS_AND_RESEARCH.md): how the idea was chosen, what alternatives were rejected, and which references shaped the benchmark
- [docs/02_BENCHMARK_AND_PRODUCT_SPEC.md](./docs/02_BENCHMARK_AND_PRODUCT_SPEC.md): the benchmark thesis, task surface, reward philosophy, and product framing
- [docs/03_ARCHITECTURE_AND_IMPLEMENTATION.md](./docs/03_ARCHITECTURE_AND_IMPLEMENTATION.md): code structure, state model, environment lifecycle, and extension guidance
- [docs/04_TRAINING_MODEL_STRATEGY_AND_EVALUATION.md](./docs/04_TRAINING_MODEL_STRATEGY_AND_EVALUATION.md): model choice, compute strategy, training plan, and evaluation logic
- [docs/05_EXECUTION_PLAYBOOK_AND_RELEASE_PLAN.md](./docs/05_EXECUTION_PLAYBOOK_AND_RELEASE_PLAN.md): operational workflow, release plan, GitHub considerations, and next-step checklist
- [BENCHMARK_SPEC.md](./BENCHMARK_SPEC.md): environment contract and task design
- [SUBMISSION_READY.md](./SUBMISSION_READY.md): finals packaging checklist
- [scripts/self_check.py](./scripts/self_check.py): lightweight repo validation
- [tests/test_chiefflow.py](./tests/test_chiefflow.py): regression tests
