"""Tests for custom agent persistence and per-session isolation."""
import tempfile
import unittest
from pathlib import Path

from agents.base import AgentDefinition
from database.db import (
    delete_custom_agent,
    initialize_database,
    list_custom_agents,
    save_agent_definition,
)


class CustomAgentPersistenceTests(unittest.TestCase):
    def test_custom_agent_can_be_saved_and_listed_for_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "hub.sqlite3"
            initialize_database(db_path)
            agent = AgentDefinition(
                agent_id="custom_test", name="وكيل تجريبي", role="writing",
                description="كتابة", instructions="اكتب بوضوح",
                icon="✍️", is_custom=True,
            )
            save_agent_definition(agent, owner_id="session-a", db_path=db_path)
            saved = list_custom_agents(owner_id="session-a", db_path=db_path)
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].name, "وكيل تجريبي")
            self.assertTrue(saved[0].is_custom)

    def test_custom_agents_are_isolated_between_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "hub.sqlite3"
            initialize_database(db_path)
            agent = AgentDefinition(
                agent_id="custom_private", name="Private", role="general",
                description="Private agent", instructions="Be useful",
                is_custom=True,
            )
            save_agent_definition(agent, owner_id="session-a", db_path=db_path)
            self.assertEqual(list_custom_agents(owner_id="session-b", db_path=db_path), ())

    def test_only_owner_can_delete_custom_agent(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "hub.sqlite3"
            initialize_database(db_path)
            agent = AgentDefinition(
                agent_id="custom_delete", name="Delete me", role="general",
                description="Test", instructions="Test", is_custom=True,
            )
            save_agent_definition(agent, owner_id="session-a", db_path=db_path)
            self.assertFalse(delete_custom_agent("custom_delete", owner_id="session-b", db_path=db_path))
            self.assertTrue(delete_custom_agent("custom_delete", owner_id="session-a", db_path=db_path))
            self.assertEqual(list_custom_agents(owner_id="session-a", db_path=db_path), ())


if __name__ == "__main__":
    unittest.main()
