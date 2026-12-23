# AI Agents Hub — Foundation

This is the additive foundation for the next version of the existing AI-Agents project.
The current Streamlit application and its Gemini/Daytona modules are intentionally preserved.

## Added in phase 1

- `agents/`: provider-independent agent contracts and an eight-agent built-in catalogue.
- `core/orchestrator.py`: a sequential team runner with injectable execution, result history, and per-agent error isolation.
- `database/db.py`: repeatable SQLite schema initialization for agents, tasks, and task events.
- `tests/test_hub_foundation.py`: unit tests for the catalogue, team runner, and database bootstrap.

## Important boundaries

- The team runner is orchestration scaffolding; it does not yet call a model provider.
- No arbitrary code execution is added.
- The existing `app.py`, Gemini integration, Daytona integration, requirements, and deployment entry point are unchanged in this phase.
- Next phase: connect the agent executor to the existing Gemini provider through a small adapter, then expose the catalogue and team workflow in the Streamlit UI.

## Local checks

```bash
python -m pytest -q
```
