"""Tests for the E2B adapter without making external network calls."""
import logging
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.execution.e2b_adapter import E2BSandboxAdapter
from src.execution.adapters import ExecutionError


class E2BAdapterTests(unittest.TestCase):
    def test_lifecycle_logger_emits_info_records(self):
        self.assertLessEqual(logging.getLogger("src.execution.e2b_adapter").level, logging.INFO)

    def test_uses_offline_disposable_sandbox_and_cleans_up(self):
        sandbox = Mock()
        sandbox.sandbox_id = "test-sandbox-id"
        sandbox.run_code.return_value = SimpleNamespace(
            error=None,
            logs=SimpleNamespace(stdout=["42"], stderr=[]),
            results=[],
        )
        sandbox_factory = Mock()
        sandbox_factory.create.return_value = sandbox
        fake_module = types.SimpleNamespace(Sandbox=sandbox_factory)

        with patch.dict(sys.modules, {"e2b_code_interpreter": fake_module}):
            adapter = E2BSandboxAdapter("server-side-test-key")
            result = adapter.execute(
                "print(6 * 7)", language="python", timeout_seconds=5
            )

        sandbox_factory.create.assert_called_once_with(
            api_key="server-side-test-key",
            timeout=60,
            allow_internet_access=False,
            network={"allow_public_traffic": False},
        )
        sandbox.run_code.assert_called_once_with("print(6 * 7)", timeout=5)
        sandbox.kill.assert_called_once_with()
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["stdout"], "42")
        self.assertEqual(result["sandbox_id"], "test-sandbox-id")
        self.assertEqual(result["cleanup_status"], "success")

    def test_sandbox_is_destroyed_when_code_fails(self):
        sandbox = Mock()
        sandbox.sandbox_id = "test-sandbox-id"
        sandbox.run_code.return_value = SimpleNamespace(
            error=SimpleNamespace(name="ValueError", value="bad input"),
            logs=SimpleNamespace(stdout=[], stderr=[]),
            results=[],
        )
        fake_module = types.SimpleNamespace(
            Sandbox=SimpleNamespace(create=Mock(return_value=sandbox))
        )

        with patch.dict(sys.modules, {"e2b_code_interpreter": fake_module}):
            with self.assertRaises(ExecutionError):
                E2BSandboxAdapter("server-side-test-key").execute(
                    "raise ValueError()", language="python", timeout_seconds=5
                )

        sandbox.kill.assert_called_once_with()

    def test_kill_failure_is_reported_without_exception_text(self):
        sandbox = Mock()
        sandbox.sandbox_id = "test-sandbox-id"
        sandbox.run_code.return_value = SimpleNamespace(
            error=None,
            logs=SimpleNamespace(stdout=["2"], stderr=[]),
            results=[],
        )
        sandbox.kill.side_effect = RuntimeError("sensitive-token-must-not-appear")
        fake_module = types.SimpleNamespace(
            Sandbox=SimpleNamespace(create=Mock(return_value=sandbox))
        )

        with patch.dict(sys.modules, {"e2b_code_interpreter": fake_module}):
            with patch("src.execution.e2b_adapter.logger.warning") as warning:
                result = E2BSandboxAdapter("server-side-test-key").execute(
                    "print(1 + 1)", language="python", timeout_seconds=5
                )

        self.assertEqual(result["stdout"], "2")
        self.assertEqual(result["cleanup_status"], "failed")
        warning.assert_called_once()
        logged = " ".join(str(arg) for arg in warning.call_args.args)
        self.assertIn("RuntimeError", logged)
        self.assertNotIn("sensitive-token-must-not-appear", logged)

    def test_rejects_non_python(self):
        with self.assertRaises(ValueError):
            E2BSandboxAdapter("key").execute(
                "echo hi", language="shell", timeout_seconds=5
            )

    def test_rejects_missing_api_key(self):
        with self.assertRaises(ValueError):
            E2BSandboxAdapter(" ")


if __name__ == "__main__":
    unittest.main()
