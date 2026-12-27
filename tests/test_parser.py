
import unittest

from src.parser import (
    Parser,
    ParserError,
    CreateStatement,
    ShowStatement,
    WhenStatement,
    TaskStatement,
    RepeatStatement,
    BinaryExpression,
    StringLiteral,
    NumberLiteral,
    CallExpression,
)


class ParserTests(unittest.TestCase):

    def test_empty_program(self):
        program = Parser.from_source("spark {}").parse()
        self.assertEqual(len(program.statements), 0)

    def test_variable_declaration(self):
        program = Parser.from_source(
            'spark { create name = "Eclipse" }'
        ).parse()

        statement = program.statements[0]

        self.assertIsInstance(statement, CreateStatement)
        self.assertEqual(statement.name, "name")
        self.assertEqual(statement.value.value, "Eclipse")

    def test_show_statement(self):
        program = Parser.from_source(
            'spark { show("Hello") }'
        ).parse()

        self.assertIsInstance(
            program.statements[0],
            ShowStatement
        )

    def test_arithmetic_precedence(self):
        program = Parser.from_source(
            "spark { create result = 2 + 3 * 4 }"
        ).parse()

        expression = program.statements[0].value

        self.assertIsInstance(expression, BinaryExpression)
        self.assertEqual(expression.operator, "+")

        self.assertEqual(expression.right.operator, "*")

    def test_when_statement(self):
        program = Parser.from_source(
            "spark { when age >= 15 { show(age) } }"
        ).parse()

        self.assertIsInstance(
            program.statements[0],
            WhenStatement
        )

    def test_task_statement(self):
        program = Parser.from_source(
            "spark { task greet(name) { show(name) } }"
        ).parse()

        statement = program.statements[0]

        self.assertIsInstance(statement, TaskStatement)
        self.assertEqual(statement.name, "greet")
        self.assertEqual(statement.parameters, ["name"])

    def test_repeat_statement(self):
        program = Parser.from_source(
            "spark { repeat true { show(1) } }"
        ).parse()

        self.assertIsInstance(
            program.statements[0],
            RepeatStatement
        )

    def test_function_call(self):
        program = Parser.from_source(
            "spark { create result = calculate(5) }"
        ).parse()

        expression = program.statements[0].value

        self.assertIsInstance(expression, CallExpression)
        self.assertEqual(expression.name, "calculate")

    def test_invalid_program(self):
        with self.assertRaises(ParserError):
            Parser.from_source(
                "spark { create = 10 }"
            ).parse()


if __name__ == "__main__":
    unittest.main()
