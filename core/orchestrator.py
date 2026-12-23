"""Deterministic team runner; model/provider calls are injected by the app layer."""
from collections.abc import Callable, Iterable
from agents.base import AgentDefinition, AgentResult

AgentExecutor = Callable[[AgentDefinition, str, list[AgentResult]], str]


def run_team(
    task: str,
    agents: Iterable[AgentDefinition],
    executor: AgentExecutor,
) -> list[AgentResult]:
    """Run agents in order, passing previous outputs as context.

    This first version is intentionally sequential and provider-independent.
    It does not execute arbitrary tools or code.
    """
    if not task or not task.strip():
        raise ValueError("task must not be empty")

    results: list[AgentResult] = []
    for agent in agents:
        if not agent.enabled:
            continue
        try:
            content = executor(agent, task, list(results))
            if not isinstance(content, str) or not content.strip():
                raise ValueError("agent executor returned an empty response")
            results.append(AgentResult(
                agent_id=agent.agent_id,
                status="success",
                content=content.strip(),
            ))
        except Exception as exc:  # isolate one agent failure from the rest of the team
            results.append(AgentResult(
                agent_id=agent.agent_id,
                status="error",
                content="",
                error=f"{type(exc).__name__}: {exc}",
            ))
    return results
