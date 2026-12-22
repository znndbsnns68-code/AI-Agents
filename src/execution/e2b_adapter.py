"""Execution adapter backed by disposable E2B Firecracker sandboxes."""
import logging

from .adapters import ExecutionAdapter, ExecutionError


logger = logging.getLogger(__name__)
# Streamlit's default logging configuration may filter INFO records. Keep
# lifecycle diagnostics visible without changing the root logger globally.
logger.setLevel(logging.INFO)


class E2BSandboxAdapter(ExecutionAdapter):
    """Run Python in a disposable, network-isolated E2B microVM.

    The E2B credential is used only by this trusted server-side SDK client.
    It is never copied into the sandbox environment or user code.
    """

    SANDBOX_LIFETIME_SECONDS = 60

    def __init__(self, api_key: str):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("A valid E2B API key is required")
        self._api_key = api_key.strip()

    def execute(self, source_code: str, *, language: str, timeout_seconds: int):
        if language != "python":
            raise ValueError("E2B adapter currently supports Python only")

        from e2b_code_interpreter import Sandbox

        sandbox = None
        sandbox_id = "unavailable"
        result = None
        try:
            logger.info("Requesting creation of E2B sandbox")
            sandbox = Sandbox.create(
                api_key=self._api_key,
                timeout=self.SANDBOX_LIFETIME_SECONDS,
                allow_internet_access=False,
                network={"allow_public_traffic": False},
            )
            sandbox_id = str(getattr(sandbox, "sandbox_id", "unknown"))
            logger.info("E2B sandbox created successfully (sandbox_id=%s)", sandbox_id)
            logger.info("Starting execution in E2B sandbox (sandbox_id=%s)", sandbox_id)

            execution = sandbox.run_code(source_code, timeout=timeout_seconds)
            error = getattr(execution, "error", None)
            if error:
                name = getattr(error, "name", "ExecutionError")
                value = getattr(error, "value", "Code execution failed")
                raise ExecutionError(f"{name}: {value}")

            logs = getattr(execution, "logs", None)
            stdout = getattr(logs, "stdout", []) if logs else []
            stderr = getattr(logs, "stderr", []) if logs else []
            logger.info("Execution completed successfully in E2B sandbox (sandbox_id=%s)", sandbox_id)
            result = {
                "status": "success",
                "sandbox_id": sandbox_id,
                "cleanup_status": "pending",
                "stdout": "\n".join(str(line) for line in (stdout or [])),
                "stderr": "\n".join(str(line) for line in (stderr or [])),
                "results": getattr(execution, "results", []) or [],
            }
            return result
        except ExecutionError:
            logger.warning("Execution failed in E2B sandbox (sandbox_id=%s)", sandbox_id)
            raise
        except Exception as exc:
            # Do not log exception text or traceback: SDK errors may contain
            # request details. The exception class is sufficient for diagnosis.
            logger.error(
                "E2B sandbox operation failed (sandbox_id=%s, error_type=%s)",
                sandbox_id,
                type(exc).__name__,
            )
            raise ExecutionError("E2B sandbox execution failed") from exc
        finally:
            if sandbox is not None:
                logger.info("Initiating kill for E2B sandbox (sandbox_id=%s)", sandbox_id)
                try:
                    sandbox.kill()
                    if result is not None:
                        result["cleanup_status"] = "success"
                    logger.info("Successfully killed E2B sandbox (sandbox_id=%s)", sandbox_id)
                except Exception as kill_error:
                    if result is not None:
                        result["cleanup_status"] = "failed"
                    # Record failure without exception text or traceback, which
                    # could expose credentials or other sensitive request data.
                    logger.warning(
                        "Failed to kill E2B sandbox (sandbox_id=%s, error_type=%s)",
                        sandbox_id,
                        type(kill_error).__name__,
                    )
            elif result is not None:
                result["cleanup_status"] = "not_created"
