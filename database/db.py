"""Persistence facade: Supabase in hosted deployments, SQLite for local tests."""
from database import sqlite_store as _sqlite
from database import supabase_store as _supabase


def configure_supabase(client):
    _supabase.configure(client)


def _use_supabase():
    return _supabase._client is not None


def initialize_database(*args, **kwargs):
    if _use_supabase():
        return _supabase.initialize_database()
    return _sqlite.initialize_database(*args, **kwargs)


def create_task(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).create_task(*args, **kwargs)


def add_task_event(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).add_task_event(*args, **kwargs)


def update_task_status(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).update_task_status(*args, **kwargs)


def list_tasks(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).list_tasks(*args, **kwargs)


def get_task_details(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).get_task_details(*args, **kwargs)


def save_agent_definition(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).save_agent_definition(*args, **kwargs)


def list_custom_agents(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).list_custom_agents(*args, **kwargs)


def delete_custom_agent(*args, **kwargs):
    return (_supabase if _use_supabase() else _sqlite).delete_custom_agent(*args, **kwargs)
