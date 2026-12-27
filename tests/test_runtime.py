
import unittest
from unittest.mock import patch

from src.runtime import Runtime, RuntimeError
from src.values import (
    SparkNumber,
    SparkString,
    SparkBoolean,
    SPARK_NULL,
)


class RuntimeTests(unittest.TestCase):

    def setUp(self):
        self.runtime = Runtime()

    def test_builtin_type(self):
        result = self.runtime.call_builtin(
            "type", [SparkNumber(15)]
        )
        self.assertEqual(result, SparkString("number"))

    def test_builtin_length(self):
        result = self.runtime.call_builtin(
            "length", [SparkString("Eclipse")]
        )
        self.assertEqual(result, SparkNumber(7))

    def test_builtin_number(self):
        result = self.runtime.call_builtin(
            "number", [SparkString("42")]
        )
        self.assertEqual(result, SparkNumber(42))

    def test_builtin_string(self):
        result = self.runtime.call_builtin(
            "string", [SparkNumber(42)]
        )
        self.assertEqual(result, SparkString("42"))

    def test_builtin_boolean(self):
        result = self.runtime.call_builtin(
            "boolean", [SparkNumber(1)]
        )
        self.assertEqual(result, SparkBoolean(True))

    def test_builtin_null_type(self):
        result = self.runtime.call_builtin(
            "type", [SPARK_NULL]
        )
        self.assertEqual(result, SparkString("null"))

    def test_unknown_builtin(self):
        with self.assertRaises(RuntimeError):
            self.runtime.call_builtin("unknown", [])

    def test_invalid_length(self):
        with self.assertRaises(RuntimeError):
            self.runtime.call_builtin(
                "length", [SparkNumber(10)]
            )

    def test_invalid_number(self):
        with self.assertRaises(RuntimeError):
            self.runtime.call_builtin(
                "number", [SparkString("hello")]
            )

    def test_builtin_without_arguments(self):
        with self.assertRaises(RuntimeError):
            self.runtime.call_builtin("type", [])

    @patch("src.runtime.time.sleep")
    def test_builtin_pause_zero(self, mock_sleep):
        result = self.runtime.call_builtin(
            "pause", [SparkNumber(0)]
        )

        mock_sleep.assert_called_once_with(0)
        self.assertEqual(result, SPARK_NULL)

    @patch("src.runtime.time.sleep")
    def test_builtin_pause_decimal(self, mock_sleep):
        result = self.runtime.call_builtin(
            "pause", [SparkNumber(0.5)]
        )

        mock_sleep.assert_called_once_with(0.5)
        self.assertEqual(result, SPARK_NULL)

    def test_builtin_pause_negative(self):
        with self.assertRaisesRegex(
            RuntimeError,
            "pause cannot accept a negative duration."
        ):
            self.runtime.call_builtin(
                "pause", [SparkNumber(-1)]
            )

    def test_builtin_pause_string(self):
        with self.assertRaisesRegex(
            RuntimeError,
            "pause requires a number."
        ):
            self.runtime.call_builtin(
                "pause", [SparkString("hello")]
            )

    def test_builtin_pause_without_arguments(self):
        with self.assertRaises(RuntimeError):
            self.runtime.call_builtin("pause", [])

    def test_builtin_pause_boolean(self):
        with self.assertRaisesRegex(
            RuntimeError,
            "pause requires a number."
        ):
            self.runtime.call_builtin(
                "pause", [SparkBoolean(True)]
            )


if __name__ == "__main__":
    unittest.main()
