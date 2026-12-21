"""Streamlit UI smoke test; no live provider credentials are required."""
import unittest
from streamlit.testing.v1 import AppTest


class StreamlitAppTests(unittest.TestCase):
    def test_dashboard_renders_without_exceptions(self):
        app = AppTest.from_file("app.py").run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("مساحة عمل الوكلاء الذكيين" in item.value for item in app.markdown))


if __name__ == "__main__":
    unittest.main()
