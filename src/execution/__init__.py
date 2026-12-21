"""Safe execution interfaces for AI-Agents.

No user code is executed by this package unless a separately reviewed,
isolated sandbox adapter is implemented and explicitly configured.
"""
from .adapters import (
    DisabledExecutionAdapter,
    ExecutionAdapter,
    ExecutionDisabledError,
    ExecutionError,
)
from .manager import ExecutionManager

__all__ = [
    "DisabledExecutionAdapter",
    "ExecutionAdapter",
    "ExecutionDisabledError",
    "ExecutionError",
    "ExecutionManager",
]
