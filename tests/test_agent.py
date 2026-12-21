"""Unit tests for coordinator routing; no live Gemini API key required."""
import unittest
import runpy
from unittest.mock import Mock, patch

import agent


class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        agent.reset_memory()

    def test_empty_prompt_is_rejected(self):
        with self.assertRaises(ValueError):
            agent.run_agent("   ")

    @patch.object(agent, "_classify", return_value="SEARCH")
    @patch.object(agent, "search_agent", return_value={
        "answer": "نتيجة بحث", "searched": True, "sources": ["مصدر: https://example.com"]
    })
    def test_search_route(self, _search, _classify):
        history = []
        self.assertIn("نتيجة بحث", agent.run_agent("ابحث عن موضوع", history=history))
        self.assertIn("https://example.com", history[-1]["parts"][0]["text"])
        self.assertEqual(agent.conversation_history, [])

    @patch.object(agent, "_classify", return_value="CODE")
    @patch.object(agent, "coding_agent", return_value="حل برمجي")
    def test_code_route(self, _coding, _classify):
        self.assertEqual(agent.run_agent("اكتب كوداً"), "حل برمجي")

    @patch.object(agent, "_classify", return_value="ANALYZE")
    @patch.object(agent, "analysis_agent", return_value="تحليل")
    def test_analysis_route(self, _analysis, _classify):
        self.assertEqual(agent.run_agent("حلل البيانات"), "تحليل")

    @patch.object(agent, "_classify", return_value="CHAT")
    @patch.object(agent, "_get_client")
    def test_chat_route(self, get_client, _classify):
        client = Mock()
        client.models.generate_content.return_value.text = "مرحباً"
        get_client.return_value = client
        history = []
        self.assertEqual(agent.run_agent("مرحباً", history=history), "مرحباً")
        self.assertEqual(len(history), 2)
        self.assertEqual(agent.conversation_history, [])


    @patch.object(agent, "generate_content", side_effect=RuntimeError("429 quota exceeded"))
    @patch.object(agent, "_get_client", side_effect=RuntimeError("quota exhausted"))
    def test_local_classifier_routes_search_when_gemini_quota_is_exhausted(
        self, _get_client, _generate
    ):
        self.assertEqual(agent._classify("ابحث عن أحدث إصدارات Python"), "SEARCH")


    def test_session_histories_are_isolated(self):
        first_session = [{"role": "user", "parts": [{"text": "خاص بالأول"}]}]
        second_session = [{"role": "user", "parts": [{"text": "خاص بالثاني"}]}]
        agent.reset_memory(first_session)
        self.assertEqual(len(first_session), 0)
        self.assertEqual(second_session[0]["parts"][0]["text"], "خاص بالثاني")

    def test_reset_memory(self):
        agent.conversation_history.extend([{"role": "user", "parts": [{"text": "x"}]}])
        agent.reset_memory()
        self.assertEqual(agent.conversation_history, [])


class MainEntryPointTests(unittest.TestCase):
    @patch("run_agent.main")
    def test_main_module_delegates_to_interactive_runner(self, runner):
        runpy.run_module("main", run_name="__main__")
        runner.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
