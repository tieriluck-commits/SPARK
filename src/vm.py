
from dataclasses import dataclass

from src.runtime import Runtime, RuntimeError as SparkRuntimeError
from src.values import to_spark_value, to_python_value


class VMError(Exception):

    def __init__(self, message, line=None, column=None):
        super().__init__(message)
        self.line = line
        self.column = column


@dataclass
class Function:
    name: str
    parameters: list
    instructions: list


class VirtualMachine:

    def __init__(self):
        self.globals = {}
        self.output = []
        self.runtime = Runtime()

    def reset(self):
        self.globals = {}
        self.output = []

    def run(self, instructions):
        self.reset()

        if not isinstance(instructions, list):
            raise VMError("The VM requires a list of instructions.")

        return self._execute(instructions, None, False)

    def call_function(self, name, arguments=None):
        if arguments is None:
            arguments = []

        if not isinstance(arguments, list):
            raise VMError("Function arguments must be a list.")

        function = self.globals.get(name)

        if not isinstance(function, Function):
            raise VMError(f"Unknown function: {name}")

        if len(arguments) != len(function.parameters):
            raise VMError(
                f"Function {name} expects "
                f"{len(function.parameters)} arguments, "
                f"received {len(arguments)}."
            )

        function_scope = dict(
            zip(function.parameters, arguments)
        )

        return self._execute(
            function.instructions,
            function_scope,
            True
        )

    def _get_name(self, name, local_scope):
        if local_scope is not None and name in local_scope:
            return local_scope[name]

        if name in self.globals:
            return self.globals[name]

        raise VMError(f"Undefined variable or function: {name}")

    def _store_name(self, name, value, local_scope):
        if local_scope is None:
            self.globals[name] = value
        else:
            local_scope[name] = value

    def _update_name(self, name, value, local_scope):
        if local_scope is not None and name in local_scope:
            local_scope[name] = value
            return

        if name in self.globals:
            self.globals[name] = value
            return

        raise VMError(f"Cannot change undefined variable: {name}")

    def _pop(self, stack):
        if not stack:
            raise VMError("Stack is empty: cannot read a value.")

        return stack.pop()

    def _execute(self, instructions, local_scope, is_function):
        stack = []
        ip = 0

        while ip < len(instructions):
            instruction = instructions[ip]
            opcode = instruction.opcode
            operand = instruction.operand

            try:
                if opcode == "LOAD_CONST":
                    stack.append(operand)

                elif opcode == "LOAD_NULL":
                    stack.append(None)

                elif opcode == "LOAD_NAME":
                    stack.append(self._get_name(operand, local_scope))

                elif opcode == "STORE_NAME":
                    value = self._pop(stack)
                    self._store_name(operand, value, local_scope)

                elif opcode == "UPDATE_NAME":
                    value = self._pop(stack)
                    self._update_name(operand, value, local_scope)

                elif opcode == "PRINT":
                    value = self._pop(stack)
                    self.output.append(value)
                    print(str(value))

                elif opcode == "POP":
                    self._pop(stack)

                elif opcode == "UNARY":
                    value = self._pop(stack)

                    try:
                        if operand == "-":
                            stack.append(-value)
                        elif operand == "!":
                            stack.append(not value)
                        else:
                            raise VMError(
                                f"Unknown unary operator: {operand}"
                            )
                    except TypeError as error:
                        raise VMError(
                            f"Invalid unary operation: {error}"
                        ) from error

                elif opcode == "BINARY":
                    right = self._pop(stack)
                    left = self._pop(stack)

                    try:
                        result = self._binary_operation(
                            left,
                            operand,
                            right
                        )
                        stack.append(result)

                    except (TypeError, ZeroDivisionError) as error:
                        raise VMError(
                            f"Invalid operation {operand!r}: {error}"
                        ) from error

                elif opcode == "JUMP":
                    if not isinstance(operand, int):
                        raise VMError("Invalid JUMP target.")

                    ip = operand
                    continue

                elif opcode == "JUMP_IF_FALSE":
                    condition = self._pop(stack)

                    if not condition:
                        if not isinstance(operand, int):
                            raise VMError(
                                "Invalid JUMP_IF_FALSE target."
                            )

                        ip = operand
                        continue

                elif opcode == "DEFINE_FUNCTION":
                    name, parameters, function_code = operand

                    function = Function(
                        name,
                        list(parameters),
                        function_code
                    )

                    self._store_name(name, function, local_scope)

                elif opcode == "CALL":
                    name, argument_count = operand

                    if len(stack) < argument_count:
                        raise VMError(
                            f"Not enough arguments in call to {name}."
                        )

                    arguments = [
                        self._pop(stack)
                        for _ in range(argument_count)
                    ]
                    arguments.reverse()

                    if (
                        local_scope is not None and name in local_scope
                    ) or name in self.globals:

                        function = self._get_name(name, local_scope)

                        if not isinstance(function, Function):
                            raise VMError(f"{name} is not a function.")

                        if len(arguments) != len(function.parameters):
                            raise VMError(
                                f"Function {name} expects "
                                f"{len(function.parameters)} arguments, "
                                f"received {len(arguments)}."
                            )

                        function_scope = dict(
                            zip(function.parameters, arguments)
                        )

                        result = self._execute(
                            function.instructions,
                            function_scope,
                            True
                        )

                        stack.append(result)

                    else:
                        try:
                            spark_arguments = [
                                to_spark_value(value)
                                for value in arguments
                            ]

                            result = self.runtime.call_builtin(
                                name,
                                spark_arguments
                            )

                            stack.append(to_python_value(result))

                        except (SparkRuntimeError, TypeError) as error:
                            raise VMError(str(error)) from error

                elif opcode == "RETURN":
                    if not is_function:
                        raise VMError(
                            "RETURN is not valid outside a function."
                        )

                    return self._pop(stack) if stack else None

                elif opcode == "HALT":
                    return None

                else:
                    raise VMError(
                        f"Unknown instruction: {opcode}"
                    )

            except VMError as error:
                if error.line is None:
                    error.line = instruction.line

                if error.column is None:
                    error.column = instruction.column

                raise

            ip += 1

        return None

    @staticmethod
    def _binary_operation(left, operator, right):

        operations = {
            "+": lambda: left + right,
            "-": lambda: left - right,
            "*": lambda: left * right,
            "/": lambda: left / right,
            "%": lambda: left % right,
            "==": lambda: left == right,
            "!=": lambda: left != right,
            ">": lambda: left > right,
            "<": lambda: left < right,
            ">=": lambda: left >= right,
            "<=": lambda: left <= right,
            "&&": lambda: bool(left) and bool(right),
            "||": lambda: bool(left) or bool(right),
        }

        if operator not in operations:
            raise VMError(f"Unknown operator: {operator}")

        return operations[operator]()
