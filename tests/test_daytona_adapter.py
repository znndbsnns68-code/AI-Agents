"""Unit tests for the Daytona adapter using a mocked SDK."""
import base64
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from src.execution.daytona_adapter import DaytonaSandboxAdapter
from src.execution.adapters import ExecutionError


class DaytonaAdapterTests(unittest.TestCase):
    def make_sdk(self, exit_code=0, stdout="42", stderr=""):
        sandbox = MagicMock()
        sandbox.id = "test-daytona-sandbox"
        sandbox.state = "started"
        sandbox.process.run.return_value = SimpleNamespace(
            exit_code=exit_code, stdout=stdout, stderr=stderr
        )
        client = MagicMock()
        client.__enter__.return_value = client
        client.v2.create.return_value = sandbox
        sdk = types.SimpleNamespace(
            Daytona=Mock(return_value=client),
            DaytonaConfig=Mock(),
        )
        return sdk, client, sandbox

    def test_runs_python_in_daytona_and_waits_for_deletion(self):
        sdk, client, sandbox = self.make_sdk()
        with patch.dict(sys.modules, {"daytona": sdk}):
            result = DaytonaSandboxAdapter("server-side-test-key").execute(
                "print(6 * 7)", language="python", timeout_seconds=5
            )

        sdk.DaytonaConfig.assert_called_once_with(
            api_key="server-side-test-key", request_timeout=60
        )
        client.v2.create.assert_called_once_with(
            wait_seconds=60,
            persistent=False,
            lifecycle_policy={"timeout_seconds": 60, "on_timeout": "delete"},
            network_policy={"block_all": True},
        )
        _, kwargs = sandbox.process.run.call_args
        self.assertEqual(kwargs["argv"][:2], ["python", "-c"])
        self.assertEqual(kwargs["timeout"], 10)
        self.assertEqual(kwargs["execution_timeout"], 5)
        runner = kwargs["argv"][2]
        encoded = runner.split("b64decode(", 1)[1].split(")", 1)[0]
        decoded = base64.b64decode(encoded.strip("'")).decode("utf-8")
        self.assertIn("print(6 * 7)", decoded)
        client.v2.delete.assert_called_once_with(sandbox, timeout=60, wait=True)
        client.__exit__.assert_called_once()
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["stdout"], "42")
        self.assertEqual(result["sandbox_id"], "test-daytona-sandbox")
        self.assertEqual(result["cleanup_status"], "success")

    def test_failed_code_still_deletes_sandbox(self):
        sdk, client, sandbox = self.make_sdk(exit_code=1, stderr="ValueError")
        with patch.dict(sys.modules, {"daytona": sdk}):
            with self.assertRaises(ExecutionError):
                DaytonaSandboxAdapter("server-side-test-key").execute(
                    "raise ValueError()", language="python", timeout_seconds=5
                )
        client.v2.delete.assert_called_once_with(sandbox, timeout=60, wait=True)

    def test_deletion_failure_is_not_reported_as_success(self):
        sdk, client, sandbox = self.make_sdk()
        client.v2.delete.side_effect = RuntimeError("private detail")
        with patch.dict(sys.modules, {"daytona": sdk}):
            result = DaytonaSandboxAdapter("server-side-test-key").execute(
                "print('ok')", language="python", timeout_seconds=5
            )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["cleanup_status"], "failed")

    def test_rejects_non_python(self):
        with self.assertRaises(ValueError):
            DaytonaSandboxAdapter("key").execute(
                "echo hi", language="shell", timeout_seconds=5
            )

    def test_rejects_missing_api_key(self):
        with self.assertRaises(ValueError):
            DaytonaSandboxAdapter(" ")


if __name__ == "__main__":
    unittest.main()
