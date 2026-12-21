"""Tests for retry and fallback behavior without calling Gemini."""
import unittest
from unittest.mock import Mock, patch

from gemini_resilience import generate_content


class TemporaryGeminiError(Exception):
    code = 503


class GeminiResilienceTests(unittest.TestCase):
    @patch("gemini_resilience.time.sleep")
    def test_retries_primary_then_succeeds(self, sleep):
        response = object()
        models = Mock()
        models.generate_content.side_effect = [
            TemporaryGeminiError("high demand"),
            response,
        ]
        client = Mock(models=models)

        result = generate_content(client, "hello", model="primary-model")

        self.assertIs(result, response)
        self.assertEqual(models.generate_content.call_count, 2)
        sleep.assert_called_once_with(1)
        self.assertEqual(
            models.generate_content.call_args.kwargs["model"], "primary-model"
        )

    @patch("gemini_resilience.time.sleep")
    def test_uses_fallback_after_primary_retries(self, sleep):
        response = object()
        models = Mock()
        models.generate_content.side_effect = [
            TemporaryGeminiError("503 unavailable"),
            TemporaryGeminiError("503 unavailable"),
            TemporaryGeminiError("503 unavailable"),
            response,
        ]
        client = Mock(models=models)

        with patch("gemini_resilience.GEMINI_FALLBACK_MODEL", "fallback-model"):
            result = generate_content(client, "hello", model="primary-model")

        self.assertIs(result, response)
        self.assertEqual(models.generate_content.call_count, 4)
        self.assertEqual(
            models.generate_content.call_args.kwargs["model"], "fallback-model"
        )
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 2])

    def test_does_not_retry_non_transient_errors(self):
        error = ValueError("invalid request")
        models = Mock()
        models.generate_content.side_effect = error
        client = Mock(models=models)

        with self.assertRaises(ValueError):
            generate_content(client, "hello", model="primary-model")

        models.generate_content.assert_called_once()


if __name__ == "__main__":
    unittest.main()
