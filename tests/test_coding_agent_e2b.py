"""Tests for the coding agent's explicit E2B execution handoff."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from coding_agent import execute_generated_code_if_requested
from src.execution.adapters import ExecutionDisabledError


class CodingAgentE2BTests(unittest.TestCase):
    def test_generation_without_explicit_run_intent_never_executes(self):
        with patch("coding_agent.get_execution_manager") as manager_factory:
            result = execute_generated_code_if_requested(
                "اكتب دالة تجمع رقمين", "```python\ndef add(a, b):\n    return a + b\n```"
            )
        self.assertIsNone(result)
        manager_factory.assert_not_called()

    def test_explicit_arabic_run_executes_python_block_through_manager(self):
        manager = SimpleNamespace(
            is_disabled=False,
            execute=Mock(return_value={
                "status": "success",
                "sandbox_id": "sandbox-test",
                "cleanup_status": "success",
                "stdout": "350",
                "stderr": "",
            }),
        )
        answer = "```python\nprint(100 + 250)\n```"
        with patch("coding_agent.get_execution_manager", return_value=manager):
            result = execute_generated_code_if_requested("شغّل الكود", answer)

        manager.execute.assert_called_once_with(
            "print(100 + 250)", language="python", timeout_seconds=10
        )
        self.assertEqual(result["stdout"], "350")
        self.assertEqual(result["cleanup_status"], "success")

    def test_negative_arabic_requests_never_execute(self):
        negative_requests = [
            "لا تشغّل الكود",
            "لا تشغل الكود",
            "لا أريد تشغيل الكود",
            "لا تقم بتشغيل البرنامج",
            "ما تنفذ هذا الكود",
            "لن أشغّل الكود",
        ]
        for request in negative_requests:
            with self.subTest(request=request):
                with patch("coding_agent.get_execution_manager") as manager_factory:
                    result = execute_generated_code_if_requested(
                        request, "```python\nprint(1)\n```"
                    )
                self.assertIsNone(result)
                manager_factory.assert_not_called()

    def test_negative_english_requests_never_execute(self):
        for request in ("don't run this code", "do not execute the code", "never test it"):
            with self.subTest(request=request):
                with patch("coding_agent.get_execution_manager") as manager_factory:
                    result = execute_generated_code_if_requested(
                        request, "```python\nprint(1)\n```"
                    )
                self.assertIsNone(result)
                manager_factory.assert_not_called()

    def test_natural_arabic_execution_request_routes_to_manager(self):
        manager = SimpleNamespace(
            is_disabled=False,
            execute=Mock(return_value={"status": "success", "stdout": "350"}),
        )
        with patch("coding_agent.get_execution_manager", return_value=manager):
            result = execute_generated_code_if_requested(
                "اطلب من الوكيل تنفيذ البرنامج فعلياً داخل E2B",
                "```python\nprint(100 + 250)\n```",
            )
        manager.execute.assert_called_once_with(
            "print(100 + 250)", language="python", timeout_seconds=10
        )
        self.assertEqual(result["stdout"], "350")

    def test_generated_nested_sandbox_code_is_rejected(self):
        answer = (
            "```python\nfrom e2b_code_interpreter import Sandbox\n"
            "sandbox = Sandbox()\nprint(100 + 250)\n```"
        )
        with patch("coding_agent.get_execution_manager") as manager_factory:
            result = execute_generated_code_if_requested("شغّل الكود", answer)
        self.assertEqual(result, {"status": "agent_managed_sandbox_code"})
        manager_factory.assert_not_called()

    def test_explicit_run_without_python_block_does_not_call_manager(self):
        with patch("coding_agent.get_execution_manager") as manager_factory:
            result = execute_generated_code_if_requested(
                "نفذ هذا الحل", "إليك شرح الحل دون كتلة كود."
            )
        self.assertEqual(result, {"status": "no_python_code"})
        manager_factory.assert_not_called()

    def test_multiple_python_blocks_fail_closed(self):
        answer = (
            "```python\nprint('example')\n```\n"
            "```python\nprint('actual')\n```"
        )
        with patch("coding_agent.get_execution_manager") as manager_factory:
            result = execute_generated_code_if_requested("شغّل الكود", answer)
        self.assertEqual(result, {"status": "ambiguous_python_blocks"})
        manager_factory.assert_not_called()

    def test_disabled_sandbox_fails_closed(self):
        with patch(
            "coding_agent.get_execution_manager",
            return_value=SimpleNamespace(is_disabled=True),
        ):
            with self.assertRaises(ExecutionDisabledError):
                execute_generated_code_if_requested(
                    "run this code", "```python\nprint(1)\n```"
                )


if __name__ == "__main__":
    unittest.main()
