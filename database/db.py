"""SQLite persistence for AI Agents Hub tasks and agent outputs."""
import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(os.getenv("AI_AGENTS_DB_PATH", "data/ai_agents_hub.sqlite3"))


def _connect(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(Path(db_path), timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> Path:
    """Create or upgrade the local database; safe to call on every app rerun."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS agent_definitions (
                agent_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                description TEXT NOT NULL,
                instructions TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                is_custom INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                owner_id TEXT NOT NULL DEFAULT 'default'
            );

            CREATE TABLE IF NOT EXISTS task_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                agent_id TEXT,
                status TEXT NOT NULL,
                content TEXT,
                error TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
            );
            """
        )
        task_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(tasks)")
        }
        if "owner_id" not in task_columns:
            connection.execute(
                "ALTER TABLE tasks ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'default'"
            )
        connection.executescript(
            """
            CREATE INDEX IF NOT EXISTS idx_tasks_created_at
                ON tasks(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_tasks_owner_created
                ON tasks(owner_id, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_task_events_task_id
                ON task_events(task_id, event_id);
            """
        )
    return path


def create_task(task_id: str, title: str, status: str = "running",
                owner_id: str = "default",
                db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Persist a task before execution starts, scoped to its browser session."""
    if not task_id or not title or not title.strip():
        raise ValueError("task_id and a non-empty title are required")
    with _connect(db_path) as connection:
        connection.execute(
            "INSERT INTO tasks (task_id, title, status, owner_id) VALUES (?, ?, ?, ?)",
            (task_id, title.strip(), status, owner_id),
        )


def add_task_event(task_id: str, agent_id: str | None, status: str,
                   content: str | None = None, error: str | None = None,
                   db_path: str | Path = DEFAULT_DB_PATH) -> int:
    """Store one agent result or task-level error in execution order."""
    with _connect(db_path) as connection:
        cursor = connection.execute(
            """INSERT INTO task_events
               (task_id, agent_id, status, content, error)
               VALUES (?, ?, ?, ?, ?)""",
            (task_id, agent_id, status, content, error),
        )
        return int(cursor.lastrowid)


def update_task_status(task_id: str, status: str,
                       db_path: str | Path = DEFAULT_DB_PATH) -> None:
    with _connect(db_path) as connection:
        connection.execute(
            """UPDATE tasks SET status = ?, updated_at = CURRENT_TIMESTAMP
               WHERE task_id = ?""",
            (status, task_id),
        )


def list_tasks(limit: int = 50, owner_id: str = "default",
               db_path: str | Path = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return only this browser session's newest tasks."""
    safe_limit = max(1, min(int(limit), 200))
    with _connect(db_path) as connection:
        rows = connection.execute(
            """SELECT task_id, title, status, created_at, updated_at
               FROM tasks WHERE owner_id = ?
               ORDER BY created_at DESC, rowid DESC LIMIT ?""",
            (owner_id, safe_limit),
        ).fetchall()
    return [dict(row) for row in rows]


def get_task_details(task_id: str, owner_id: str = "default",
                     db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Return an owned task and its ordered events, or None when inaccessible."""
    with _connect(db_path) as connection:
        task = connection.execute(
            """SELECT task_id, title, status, created_at, updated_at
               FROM tasks WHERE task_id = ? AND owner_id = ?""",
            (task_id, owner_id),
        ).fetchone()
        if task is None:
            return None
        events = connection.execute(
            """SELECT event_id, agent_id, status, content, error, created_at
               FROM task_events WHERE task_id = ?
               ORDER BY event_id ASC""",
            (task_id,),
        ).fetchall()
    result = dict(task)
    result["events"] = [dict(row) for row in events]
    return result
