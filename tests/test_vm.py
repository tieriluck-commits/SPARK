
import unittest

from src.parser import Parser
from src.compiler import Compiler
from src.vm import VirtualMachine, VMError


class VMTests(unittest.TestCase):

    def run_spark(self, source):
        program = Parser.from_source(source).parse()
        instructions = Compiler().compile(program)

        vm = VirtualMachine()
        vm.run(instructions)

        return vm

    def test_show_text(self):
        vm = self.run_spark("""
            spark {
                show("Hello SPARK!")
            }
        """)
        self.assertEqual(vm.output, ["Hello SPARK!"])

    def test_variables(self):
        vm = self.run_spark("""
            spark {
                create name = "Eclipse"
                show(name)
            }
        """)
        self.assertEqual(vm.globals["name"], "Eclipse")
        self.assertEqual(vm.output, ["Eclipse"])

    def test_change_variable(self):
        vm = self.run_spark("""
            spark {
                create score = 10
                change score = 25
                show(score)
            }
        """)
        self.assertEqual(vm.globals["score"], 25)
        self.assertEqual(vm.output, [25])

    def test_change_using_previous_value(self):
        vm = self.run_spark("""
            spark {
                create score = 10
                change score = score + 5
                show(score)
            }
        """)
        self.assertEqual(vm.globals["score"], 15)
        self.assertEqual(vm.output, [15])

    def test_change_undefined_variable(self):
        with self.assertRaisesRegex(
            VMError,
            "Cannot change undefined variable: score"
        ):
            self.run_spark("""
                spark {
                    change score = 25
                }
            """)

    def test_arithmetic(self):
        vm = self.run_spark("""
            spark {
                create result = 10 + 5
                show(result)
            }
        """)
        self.assertEqual(vm.output, [15])

    def test_when_true(self):
        vm = self.run_spark("""
            spark {
                when 10 > 5 {
                    show("Yes")
                }
            }
        """)
        self.assertEqual(vm.output, ["Yes"])

    def test_when_false(self):
        vm = self.run_spark("""
            spark {
                when 5 > 10 {
                    show("Yes")
                }
                otherwise {
                    show("No")
                }
            }
        """)
        self.assertEqual(vm.output, ["No"])

    def test_repeat(self):
        vm = self.run_spark("""
            spark {
                create count = 0
                repeat count < 3 {
                    show(count)
                    create count = count + 1
                }
            }
        """)
        self.assertEqual(vm.output, [0, 1, 2])
        self.assertEqual(vm.globals["count"], 3)

    def test_function_call(self):
        vm = self.run_spark("""
            spark {
                task greet() {
                    show("Hello")
                }
                greet()
            }
        """)
        self.assertEqual(vm.output, ["Hello"])

    def test_function_return(self):
        vm = self.run_spark("""
            spark {
                task get_number() {
                    give 42
                }
                show(get_number())
            }
        """)
        self.assertEqual(vm.output, [42])

    def test_function_parameters(self):
        vm = self.run_spark("""
            spark {
                task greet(name) {
                    show(name)
                }
                greet("Eclipse")
            }
        """)
        self.assertEqual(vm.output, ["Eclipse"])

    def test_null(self):
        vm = self.run_spark("""
            spark {
                create value = null
                show(value)
            }
        """)
        self.assertEqual(vm.output, [None])

    def test_division_by_zero(self):
        with self.assertRaises(VMError):
            self.run_spark("""
                spark {
                    show(10 / 0)
                }
            """)

    def test_undefined_variable(self):
        program = Parser.from_source("""
            spark {
                show(missing)
            }
        """).parse()

        instructions = Compiler().compile(program)
        vm = VirtualMachine()

        with self.assertRaises(VMError):
            vm.run(instructions)

    def test_builtin_type(self):
        vm = self.run_spark("""
            spark {
                create name = "Eclipse"
                show(type(name))
            }
        """)
        self.assertEqual(vm.output, ["string"])

    def test_builtin_length(self):
        vm = self.run_spark("""
            spark {
                show(length("Eclipse"))
            }
        """)
        self.assertEqual(vm.output, [7])

    def test_builtin_number(self):
        vm = self.run_spark("""
            spark {
                show(number("25"))
            }
        """)
        self.assertEqual(vm.output, [25])

    def test_builtin_string(self):
        vm = self.run_spark("""
            spark {
                show(string(100))
            }
        """)
        self.assertEqual(vm.output, ["100"])

    def test_builtin_boolean(self):
        vm = self.run_spark("""
            spark {
                show(boolean(1))
            }
        """)
        self.assertEqual(vm.output, [True])

    def test_unknown_builtin(self):
        with self.assertRaises(VMError):
            self.run_spark("""
                spark {
                    show(unknown())
                }
            """)

    def test_builtin_invalid_arguments(self):
        with self.assertRaises(VMError):
            self.run_spark("""
                spark {
                    show(length(10))
                }
            """)


if __name__ == "__main__":
    unittest.main()
