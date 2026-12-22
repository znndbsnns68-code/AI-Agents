"""Execution adapter backed by disposable Daytona sandboxes."""
import base64
import logging

from .adapters import ExecutionAdapter, ExecutionError


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class DaytonaSandboxAdapter(ExecutionAdapter):
    """Run Python in a disposable Daytona sandbox.

    The Daytona credential is used only by this trusted server-side SDK client.
    It is never copied into the sandbox environment or user code.
    """

    def __init__(self, api_key: str):
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("A valid Daytona API key is required")
        self._api_key = api_key.strip()

    def execute(self, source_code: str, *, language: str, timeout_seconds: int):
        if language != "python":
            raise ValueError("Daytona adapter currently supports Python only")

        from daytona import Daytona, DaytonaConfig

        sandbox = None
        sandbox_id = "unavailable"
        result = None
        config = DaytonaConfig(
            api_key=self._api_key,
            request_timeout=max(60, timeout_seconds + 15),
        )

        try:
            with Daytona(config) as daytona:
                try:
                    logger.info("Requesting creation of Daytona sandbox")
                    sandbox = daytona.v2.create(
                        wait_seconds=60,
                        persistent=False,
                        lifecycle_policy={
                            "timeout_seconds": max(60, timeout_seconds + 30),
                            "on_timeout": "delete",
                        },
                        network_policy={"block_all": True},
                    )
                    sandbox_id = str(getattr(sandbox, "id", "unknown"))
                    if getattr(sandbox, "state", None) != "started":
                        raise ExecutionError("Daytona sandbox did not reach the started state")
                    logger.info(
                        "Daytona sandbox created successfully (sandbox_id=%s)",
                        sandbox_id,
                    )

                    # Base64 plus argv avoids shell interpolation of user-provided source.
                    encoded_source = base64.b64encode(
                        source_code.encode("utf-8")
                    ).decode("ascii")
                    runner = (
                        "import base64; "
                        f"exec(compile(base64.b64decode({encoded_source!r}), "
                        "'<user_code>', 'exec'))"
                    )
                    logger.info(
                        "Starting Python execution in Daytona sandbox (sandbox_id=%s)",
                        sandbox_id,
                    )
                    execution = sandbox.process.run(
                        argv=["python", "-c", runner],
                        timeout=timeout_seconds + 5,
                        execution_timeout=timeout_seconds,
                    )

                    stdout = str(getattr(execution, "stdout", "") or "")
                    stderr = str(getattr(execution, "stderr", "") or "")
                    exit_code = getattr(execution, "exit_code", None)
                    if exit_code != 0:
                        logger.warning(
                            "Python execution failed in Daytona sandbox "
                            "(sandbox_id=%s, exit_code=%s)",
                            sandbox_id,
                            exit_code,
                        )
                        raise ExecutionError(
                            stderr or "Python execution failed in Daytona sandbox"
                        )

                    logger.info(
                        "Execution completed successfully in Daytona sandbox "
                        "(sandbox_id=%s)",
                        sandbox_id,
                    )
                    result = {
                        "status": "success",
                        "sandbox_id": sandbox_id,
                        "cleanup_status": "pending",
                        "stdout": stdout,
                        "stderr": stderr,
                        "exit_code": exit_code,
                    }
                    return result
                finally:
                    if sandbox is not None:
                        logger.info(
                            "Initiating deletion of Daytona sandbox (sandbox_id=%s)",
                            sandbox_id,
                        )
                        try:
                            daytona.v2.delete(sandbox, timeout=60, wait=True)
                            if result is not None:
                                result["cleanup_status"] = "success"
                            logger.info(
                                "Daytona sandbox deleted successfully (sandbox_id=%s)",
                                sandbox_id,
                            )
                        except Exception as delete_error:
                            if result is not None:
                                result["cleanup_status"] = "failed"
                            logger.warning(
                                "Failed to confirm Daytona sandbox deletion "
                                "(sandbox_id=%s, error_type=%s)",
                                sandbox_id,
                                type(delete_error).__name__,
                            )
        except ExecutionError:
            raise
        except Exception as exc:
            logger.error(
                "Daytona sandbox operation failed (sandbox_id=%s, error_type=%s)",
                sandbox_id,
                type(exc).__name__,
            )
            raise ExecutionError("Daytona sandbox execution failed") from exc
