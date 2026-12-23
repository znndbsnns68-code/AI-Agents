"""Tests for the Gemini-backed Hub agent executor."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agents.registry import get_agent
from core.gemini_executor import GeminiAgentExecutor


class GeminiAgentExecutorTests(unittest.TestCase):
    def test_executor_uses_agent_instructions_and_task(self):
        client = object()
        executor = GeminiAgentExecutor(client=client)
        response = SimpleNamespace(text="تم إنجاز المهمة")
        with patch("core.gemini_executor.generate_content", return_value=response) as generate:
            result = executor(get_agent("writer"), "اكتب تقريراً", [])

        self.assertEqual(result, "تم إنجاز المهمة")
        kwargs = generate.call_args.kwargs
        self.assertIs(generate.call_args.args[0], client)
        self.assertEqual(kwargs["contents"] and kwargs["model"], kwargs["model"])
        self.assertIn("وكيل الكتابة", kwargs["contents"])
        self.assertIn("اكتب تقريراً", kwargs["contents"])

    def test_executor_includes_successful_previous_results(self):
        from agents.base import AgentResult

        executor = GeminiAgentExecutor(client=object())
        response = SimpleNamespace(text="النتيجة النهائية")
        previous = [
            AgentResult(agent_id="researcher", status="success", content="معلومة موثوقة")
        ]
        with patch("core.gemini_executor.generate_content", return_value=response) as generate:
            executor(get_agent("writer"), "اكتب ملخصاً", previous)

        self.assertIn("معلومة موثوقة", generate.call_args.kwargs["contents"])

    def test_executor_rejects_empty_task(self):
        executor = GeminiAgentExecutor(client=object())
        with self.assertRaises(ValueError):
            executor(get_agent("writer"), "  ", [])

    def test_executor_rejects_empty_gemini_response(self):
        executor = GeminiAgentExecutor(client=object())
        with patch(
            "core.gemini_executor.generate_content",
            return_value=SimpleNamespace(text="  "),
        ):
            with self.assertRaises(ValueError):
                executor(get_agent("writer"), "اكتب تقريراً", [])


if __name__ == "__main__":
    unittest.main()
