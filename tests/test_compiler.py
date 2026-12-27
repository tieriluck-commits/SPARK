
import unittest

from src.parser import Parser, ParserError
from src.compiler import Compiler


class CompilerTests(unittest.TestCase):

    def compile_source(self, source):
        program = Parser.from_source(source).parse()
        return Compiler().compile(program)

    def test_variable_declaration(self):
        instructions = self.compile_source("""
            spark {
                create age = 15
            }
        """)

        opcodes = [i.opcode for i in instructions]

        self.assertEqual(
            opcodes,
            ["LOAD_CONST", "STORE_NAME", "HALT"]
        )
        self.assertEqual(instructions[1].operand, "age")

    def test_show_statement(self):
        instructions = self.compile_source("""
            spark {
                show("Hello SPARK!")
            }
        """)

        opcodes = [i.opcode for i in instructions]

        self.assertEqual(
            opcodes,
            ["LOAD_CONST", "PRINT", "HALT"]
        )

    def test_arithmetic_expression(self):
        instructions = self.compile_source("""
            spark {
                show(2 + 3 * 4)
            }
        """)

        operations = [
            i.operand
            for i in instructions
            if i.opcode == "BINARY"
        ]

        self.assertEqual(operations, ["*", "+"])

    def test_when_statement(self):
        instructions = self.compile_source("""
            spark {
                when true {
                    show("Access granted")
                }
            }
        """)

        opcodes = [i.opcode for i in instructions]

        self.assertIn("JUMP_IF_FALSE", opcodes)
        self.assertIn("PRINT", opcodes)
        self.assertEqual(opcodes[-1], "HALT")

    def test_otherwise_statement(self):
        instructions = self.compile_source("""
            spark {
                when false {
                    show("A")
                }
                otherwise {
                    show("B")
                }
            }
        """)

        opcodes = [i.opcode for i in instructions]

        self.assertEqual(opcodes.count("JUMP_IF_FALSE"), 1)
        self.assertEqual(opcodes.count("JUMP"), 1)
        self.assertEqual(opcodes.count("PRINT"), 2)

    def test_repeat_statement(self):
        instructions = self.compile_source("""
            spark {
                repeat false {
                    show("Hello")
                }
            }
        """)

        opcodes = [i.opcode for i in instructions]

        self.assertIn("JUMP_IF_FALSE", opcodes)
        self.assertIn("JUMP", opcodes)

    def test_task_statement(self):
        instructions = self.compile_source("""
            spark {
                task greet(name) {
                    show(name)
                }
            }
        """)

        function = instructions[0]

        self.assertEqual(function.opcode, "DEFINE_FUNCTION")
        self.assertEqual(function.operand[0], "greet")
        self.assertEqual(function.operand[1], ["name"])

        function_opcodes = [
            i.opcode for i in function.operand[2]
        ]

        self.assertIn("PRINT", function_opcodes)
        self.assertEqual(function_opcodes[-1], "RETURN")

    def test_function_call(self):
        instructions = self.compile_source("""
            spark {
                greet("Eclipse")
            }
        """)

        call = next(
            i for i in instructions
            if i.opcode == "CALL"
        )

        self.assertEqual(call.operand, ("greet", 1))

    def test_give_statement(self):
        instructions = self.compile_source("""
            spark {
                task get_value() {
                    give 42
                }
            }
        """)

        function_code = instructions[0].operand[2]

        self.assertEqual(
            [i.opcode for i in function_code],
            ["LOAD_CONST", "RETURN"]
        )

    def test_give_null(self):
        instructions = self.compile_source("""
            spark {
                task finish() {
                    give
                }
            }
        """)

        function_code = instructions[0].operand[2]

        self.assertEqual(
            [i.opcode for i in function_code],
            ["LOAD_NULL", "RETURN"]
        )

    def test_invalid_input(self):
        with self.assertRaises(ParserError):
            Parser.from_source(
                "this is not valid SPARK"
            ).parse()


if __name__ == "__main__":
    unittest.main()
