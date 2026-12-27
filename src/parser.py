from dataclasses import dataclass

from src.lexer import Lexer, Token, TokenType, LexerError


class ParserError(Exception):
    pass


@dataclass
class Program:
    statements: list


@dataclass
class Block:
    statements: list


@dataclass
class CreateStatement:
    name: str
    value: object


@dataclass
class ChangeStatement:
    name: str
    value: object


@dataclass
class ShowStatement:
    expression: object


@dataclass
class WhenStatement:
    condition: object
    body: Block
    otherwise: object = None


@dataclass
class TaskStatement:
    name: str
    parameters: list
    body: Block


@dataclass
class GiveStatement:
    expression: object


@dataclass
class RepeatStatement:
    condition: object
    body: Block


@dataclass
class ExpressionStatement:
    expression: object


@dataclass
class NumberLiteral:
    value: object


@dataclass
class StringLiteral:
    value: str


@dataclass
class BooleanLiteral:
    value: bool


@dataclass
class NullLiteral:
    pass


@dataclass
class Identifier:
    name: str


@dataclass
class BinaryExpression:
    left: object
    operator: str
    right: object


@dataclass
class UnaryExpression:
    operator: str
    operand: object


@dataclass
class CallExpression:
    name: str
    arguments: list


class Parser:

    PRECEDENCE = {
        "||": 1,
        "&&": 2,
        "==": 3,
        "!=": 3,
        ">": 4,
        "<": 4,
        ">=": 4,
        "<=": 4,
        "+": 5,
        "-": 5,
        "*": 6,
        "/": 6,
        "%": 6,
    }

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    @classmethod
    def from_source(cls, source):
        tokens = Lexer(source).tokenize()
        return cls(tokens)

    @staticmethod
    def locate(node, token):
        node.line = token.line
        node.column = token.column
        return node

    def current(self):
        if self.position >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[self.position]

    def peek(self, offset=1):
        index = self.position + offset

        if index >= len(self.tokens):
            return self.tokens[-1]

        return self.tokens[index]

    def advance(self):
        token = self.current()

        if token.type != TokenType.EOF:
            self.position += 1

        return token

    def check(self, value):
        return self.current().value == value

    def match(self, value):
        if self.check(value):
            return self.advance()

        return None

    def expect(self, value):
        token = self.current()

        if token.value != value:
            self.error(f"Expected {value!r}, got {token.value!r}")

        return self.advance()

    def expect_type(self, token_type):
        token = self.current()

        if token.type != token_type:
            self.error(
                f"Expected {token_type.name}, got {token.type.name}"
            )

        return self.advance()

    def error(self, message):
        token = self.current()

        raise ParserError(
            f"{message} at line {token.line}, column {token.column}"
        )

    def parse(self):
        self.expect("spark")
        self.expect("{")

        statements = self.parse_statements("}")

        self.expect("}")

        if self.current().type != TokenType.EOF:
            self.error("Unexpected content after program")

        return Program(statements)

    def parse_statements(self, terminator):
        statements = []

        while not self.check(terminator):
            if self.current().type == TokenType.EOF:
                self.error(f"Expected {terminator!r}")

            statements.append(self.parse_statement())

        return statements

    def parse_statement(self):
        start = self.current()
        value = start.value

        if value == "create":
            node = self.parse_create()
        elif value == "change":
            node = self.parse_change()
        elif value == "show":
            node = self.parse_show()
        elif value == "when":
            node = self.parse_when()
        elif value == "task":
            node = self.parse_task()
        elif value == "give":
            node = self.parse_give()
        elif value == "repeat":
            node = self.parse_repeat()
        else:
            expression = self.parse_expression()
            node = ExpressionStatement(expression)

        return self.locate(node, start)

    def parse_block(self):
        self.expect("{")

        statements = self.parse_statements("}")

        self.expect("}")

        return Block(statements)

    def parse_create(self):
        self.expect("create")

        name = self.expect_type(TokenType.IDENTIFIER).value

        self.expect("=")

        value = self.parse_expression()

        return CreateStatement(name, value)

    def parse_change(self):
        self.expect("change")

        name = self.expect_type(TokenType.IDENTIFIER).value

        self.expect("=")

        value = self.parse_expression()

        return ChangeStatement(name, value)

    def parse_show(self):
        self.expect("show")
        self.expect("(")

        expression = self.parse_expression()

        self.expect(")")

        return ShowStatement(expression)

    def parse_when(self):
        self.expect("when")

        condition = self.parse_expression()
        body = self.parse_block()

        otherwise = None

        if self.match("otherwise"):
            otherwise = self.parse_block()

        return WhenStatement(condition, body, otherwise)

    def parse_task(self):
        self.expect("task")

        name = self.expect_type(TokenType.IDENTIFIER).value

        self.expect("(")

        parameters = []

        if not self.check(")"):
            while True:
                parameter = self.expect_type(
                    TokenType.IDENTIFIER
                ).value

                parameters.append(parameter)

                if not self.match(","):
                    break

        self.expect(")")

        body = self.parse_block()

        return TaskStatement(name, parameters, body)

    def parse_give(self):
        self.expect("give")

        if self.check("}") or self.check("otherwise"):
            return GiveStatement(None)

        return GiveStatement(self.parse_expression())

    def parse_repeat(self):
        self.expect("repeat")

        condition = self.parse_expression()
        body = self.parse_block()

        return RepeatStatement(condition, body)

    def parse_expression(self, minimum_precedence=0):
        left = self.parse_unary()

        while self.current().type == TokenType.OPERATOR:
            operator_token = self.current()
            operator = operator_token.value

            precedence = self.PRECEDENCE.get(operator, -1)

            if precedence < minimum_precedence:
                break

            self.advance()

            right = self.parse_expression(precedence + 1)

            left = self.locate(
                BinaryExpression(left, operator, right),
                operator_token
            )

        return left

    def parse_unary(self):
        if self.check("-") or self.check("!"):
            operator_token = self.advance()
            operand = self.parse_unary()

            return self.locate(
                UnaryExpression(operator_token.value, operand),
                operator_token
            )

        return self.parse_primary()

    def parse_primary(self):
        token = self.current()

        if token.type == TokenType.NUMBER:
            self.advance()
            return self.locate(NumberLiteral(token.value), token)

        if token.type == TokenType.STRING:
            self.advance()
            return self.locate(StringLiteral(token.value), token)

        if token.value == "true":
            self.advance()
            return self.locate(BooleanLiteral(True), token)

        if token.value == "false":
            self.advance()
            return self.locate(BooleanLiteral(False), token)

        if token.value == "null":
            self.advance()
            return self.locate(NullLiteral(), token)

        if token.type == TokenType.IDENTIFIER:
            name = self.advance().value

            if self.match("("):
                arguments = []

                if not self.check(")"):
                    while True:
                        arguments.append(self.parse_expression())

                        if not self.match(","):
                            break

                self.expect(")")

                return self.locate(
                    CallExpression(name, arguments),
                    token
                )

            return self.locate(Identifier(name), token)

        if self.match("("):
            expression = self.parse_expression()
            self.expect(")")
            return expression

        self.error(f"Unexpected token {token.value!r}")