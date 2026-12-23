"""Supabase-backed persistence. All rows are scoped by Supabase Auth + RLS."""
from __future__ import annotations

from agents.base import AgentDefinition

_client = None


def configure(client) -> None:
    global _client
    _client = client


def _db():
    if _client is None:
        raise RuntimeError("Supabase client is not configured.")
    return _client


def initialize_database():
    # Tables and RLS policies are installed once using supabase/schema.sql.
    return None


def create_task(task_id, title, status="running", owner_id="default", db_path=None):
    _db().table("tasks").insert({
        "task_id": task_id, "title": title.strip(), "status": status,
        "owner_id": owner_id,
    }).execute()


def add_task_event(task_id, agent_id, status, content=None, error=None, db_path=None):
    response = _db().table("task_events").insert({
        "task_id": task_id, "agent_id": agent_id, "status": status,
        "content": content, "error": error,
        "owner_id": _current_user_id(),
    }).execute()
    return response.data[0].get("event_id") if response.data else None


def update_task_status(task_id, status, db_path=None):
    _db().table("tasks").update({"status": status}).eq("task_id", task_id).execute()


def list_tasks(limit=50, owner_id="default", db_path=None):
    response = (_db().table("tasks")
        .select("task_id,title,status,created_at,updated_at")
        .eq("owner_id", owner_id).order("created_at", desc=True)
        .limit(max(1, min(int(limit), 200))).execute())
    return response.data or []


def get_task_details(task_id, owner_id="default", db_path=None):
    task_response = (_db().table("tasks").select(
        "task_id,title,status,created_at,updated_at"
    ).eq("task_id", task_id).eq("owner_id", owner_id).limit(1).execute())
    if not task_response.data:
        return None
    task = task_response.data[0]
    events = (_db().table("task_events").select(
        "event_id,agent_id,status,content,error,created_at"
    ).eq("task_id", task_id).eq("owner_id", owner_id)
     .order("event_id").execute())
    task["events"] = events.data or []
    return task


def save_agent_definition(agent, owner_id="default", db_path=None):
    required = ("agent_id", "name", "role", "description", "instructions")
    if any(not str(getattr(agent, field, "")).strip() for field in required):
        raise ValueError("All agent fields are required")
    if not getattr(agent, "is_custom", False):
        raise ValueError("Only custom agent definitions can be saved")
    _db().table("agent_definitions").upsert({
        "agent_id": agent.agent_id, "owner_id": owner_id,
        "name": agent.name.strip(), "role": agent.role.strip(),
        "description": agent.description.strip(),
        "instructions": agent.instructions.strip(),
        "enabled": bool(agent.enabled), "is_custom": True,
        "icon": agent.icon or "🤖",
    }, on_conflict="agent_id").execute()


def list_custom_agents(owner_id="default", db_path=None):
    response = (_db().table("agent_definitions")
        .select("agent_id,name,role,description,instructions,enabled,icon,is_custom")
        .eq("owner_id", owner_id).eq("is_custom", True)
        .order("created_at", desc=True).execute())
    return tuple(AgentDefinition(
        agent_id=row["agent_id"], name=row["name"], role=row["role"],
        description=row["description"], instructions=row["instructions"],
        enabled=bool(row["enabled"]), icon=row.get("icon") or "🤖",
        is_custom=True,
    ) for row in (response.data or []))


def delete_custom_agent(agent_id, owner_id="default", db_path=None):
    response = (_db().table("agent_definitions").delete()
        .eq("agent_id", agent_id).eq("owner_id", owner_id)
        .eq("is_custom", True).execute())
    return bool(response.data)


def _current_user_id():
    user = _db().auth.get_user().user
    if user is None:
        raise RuntimeError("A signed-in Supabase user is required.")
    return user.id
