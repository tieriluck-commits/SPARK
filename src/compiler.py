from dataclasses import dataclass
from typing import Any

from src.parser import (
    Program,
    Block,
    CreateStatement,
    ChangeStatement,
    ShowStatement,
    WhenStatement,
    TaskStatement,
    GiveStatement,
    RepeatStatement,
    ExpressionStatement,
    NumberLiteral,
    StringLiteral,
    BooleanLiteral,
    NullLiteral,
    Identifier,
    BinaryExpression,
    UnaryExpression,
    CallExpression,
)


class CompilerError(Exception):
    pass


@dataclass
class Instruction:
    opcode: str
    operand: Any = None
    line: int = None
    column: int = None

    def __repr__(self):
        if self.operand is None:
            return self.opcode
        return f"{self.opcode} {self.operand}"


class Compiler:

    def __init__(self):
        self.instructions = []

    def emit(self, opcode, operand=None, node=None):
        instruction = Instruction(
            opcode=opcode,
            operand=operand,
            line=getattr(node, "line", None),
            column=getattr(node, "column", None),
        )

        self.instructions.append(instruction)
        return len(self.instructions) - 1

    def patch(self, position, target):
        self.instructions[position].operand = target

    def compile(self, program):
        if not isinstance(program, Program):
            raise CompilerError(
                "The compiler requires a Program object."
            )

        self.instructions = []

        self.compile_block(Block(program.statements))
        self.emit("HALT")

        return self.instructions

    def compile_block(self, block):
        if not isinstance(block, Block):
            raise CompilerError("Invalid block.")

        for statement in block.statements:
            self.compile_statement(statement)

    def compile_statement(self, statement):

        if isinstance(statement, CreateStatement):
            self.compile_expression(statement.value)
            self.emit("STORE_NAME", statement.name, statement)
            return

        if isinstance(statement, ChangeStatement):
            self.compile_expression(statement.value)
            self.emit("UPDATE_NAME", statement.name, statement)
            return

        if isinstance(statement, ShowStatement):
            self.compile_expression(statement.expression)
            self.emit("PRINT", node=statement)
            return

        if isinstance(statement, ExpressionStatement):
            self.compile_expression(statement.expression)
            self.emit("POP", node=statement)
            return

        if isinstance(statement, WhenStatement):
            self.compile_expression(statement.condition)

            false_jump = self.emit(
                "JUMP_IF_FALSE",
                node=statement
            )

            self.compile_block(statement.body)

            if statement.otherwise is not None:
                end_jump = self.emit("JUMP", node=statement)

                self.patch(
                    false_jump,
                    len(self.instructions)
                )

                self.compile_block(statement.otherwise)

                self.patch(
                    end_jump,
                    len(self.instructions)
                )
            else:
                self.patch(
                    false_jump,
                    len(self.instructions)
                )

            return

        if isinstance(statement, RepeatStatement):
            loop_start = len(self.instructions)

            self.compile_expression(statement.condition)

            exit_jump = self.emit(
                "JUMP_IF_FALSE",
                node=statement
            )

            self.compile_block(statement.body)

            self.emit("JUMP", loop_start, statement)

            self.patch(
                exit_jump,
                len(self.instructions)
            )
            return

        if isinstance(statement, TaskStatement):
            function_compiler = Compiler()

            function_compiler.compile_block(statement.body)

            if (
                not function_compiler.instructions
                or function_compiler.instructions[-1].opcode != "RETURN"
            ):
                function_compiler.emit("LOAD_NULL", node=statement)
                function_compiler.emit("RETURN", node=statement)

            function_code = function_compiler.instructions

            self.emit(
                "DEFINE_FUNCTION",
                (
                    statement.name,
                    statement.parameters,
                    function_code,
                ),
                statement,
            )
            return

        if isinstance(statement, GiveStatement):
            if statement.expression is None:
                self.emit("LOAD_NULL", node=statement)
            else:
                self.compile_expression(statement.expression)

            self.emit("RETURN", node=statement)
            return

        if isinstance(statement, Block):
            self.compile_block(statement)
            return

        raise CompilerError(
            f"Unsupported statement: {type(statement).__name__}"
        )

    def compile_expression(self, expression):

        if isinstance(expression, NumberLiteral):
            self.emit("LOAD_CONST", expression.value, expression)
            return

        if isinstance(expression, StringLiteral):
            self.emit("LOAD_CONST", expression.value, expression)
            return

        if isinstance(expression, BooleanLiteral):
            self.emit("LOAD_CONST", expression.value, expression)
            return

        if isinstance(expression, NullLiteral):
            self.emit("LOAD_NULL", node=expression)
            return

        if isinstance(expression, Identifier):
            self.emit("LOAD_NAME", expression.name, expression)
            return

        if isinstance(expression, UnaryExpression):
            self.compile_expression(expression.operand)
            self.emit("UNARY", expression.operator, expression)
            return

        if isinstance(expression, BinaryExpression):
            self.compile_expression(expression.left)
            self.compile_expression(expression.right)
            self.emit("BINARY", expression.operator, expression)
            return

        if isinstance(expression, CallExpression):
            for argument in expression.arguments:
                self.compile_expression(argument)

            self.emit(
                "CALL",
                (expression.name, len(expression.arguments)),
                expression,
            )
            return

        raise CompilerError(
            f"Unsupported expression: {type(expression).__name__}"
        )