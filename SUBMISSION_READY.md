# Submission Checklist

## Environment

- [x] `ChiefFlow` OpenEnv server boots through `server.app:app`
- [x] Typed action, observation, and state models are defined
- [x] Three task families are implemented
- [x] Hidden facts require clarification or verification
- [x] Sticky audit penalties are enforced
- [x] Async events are injected during episodes
- [x] HTTP reset/step/state flow is covered by tests

## Validation

- [x] `python -m unittest discover -s tests -v`
- [x] `python scripts/self_check.py`
- [ ] `docker build -t chiefflow:latest .`
- [ ] local manual run against `http://127.0.0.1:8000`

## Packaging

- [x] `README.md` explains the benchmark clearly
- [x] `BENCHMARK_SPEC.md` documents the environment contract
- [x] `.env.example` is aligned with the project
- [x] training scaffold exists at `training/chiefflow_grpo.py`
- [ ] Hugging Face Space created or updated
- [ ] project card, blog post, and final write-up aligned with the `3.1` theme

## Finals Narrative

Keep the project framing consistent:

- `ChiefFlow` is a world-model and integrity benchmark for executive operations
- it belongs primarily to `Theme #3.1 Professional Tasks`
- the benchmark measures `Act / Ask / Verify / Forecast`
- the main novelty is hidden workflows plus procedure-aware scoring

## Do Not Regress

- Do not replace the environment with a hand-written solver
- Do not collapse scoring into text-only judging
- Do not broaden the MVP with extra apps before the current tasks are polished
- Do not remove audit penalties just to make training easier
