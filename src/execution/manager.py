"""Validated entry point for code execution requests."""
from .adapters import (
    DisabledExecutionAdapter,
    ExecutionAdapter,
    ExecutionDisabledError,
    ExecutionError,
)


class ExecutionManager:
    """Validate requests and delegate only to an explicitly supplied adapter.

    The default is always disabled. Environment variables or API keys alone
    must never enable execution.
    """

    MAX_SOURCE_LENGTH = 64_000
    MIN_TIMEOUT_SECONDS = 1
    MAX_TIMEOUT_SECONDS = 30
    ALLOWED_LANGUAGES = frozenset({"python"})

    def __init__(self, adapter: ExecutionAdapter | None = None):
        if adapter is not None and not isinstance(adapter, ExecutionAdapter):
            raise TypeError("adapter must implement ExecutionAdapter")
        self._adapter = adapter if adapter is not None else DisabledExecutionAdapter()

    def execute(
        self,
        source_code: str,
        *,
        language: str = "python",
        timeout_seconds: int = 10,
    ):
        if not isinstance(source_code, str) or not source_code.strip():
            raise ValueError("source_code must be a non-empty string")
        if len(source_code) > self.MAX_SOURCE_LENGTH:
            raise ValueError("source_code exceeds the maximum allowed length")
        if language not in self.ALLOWED_LANGUAGES:
            raise ValueError("unsupported language")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, int)
            or not self.MIN_TIMEOUT_SECONDS <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS
        ):
            raise ValueError("timeout_seconds must be an integer between 1 and 30")

        try:
            return self._adapter.execute(
                source_code,
                language=language,
                timeout_seconds=timeout_seconds,
            )
        except ExecutionError:
            raise
        except Exception as exc:
            raise ExecutionError("External execution service failed") from exc


__all__ = ["ExecutionManager", "ExecutionDisabledError", "ExecutionError"]
