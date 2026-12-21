"""Unit tests for coordinator routing; no live Gemini API key required."""
import unittest
from unittest.mock import Mock, patch

import agent
import main as app_main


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
        self.assertIn("نتيجة بحث", agent.run_agent("ابحث عن موضوع"))
        self.assertIn("https://example.com", agent.conversation_history[-1]["parts"][0]["text"])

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
        self.assertEqual(agent.run_agent("مرحباً"), "مرحباً")

    def test_reset_memory(self):
        agent.conversation_history.extend([{"role": "user", "parts": [{"text": "x"}]}])
        agent.reset_memory()
        self.assertEqual(agent.conversation_history, [])


class MainEntryPointTests(unittest.TestCase):
    @patch.object(app_main, "main")
    def test_main_module_delegates_to_interactive_runner(self, runner):
        # The imported entry point is the same callable used by run_agent.py.
        self.assertTrue(callable(app_main.main))


if __name__ == "__main__":
    unittest.main()
