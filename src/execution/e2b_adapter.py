"""Execution adapter backed by disposable E2B Firecracker sandboxes."""
from .adapters import ExecutionAdapter, ExecutionError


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
        try:
            sandbox = Sandbox.create(
                api_key=self._api_key,
                timeout=self.SANDBOX_LIFETIME_SECONDS,
                allow_internet_access=False,
                network={"allow_public_traffic": False},
            )
            execution = sandbox.run_code(source_code, timeout=timeout_seconds)
            error = getattr(execution, "error", None)
            if error:
                name = getattr(error, "name", "ExecutionError")
                value = getattr(error, "value", "Code execution failed")
                raise ExecutionError(f"{name}: {value}")

            logs = getattr(execution, "logs", None)
            stdout = getattr(logs, "stdout", []) if logs else []
            stderr = getattr(logs, "stderr", []) if logs else []
            return {
                "status": "success",
                "stdout": "\n".join(str(line) for line in (stdout or [])),
                "stderr": "\n".join(str(line) for line in (stderr or [])),
                "results": getattr(execution, "results", []) or [],
            }
        except ExecutionError:
            raise
        except Exception as exc:
            raise ExecutionError("E2B sandbox execution failed") from exc
        finally:
            if sandbox is not None:
                try:
                    sandbox.kill()
                except Exception:
                    # Cleanup failure is logged by the provider; never mask the
                    # original execution result or exception.
                    pass
