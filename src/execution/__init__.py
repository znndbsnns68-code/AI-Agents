"""Safe execution interfaces for AI-Agents."""
from .adapters import (
    DisabledExecutionAdapter,
    ExecutionAdapter,
    ExecutionDisabledError,
    ExecutionError,
)
from .manager import ExecutionManager, get_execution_manager

__all__ = [
    "DisabledExecutionAdapter",
    "ExecutionAdapter",
    "ExecutionDisabledError",
    "ExecutionError",
    "ExecutionManager",
    "get_execution_manager",
]
