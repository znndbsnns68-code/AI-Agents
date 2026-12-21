"""Configuration tests for environment variables and Streamlit secrets."""
import os
import sys
import types
import unittest
from unittest.mock import patch

import config


class ApiKeyConfigTests(unittest.TestCase):
    def test_environment_variable_takes_precedence(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "env-test-key"}):
            self.assertEqual(config.get_api_key(), "env-test-key")

    def test_streamlit_secret_is_used_when_environment_is_empty(self):
        fake_streamlit = types.SimpleNamespace(
            secrets={"GEMINI_API_KEY": "streamlit-test-key"}
        )
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with patch.dict(sys.modules, {"streamlit": fake_streamlit}):
                self.assertEqual(config.get_api_key(), "streamlit-test-key")

    def test_missing_key_raises_helpful_error(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with patch.dict(sys.modules, {"streamlit": types.SimpleNamespace(secrets={})}):
                with self.assertRaisesRegex(RuntimeError, "GEMINI_API_KEY"):
                    config.get_api_key()


if __name__ == "__main__":
    unittest.main()
