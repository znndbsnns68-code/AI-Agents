"""Streamlit authentication-gate smoke test; no live provider credentials are required."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class StreamlitAppTests(unittest.TestCase):
    def test_dashboard_requires_supabase_configuration_before_rendering(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(
            any("إعداد Supabase غير مكتمل" in item.value for item in app.error)
        )
        self.assertFalse(
            any("مساحة عمل الوكلاء الذكيين" in item.value for item in app.markdown)
        )


if __name__ == "__main__":
    unittest.main()
