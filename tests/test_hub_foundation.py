"""Tests for the provider-independent AI Agents Hub foundation."""
import sqlite3

import pytest

from agents.registry import get_agent, get_default_agents
from core.orchestrator import run_team
from database.db import initialize_database


def test_default_agent_catalogue_has_eight_unique_agents():
    agents = get_default_agents()
    ids = [agent.agent_id for agent in agents]
    assert len(agents) == 8
    assert len(ids) == len(set(ids))
    assert get_agent("researcher") is not None
    assert get_agent("missing") is None


def test_team_runner_passes_previous_results_to_next_agent():
    agents = get_default_agents()[:2]
    seen_context_sizes = []

    def executor(agent, task, previous):
        seen_context_sizes.append(len(previous))
        return f"{agent.agent_id}: {task}"

    results = run_team("prepare a plan", agents, executor)
    assert [item.status for item in results] == ["success", "success"]
    assert seen_context_sizes == [0, 1]
    assert results[-1].content == "researcher: prepare a plan"


def test_team_runner_isolates_agent_errors():
    agents = get_default_agents()[:2]

    def executor(agent, task, previous):
        if agent.agent_id == "coordinator":
            raise RuntimeError("temporary failure")
        return "completed"

    results = run_team("test task", agents, executor)
    assert [item.status for item in results] == ["error", "success"]
    assert "temporary failure" in results[0].error


def test_team_runner_rejects_empty_task():
    with pytest.raises(ValueError):
        run_team("  ", get_default_agents(), lambda *_: "ok")


def test_database_initialization_is_repeatable(tmp_path):
    db_path = tmp_path / "nested" / "hub.sqlite3"
    assert initialize_database(db_path) == db_path
    initialize_database(db_path)

    with sqlite3.connect(db_path) as connection:
        tables = {
            row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    assert {"agent_definitions", "tasks", "task_events"} <= tables
