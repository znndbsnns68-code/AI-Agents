"""Optional real-service smoke test; skipped unless DAYTONA_API_KEY is configured."""
import os
import unittest

from src.execution.daytona_adapter import DaytonaSandboxAdapter


@unittest.skipUnless(os.getenv("DAYTONA_API_KEY", "").strip(), "DAYTONA_API_KEY is not configured")
class DaytonaLiveSmokeTests(unittest.TestCase):
    def test_real_sandbox_executes_python_and_is_deleted(self):
        result = DaytonaSandboxAdapter(os.environ["DAYTONA_API_KEY"]).execute(
            "print('DAYTONA_LIVE_SANDBOX_OK')\nprint(100 + 250)",
            language="python",
            timeout_seconds=15,
        )
        self.assertEqual(result["status"], "success")
        self.assertIn("DAYTONA_LIVE_SANDBOX_OK", result["stdout"])
        self.assertIn("350", result["stdout"])
        self.assertTrue(result["sandbox_id"])
        self.assertEqual(result["cleanup_status"], "success")


if __name__ == "__main__":
    unittest.main()
