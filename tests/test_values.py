
import unittest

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


class ValuesTests(unittest.TestCase):

    def test_number(self):
        value = SparkNumber(15)
        self.assertEqual(value.value, 15)
        self.assertEqual(str(value), "15")

    def test_string(self):
        value = SparkString("Eclipse")
        self.assertEqual(value.value, "Eclipse")
        self.assertEqual(str(value), "Eclipse")

    def test_boolean(self):
        self.assertEqual(str(SparkBoolean(True)), "true")
        self.assertEqual(str(SparkBoolean(False)), "false")

    def test_null(self):
        self.assertIsInstance(SPARK_NULL, SparkNull)
        self.assertEqual(str(SPARK_NULL), "null")

    def test_to_spark_value(self):
        self.assertEqual(to_spark_value(15), SparkNumber(15))
        self.assertEqual(to_spark_value("Hello"), SparkString("Hello"))
        self.assertEqual(to_spark_value(True), SparkBoolean(True))
        self.assertEqual(to_spark_value(None), SPARK_NULL)

    def test_to_python_value(self):
        self.assertEqual(to_python_value(SparkNumber(15)), 15)
        self.assertEqual(to_python_value(SparkString("Hello")), "Hello")
        self.assertEqual(to_python_value(SparkBoolean(True)), True)
        self.assertIsNone(to_python_value(SPARK_NULL))

    def test_spark_type(self):
        self.assertEqual(spark_type(SparkNumber(15)), "number")
        self.assertEqual(spark_type(SparkString("Hello")), "string")
        self.assertEqual(spark_type(SparkBoolean(True)), "boolean")
        self.assertEqual(spark_type(SPARK_NULL), "null")

    def test_invalid_number(self):
        with self.assertRaises(TypeError):
            SparkNumber("15")

    def test_invalid_string(self):
        with self.assertRaises(TypeError):
            SparkString(15)

    def test_invalid_boolean(self):
        with self.assertRaises(TypeError):
            SparkBoolean(1)


if __name__ == "__main__":
    unittest.main()
