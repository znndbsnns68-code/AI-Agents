"""Tests for task-history persistence."""
import tempfile
import unittest
from pathlib import Path

from database.db import (
    add_task_event,
    create_task,
    get_task_details,
    initialize_database,
    list_tasks,
    update_task_status,
)


class TaskPersistenceTests(unittest.TestCase):
    def test_task_and_ordered_agent_results_are_saved_and_retrieved(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "data" / "hub.sqlite3"
            initialize_database(db_path)
            create_task("task-1", "Build a launch plan", db_path=db_path)
            add_task_event("task-1", "researcher", "success",
                           content="Research output", db_path=db_path)
            add_task_event("task-1", "writer", "success",
                           content="Final report", db_path=db_path)
            update_task_status("task-1", "success", db_path=db_path)

            tasks = list_tasks(db_path=db_path)
            details = get_task_details("task-1", db_path=db_path)

            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0]["status"], "success")
            self.assertEqual(details["title"], "Build a launch plan")
            self.assertEqual(
                [event["agent_id"] for event in details["events"]],
                ["researcher", "writer"],
            )
            self.assertEqual(details["events"][1]["content"], "Final report")

    def test_task_history_is_isolated_by_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "hub.sqlite3"
            initialize_database(db_path)
            create_task("private-task", "Private prompt", owner_id="browser-a", db_path=db_path)
            self.assertEqual(
                len(list_tasks(owner_id="browser-a", db_path=db_path)), 1
            )
            self.assertEqual(
                list_tasks(owner_id="browser-b", db_path=db_path), []
            )
            self.assertIsNone(
                get_task_details("private-task", owner_id="browser-b", db_path=db_path)
            )

    def test_missing_task_returns_none(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "hub.sqlite3"
            initialize_database(db_path)
            self.assertIsNone(get_task_details("missing", db_path=db_path))


if __name__ == "__main__":
    unittest.main()
