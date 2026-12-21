"""Tests for the keyless web search agent."""
import unittest
from unittest.mock import patch

from search_agent import search_agent


class SearchAgentTests(unittest.TestCase):
    @patch("search_agent.DDGS")
    def test_returns_search_results_and_sources(self, ddgs_factory):
        ddgs_factory.return_value.text.return_value = [
            {
                "title": "Python",
                "href": "https://www.python.org/",
                "body": "Official Python website",
            }
        ]

        result = search_agent("ما آخر إصدار من Python؟")

        self.assertTrue(result["searched"])
        self.assertIn("Official Python website", result["answer"])
        self.assertEqual(
            result["sources"], ["Python: https://www.python.org/"]
        )
        ddgs_factory.return_value.text.assert_called_once_with(
            "ما آخر إصدار من Python؟", max_results=8
        )

    @patch("search_agent.DDGS")
    def test_handles_empty_results(self, ddgs_factory):
        ddgs_factory.return_value.text.return_value = []

        result = search_agent("عبارة غير موجودة")

        self.assertFalse(result["searched"])
        self.assertEqual(result["sources"], [])
        self.assertIn("لم يعثر محرك البحث", result["answer"])

    @patch("search_agent.DDGS")
    def test_handles_provider_failure_without_gemini(self, ddgs_factory):
        ddgs_factory.return_value.text.side_effect = RuntimeError("network down")

        result = search_agent("اختبار البحث")

        self.assertFalse(result["searched"])
        self.assertEqual(result["error_type"], "RuntimeError")
        self.assertIn("محرك البحث الخارجي", result["answer"])

    def test_rejects_empty_question(self):
        result = search_agent("   ")

        self.assertFalse(result["searched"])
        self.assertIn("يرجى كتابة", result["answer"])


if __name__ == "__main__":
    unittest.main()
