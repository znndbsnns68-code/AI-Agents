"""Security tests for the fail-closed execution boundary."""
import unittest

from src.execution import (
    DisabledExecutionAdapter,
    ExecutionDisabledError,
    ExecutionManager,
)


class ExecutionManagerSecurityTests(unittest.TestCase):
    def setUp(self):
        self.manager = ExecutionManager()

    def test_default_adapter_is_disabled(self):
        with self.assertRaises(ExecutionDisabledError):
            self.manager.execute("print('must not run')")

    def test_rejects_empty_source(self):
        with self.assertRaises(ValueError):
            self.manager.execute("   ")

    def test_rejects_oversized_source(self):
        with self.assertRaises(ValueError):
            self.manager.execute("x" * (ExecutionManager.MAX_SOURCE_LENGTH + 1))

    def test_rejects_unsupported_language(self):
        with self.assertRaises(ValueError):
            self.manager.execute("print('x')", language="shell")

    def test_rejects_float_timeout_without_truncation(self):
        with self.assertRaises(ValueError):
            self.manager.execute("print('x')", timeout_seconds=1.5)

    def test_rejects_boolean_timeout(self):
        with self.assertRaises(ValueError):
            self.manager.execute("print('x')", timeout_seconds=True)

    def test_rejects_out_of_range_timeout(self):
        for timeout in (0, 31):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError):
                    self.manager.execute("print('x')", timeout_seconds=timeout)

    def test_disabled_adapter_never_returns_fake_success(self):
        adapter = DisabledExecutionAdapter()
        with self.assertRaises(ExecutionDisabledError):
            adapter.execute("print('x')", language="python", timeout_seconds=10)

    def test_rejects_non_adapter_injection(self):
        with self.assertRaises(TypeError):
            ExecutionManager(adapter=object())


if __name__ == "__main__":
    unittest.main()
