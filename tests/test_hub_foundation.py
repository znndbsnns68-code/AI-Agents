"""Unit tests for the provider-independent AI Agents Hub foundation."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from agents.registry import get_agent, get_default_agents
from core.orchestrator import run_team
from database.db import initialize_database


class HubFoundationTests(unittest.TestCase):
    def test_default_agent_catalogue_has_eight_unique_agents(self):
        agents = get_default_agents()
        ids = [agent.agent_id for agent in agents]
        self.assertEqual(len(agents), 8)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIsNotNone(get_agent("researcher"))
        self.assertIsNone(get_agent("missing"))

    def test_team_runner_passes_previous_results_to_next_agent(self):
        agents = get_default_agents()[:2]
        seen_context_sizes = []

        def executor(agent, task, previous):
            seen_context_sizes.append(len(previous))
            return f"{agent.agent_id}: {task}"

        results = run_team("prepare a plan", agents, executor)
        self.assertEqual([item.status for item in results], ["success", "success"])
        self.assertEqual(seen_context_sizes, [0, 1])
        self.assertEqual(results[-1].content, "researcher: prepare a plan")

    def test_team_runner_isolates_agent_errors(self):
        agents = get_default_agents()[:2]

        def executor(agent, task, previous):
            if agent.agent_id == "coordinator":
                raise RuntimeError("temporary failure")
            return "completed"

        results = run_team("test task", agents, executor)
        self.assertEqual([item.status for item in results], ["error", "success"])
        self.assertIn("temporary failure", results[0].error)

    def test_team_runner_rejects_empty_task(self):
        with self.assertRaises(ValueError):
            run_team("  ", get_default_agents(), lambda *_: "ok")

    def test_database_initialization_is_repeatable(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "nested" / "hub.sqlite3"
            self.assertEqual(initialize_database(db_path), db_path)
            initialize_database(db_path)

            with sqlite3.connect(db_path) as connection:
                tables = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
            self.assertTrue(
                {"agent_definitions", "tasks", "task_events"} <= tables
            )


if __name__ == "__main__":
    unittest.main()
