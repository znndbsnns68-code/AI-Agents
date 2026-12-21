"""Tests for the web search agent's success and safe error reporting."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from search_agent import search_agent


class SearchAgentTests(unittest.TestCase):
    @patch("search_agent.generate_content")
    @patch("search_agent.get_api_key", return_value="test-key")
    @patch("search_agent.genai.Client")
    def test_returns_grounding_sources(self, client_factory, _api_key, generate):
        response = SimpleNamespace(
            text="نتيجة البحث",
            candidates=[
                SimpleNamespace(
                    grounding_metadata=SimpleNamespace(
                        grounding_chunks=[
                            SimpleNamespace(
                                web=SimpleNamespace(
                                    title="Python",
                                    uri="https://www.python.org/",
                                )
                            )
                        ]
                    )
                )
            ],
        )
        generate.return_value = response

        result = search_agent("ما آخر إصدار من Python؟")

        self.assertEqual(result["answer"], "نتيجة البحث")
        self.assertTrue(result["searched"])
        self.assertEqual(
            result["sources"], ["Python: https://www.python.org/"]
        )
        client_factory.assert_called_once_with(api_key="test-key")

    @patch("search_agent.get_api_key", return_value="test-key")
    @patch("search_agent.genai.Client")
    def test_masks_api_key_in_provider_error(self, client_factory, _api_key):
        client = Mock()
        client_factory.return_value = client
        client.models.generate_content.side_effect = RuntimeError(
            "request failed with api_key=AIza" + "A" * 35
        )

        with patch("search_agent.generate_content", side_effect=RuntimeError(
            "request failed with api_key=AIza" + "A" * 35
        )):
            result = search_agent("اختبار البحث")

        self.assertFalse(result["searched"])
        self.assertIn("error", result)
        self.assertNotIn("AIza", result["error"])
        self.assertIn("[مخفي]", result["error"])
        self.assertEqual(result["error_type"], "RuntimeError")

    @patch("search_agent.get_api_key", side_effect=RuntimeError("missing GEMINI_API_KEY"))
    @patch("search_agent.genai.Client")
    def test_reports_configuration_error_safely(self, client_factory, _api_key):
        result = search_agent("اختبار")

        self.assertFalse(result["searched"])
        self.assertIn("GEMINI_API_KEY", result["error"])
        client_factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
