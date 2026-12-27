
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SparkNumber:
    value: int | float

    def __post_init__(self):
        if isinstance(self.value, bool) or not isinstance(
            self.value, (int, float)
        ):
            raise TypeError("SparkNumber requires a number.")

    def __str__(self):
        return str(self.value)


@dataclass(frozen=True)
class SparkString:
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("SparkString requires a string.")

    def __str__(self):
        return self.value


@dataclass(frozen=True)
class SparkBoolean:
    value: bool

    def __post_init__(self):
        if not isinstance(self.value, bool):
            raise TypeError("SparkBoolean requires a boolean.")

    def __str__(self):
        return "true" if self.value else "false"


@dataclass(frozen=True)
class SparkNull:
    def __str__(self):
        return "null"


SPARK_NULL = SparkNull()


def to_spark_value(value: Any):
    if value is None:
        return SPARK_NULL

    if isinstance(value, bool):
        return SparkBoolean(value)

    if isinstance(value, (int, float)):
        return SparkNumber(value)

    if isinstance(value, str):
        return SparkString(value)

    if isinstance(value, (SparkNumber, SparkString, SparkBoolean, SparkNull)):
        return value

    raise TypeError(
        f"Unsupported value type for SPARK: {type(value).__name__}"
    )


def to_python_value(value: Any):
    if isinstance(value, SparkNumber):
        return value.value

    if isinstance(value, SparkString):
        return value.value

    if isinstance(value, SparkBoolean):
        return value.value

    if isinstance(value, SparkNull):
        return None

    return value


def spark_type(value: Any) -> str:
    if isinstance(value, SparkNumber):
        return "number"

    if isinstance(value, SparkString):
        return "string"

    if isinstance(value, SparkBoolean):
        return "boolean"

    if isinstance(value, SparkNull):
        return "null"

    raise TypeError(
        f"Unrecognized value type: {type(value).__name__}"
    )
