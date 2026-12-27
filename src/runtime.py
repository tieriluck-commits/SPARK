
import math
import time
from typing import Any

from src.values import (
    SparkNumber,
    SparkString,
    SparkBoolean,
    SparkNull,
    SPARK_NULL,
    to_spark_value,
    to_python_value,
    spark_type,
)


class RuntimeError(Exception):
    pass


class Runtime:

    def __init__(self):
        self.builtins = {
            "type": self._builtin_type,
            "length": self._builtin_length,
            "number": self._builtin_number,
            "string": self._builtin_string,
            "boolean": self._builtin_boolean,
            "pause": self._builtin_pause,
        }

    def get_builtin(self, name: str):
        if name not in self.builtins:
            raise RuntimeError(
                f"Undefined built-in function: {name}"
            )

        return self.builtins[name]

    def call_builtin(self, name: str, arguments: list):
        function = self.get_builtin(name)

        try:
            return function(*arguments)
        except TypeError as error:
            raise RuntimeError(
                f"Invalid arguments for {name}: {error}"
            ) from error
        except ValueError as error:
            raise RuntimeError(
                f"Invalid value for {name}: {error}"
            ) from error

    @staticmethod
    def _builtin_type(value: Any):
        return SparkString(spark_type(value))

    @staticmethod
    def _builtin_length(value: Any):
        value = to_python_value(value)

        if not isinstance(value, (str, list, tuple, dict)):
            raise RuntimeError(
                "length requires a string, list, or object."
            )

        return SparkNumber(len(value))

    @staticmethod
    def _builtin_number(value: Any):
        value = to_python_value(value)

        if isinstance(value, bool):
            raise RuntimeError(
                "Cannot convert a boolean to a number."
            )

        try:
            result = float(value)

            if result.is_integer():
                result = int(result)

            return SparkNumber(result)

        except (ValueError, TypeError, OverflowError) as error:
            raise RuntimeError(
                f"Cannot convert {value!r} to a number."
            ) from error

    @staticmethod
    def _builtin_string(value: Any):
        if isinstance(value, SparkNull):
            return SparkString("null")

        if isinstance(value, SparkBoolean):
            return SparkString(str(value))

        return SparkString(str(to_python_value(value)))

    @staticmethod
    def _builtin_boolean(value: Any):
        value = to_python_value(value)
        return SparkBoolean(bool(value))

    @staticmethod
    def _builtin_pause(value: Any):
        value = to_python_value(value)

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise RuntimeError(
                "pause requires a number."
            )

        if not math.isfinite(value):
            raise RuntimeError(
                "pause requires a finite number."
            )

        if value < 0:
            raise RuntimeError(
                "pause cannot accept a negative duration."
            )

        time.sleep(value)

        return SPARK_NULL
