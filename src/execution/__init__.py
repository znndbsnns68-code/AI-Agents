"""Safe execution interfaces for AI-Agents."""
from .adapters import (
    DisabledExecutionAdapter,
    ExecutionAdapter,
    ExecutionDisabledError,
    ExecutionError,
)
from .manager import ExecutionManager, get_execution_manager
from .daytona_adapter import DaytonaSandboxAdapter

__all__ = [
    "DisabledExecutionAdapter",
    "ExecutionAdapter",
    "ExecutionDisabledError",
    "ExecutionError",
    "ExecutionManager",
    "DaytonaSandboxAdapter",
    "get_execution_manager",
]
