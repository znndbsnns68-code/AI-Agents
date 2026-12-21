"""Execution adapter contracts.

The default adapter deliberately refuses to run code. A future provider
integration must execute in a separately isolated service, not this process.
"""
from abc import ABC, abstractmethod


class ExecutionError(RuntimeError):
    """Base error for execution requests."""


class ExecutionDisabledError(ExecutionError):
    """Raised when no approved isolated execution service is configured."""


class ExecutionAdapter(ABC):
    """Interface implemented only by reviewed external sandbox adapters."""

    @abstractmethod
    def execute(self, source_code: str, *, language: str, timeout_seconds: int):
        """Execute source code in an isolated external environment."""


class DisabledExecutionAdapter(ExecutionAdapter):
    """Fail-closed adapter used until a real sandbox provider is integrated."""

    def execute(self, source_code: str, *, language: str, timeout_seconds: int):
        raise ExecutionDisabledError(
            "تنفيذ الأكواد معطّل حالياً: لم يتم ربط بيئة Sandbox خارجية ومعزولة."
        )
