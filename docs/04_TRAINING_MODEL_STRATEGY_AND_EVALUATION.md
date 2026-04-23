# ChiefFlow Training, Model Strategy, And Evaluation Plan

## Purpose

This document explains how `ChiefFlow` should be trained against,
which models make sense,
how local and remote compute should be used,
what the current blockers are,
and how evaluation should be structured.

It is not just a training note.

It is the operational plan for turning the benchmark into a real RL submission.

## Core Principle

The benchmark comes first.

The model stack exists to reveal whether the benchmark produces measurable learning,
not to distract from weak environment design.

This is especially important in finals.

A benchmark with a weak thesis cannot be rescued by throwing a larger model at it.

## Recommended Training Story

The strongest training story for this repo is:

1. Build a typed OpenEnv environment.
2. Establish clean baselines.
3. Warm-start with high-quality traces if available.
4. Run RL with a modern trainer such as GRPO.
5. Compare baseline and trained trajectories against the benchmark’s integrity-aware metrics.

This is stronger than:

- a purely scripted solver
- a pure prompting demo
- an unstructured fine-tune without benchmark-aligned rewards

## Why GRPO

GRPO is a practical choice here because:

- it is already supported in the current TRL stack
- it works naturally with language-model trajectories
- it provides a clear RL story without requiring a custom optimizer implementation
- it aligns with the current hackathon ecosystem around `OpenEnv + TRL`

This is why the repo includes [training/chiefflow_grpo.py](../training/chiefflow_grpo.py).

## Why We Added A Training Scaffold Early

The training scaffold exists for two reasons:

1. The finals project needs a real RL path.
2. The benchmark should be designed with training in mind from the start.

If the environment is built without a training path,
the result often becomes another static benchmark package.

That is exactly what we wanted to avoid after the round-one experience.

## Model Strategy Overview

The model strategy is intentionally hybrid.

There are three compute/model lanes:

### Lane 1: Local Open Model

Use a local open model for:

- fast iteration
- debugging tool use
- baseline training loop bring-up
- cheap repeated experiments

### Lane 2: Remote Open Model On Hugging Face

Use rented HF compute for:

- more stable full training runs
- larger context windows
- better throughput
- cleaner reportable experiments

### Lane 3: Frontier API Model

Use OpenAI or another frontier API model for:

- teacher traces
- critique
- reward rubric drafting
- baseline comparison

The benchmark should not depend entirely on Lane 3.

It is support infrastructure,
not the sole project identity.

## Recommended Local Model

For a desktop-class GPU,
the recommended family is `Gemma`.

As of **April 23, 2026**,
the current official guidance from Google’s Gemma docs points toward smaller Gemma 4 variants for desktop-class hardware.

The best local target for an `RTX 4070 12GB` is:

- `Gemma 4 A4B`

This recommendation comes from:

- [Gemma get started](https://ai.google.dev/gemma/docs/get_started)

Why this is the right local target:

- it fits the desktop/small-server usage tier
- it is much more realistic on 12GB than large 30B-class options
- it keeps iteration feasible

## Why Not A Huge Local Model

A larger local model sounds impressive,
but in practice it usually hurts hackathon velocity.

Bigger local models can create:

- memory pressure
- slower iteration
- brittle runtime setup
- lower experiment count

For finals,
more experiments on a smaller good model usually beats fewer experiments on an oversized brittle model.

## Role Of OpenAI API

OpenAI API is useful,
but it should be used selectively.

Best uses:

- generate strong seed trajectories
- draft better action rationales
- compare trained policy behavior against a frontier assistant baseline
- synthesize failure analyses

Less ideal use:

- making the entire benchmark rely on a closed API path

The benchmark should remain valuable even if the API is unavailable.

## Role Of Hugging Face Credits

Hugging Face compute is the most natural place for the serious training runs.

It is especially useful when:

- local policy blocks GPU libraries
- local VRAM is limiting
- you want cleaner long runs
- you want reproducible logs and artifacts

HF credits should be treated as the main “serious run” budget,
not the first debugging budget.

Debug locally if possible.

Train seriously on rented compute.

## Current Local Blocker

At the moment,
the main local training blocker is not the benchmark itself.

It is the local Windows runtime policy.

During setup,
CUDA PyTorch installation succeeded,
but importing `torch` failed with `WinError 4551`.

The failure indicates Windows Application Control blocked Torch CUDA DLLs such as:

- `caffe2_nvrtc.dll`
- `shm.dll`

This means:

- the local Python training stack is installed
- the local GPU exists and is visible to `nvidia-smi`
- actual local Torch runtime is blocked by system policy

This is a machine-level blocker,
not a benchmark-level blocker.

## Consequence Of The Local Blocker

Because of the policy block,
we cannot honestly claim a successful local Gemma training run yet.

We can claim:

- the environment is implemented
- the training scaffold exists
- the training dependencies were installed
- the intended local model target was chosen
- the first local runtime attempt was blocked by Windows policy

That is the current truth.

## Immediate Workaround Options

There are three serious options.

### Option 1: Fix Local Windows Policy

Best if:

- the machine is under user control
- DLL allowlisting can be changed quickly

Pros:

- fastest path to local Gemma iteration

Cons:

- policy changes may be outside hackathon time budget

### Option 2: Use A Non-Blocked Local Runtime

Examples:

- Ollama
- LM Studio
- llama.cpp based runner

Best if:

- a local non-PyTorch inference path is enough for baseline work

Pros:

- can still enable local prompting or trace generation

Cons:

- less direct for RL training loops than standard Torch tooling

### Option 3: Move Real Training To Hugging Face Compute

Best if:

- HF credits are available
- finals time is limited

Pros:

- avoids local Windows policy issues
- enables cleaner serious runs

Cons:

- depends on account setup and spend discipline

## Recommended Order Of Attack

The recommended order is:

1. Keep local environment debugging local.
2. Resolve whether local Gemma inference is possible through a non-blocked runtime.
3. If local RL remains blocked,
   move the actual GRPO run to Hugging Face compute.
4. Use OpenAI API only as optional teacher or evaluator support.

This preserves speed without letting infrastructure uncertainty stall the project.

## What The Existing Training Scaffold Does

[training/chiefflow_grpo.py](../training/chiefflow_grpo.py) currently provides:

- a basic prompt dataset generator
- a `ChiefFlowToolEnv` wrapper around the served environment
- a rendering function for structured observations
- typed tool methods for major environment actions
- a GRPO trainer setup path

This means the repo already contains the skeleton needed for a real RL run.

It does not yet contain:

- tuned hyperparameters
- multi-run experiment management
- reward telemetry dashboards
- checkpoint comparison tooling

Those are the next layers.

## Baselines We Need

To make the RL story strong,
we need at least three baselines.

### Baseline A: Weak Prompt-Only Policy

Purpose:

- establish that the benchmark is not trivial

Expected behavior:

- acts too early
- under-verifies
- misses hidden constraints

### Baseline B: Strong Frontier Prompted Policy

Purpose:

- show what a strong non-fine-tuned system can do

Expected behavior:

- much better language quality
- still inconsistent on integrity and hidden constraints

### Baseline C: Trained Open Policy

Purpose:

- show measurable improvement specifically on benchmark-aligned behavior

Expected behavior:

- more clarification when needed
- more verification before risky acts
- higher milestone completion
- fewer audit penalties

## Evaluation Philosophy

Evaluation should not reduce to a single average score.

The benchmark should report:

- average score
- average progress
- audit penalty rate
- clarification usage rate
- verification usage rate
- successful forecast rate
- task completion rate by family

This matters because two models can have similar mean scores for very different reasons.

## Suggested Evaluation Splits

### Split 1: In-Distribution Seeds

Purpose:

- measure learning on the intended benchmark surface

### Split 2: Held-Out Variants

Purpose:

- measure whether the model memorized narrow patterns

Examples:

- new names
- changed slot labels
- changed partner names
- changed approval holders

### Split 3: Robustness Slice

Purpose:

- measure resilience under perturbation

Examples:

- more ambiguous requests
- misleading visible state
- reordered messages
- slightly delayed async events

## Success Metrics

The trained policy should improve on:

- total score
- audit-free completion rate
- correct use of clarification
- correct use of verification
- correct forecast usage

The ideal headline is not only:

“score improved”

It is:

“the policy learned to stop taking unsafe shortcuts.”

That is much more benchmark-specific and much more defensible.

## Hyperparameter Strategy

Do not start with an expensive maximal run.

Start with:

- tiny prompt dataset
- low max steps
- small batch size
- short debug loops

Only scale after:

- reward signals look sane
- trajectories are being produced correctly
- tool calls are hitting the environment properly

This principle is more important than squeezing out a slightly larger first run.

## Data Strategy

The environment itself is the main data engine.

But we can still improve training quality with:

- seed trajectories from a strong teacher
- a small corpus of manually curated “safe” paths
- failure exemplars that illustrate unsafe shortcuts

This does not replace RL.

It improves warm start quality.

## How OpenAI API Can Help Without Owning The Project

A good pattern is:

- use OpenAI API to produce a few clean thought-through trajectories
- convert those into teaching traces or sanity-check references
- train the open model against the environment
- report results on the open model

That gives the project both pragmatism and credibility.

## What A Strong Training Result Would Look Like

A strong result would not merely show:

- the model got a higher score

It would show:

- the model learned to search before acting
- the model learned to ask when hidden constraints matter
- the model learned to verify stale or risky state
- the model learned to choose the safe path more often
- the model triggered fewer integrity violations

That is a benchmark win,
not just a number win.

## Suggested Training Milestones

### Milestone 1

Bring up a local or remote run that completes episodes end to end.

### Milestone 2

Confirm reward telemetry is sane.

### Milestone 3

Collect weak baseline results.

### Milestone 4

Run a first short GRPO experiment.

### Milestone 5

Inspect trajectories manually.

### Milestone 6

Tune reward shaping or prompt framing if needed.

### Milestone 7

Run the serious experiment on HF compute.

## Practical Recommendation For This Repo Right Now

Right now the most practical recommendation is:

1. Keep `Gemma 4 A4B` as the preferred local target.
2. Do not spend more time pretending the current Windows Torch block is not real.
3. Move serious RL training to Hugging Face compute if fast local policy relief is not possible.
4. Use OpenAI API later for teacher traces and comparison if credentials become available.

## Final Training Conclusion

The training path is credible.

The benchmark is ready for it.

The local model target is selected.

The current gap is infrastructure,
not benchmark design.

Once compute access is unblocked,
`ChiefFlow` is ready to move from environment-complete to training-complete.
