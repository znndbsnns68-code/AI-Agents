"""Validated entry point for isolated code execution requests."""
import logging
import os

from .adapters import (
    DisabledExecutionAdapter,
    ExecutionAdapter,
    ExecutionDisabledError,
    ExecutionError,
)


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ExecutionManager:
    """Validate requests and delegate only to the reviewed Daytona adapter.

    The default is always disabled. Credentials alone never enable local
    execution; only the external Daytona sandbox adapter can execute code.
    """

    MAX_SOURCE_LENGTH = 64_000
    MIN_TIMEOUT_SECONDS = 1
    MAX_TIMEOUT_SECONDS = 30
    ALLOWED_LANGUAGES = frozenset({"python"})

    def __init__(self, adapter: ExecutionAdapter | None = None):
        if adapter is not None and not isinstance(adapter, ExecutionAdapter):
            raise TypeError("adapter must implement ExecutionAdapter")
        self._adapter = adapter if adapter is not None else DisabledExecutionAdapter()

    @property
    def is_disabled(self) -> bool:
        return isinstance(self._adapter, DisabledExecutionAdapter)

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


def get_execution_manager():
    """Return Daytona only when its server-side secret is configured; fail closed."""
    api_key = os.getenv("DAYTONA_API_KEY", "").strip()
    if not api_key:
        try:
            import streamlit as st
            api_key = str(st.secrets.get("DAYTONA_API_KEY", "")).strip()
        except Exception:
            api_key = ""

    if not api_key:
        logger.warning("DAYTONA_API_KEY is unavailable; external code execution remains disabled")
        return ExecutionManager()

    logger.info("DAYTONA_API_KEY is configured; enabling the Daytona sandbox adapter")
    from .daytona_adapter import DaytonaSandboxAdapter
    return ExecutionManager(adapter=DaytonaSandboxAdapter(api_key))


__all__ = [
    "ExecutionManager",
    "ExecutionDisabledError",
    "ExecutionError",
    "get_execution_manager",
]
