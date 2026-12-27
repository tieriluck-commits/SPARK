
from dataclasses import dataclass, field

from ui.parser.lexer import Lexer, LexerError, TokenType


class ParserError(Exception):
    pass


@dataclass
class UIProperty:
    name: str
    value: object


@dataclass
class UIElement:
    component: str
    name: str | None
    properties: list = field(default_factory=list)
    children: list = field(default_factory=list)


@dataclass
class UIProgram:
    elements: list = field(default_factory=list)


class Parser:

    COMPONENTS = {
        "window",
        "text",
        "button",
        "image",
        "input",
        "container",
    }

    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    @classmethod
    def from_source(cls, source):
        tokens = Lexer(source).tokenize()
        return cls(tokens)

    def current(self):
        return self.tokens[self.position]

    def advance(self):
        token = self.current()

        if token.type != TokenType.EOF:
            self.position += 1

        return token

    def expect(self, value):
        token = self.current()

        if token.value != value:
            self.error(f"Expected '{value}', got '{token.value}'")

        return self.advance()

    def expect_type(self, token_type):
        token = self.current()

        if token.type != token_type:
            self.error(f"Unexpected token '{token.value}'")

        return self.advance()

    def error(self, message):
        token = self.current()

        raise ParserError(
            f"{message} at line {token.line}, column {token.column}"
        )

    def parse(self):
        program = UIProgram()

        while self.current().type != TokenType.EOF:
            program.elements.append(self.parse_element())

        return program

    def parse_element(self):
        component_token = self.expect_type(TokenType.IDENTIFIER)
        component = component_token.value

        if component not in self.COMPONENTS:
            self.error(f"Unknown UI component: {component}")

        name = None

        if self.current().type == TokenType.IDENTIFIER:
            name = self.advance().value

        self.expect("{")

        element = UIElement(
            component=component,
            name=name
        )

        while self.current().value != "}":
            if self.current().type == TokenType.EOF:
                self.error("Expected '}' before end of file")

            if self.current().type != TokenType.IDENTIFIER:
                self.error("Expected a property or UI component")

            next_token = self.tokens[self.position + 1]

            if next_token.value == ":":
                element.properties.append(self.parse_property())
            else:
                element.children.append(self.parse_element())

        self.expect("}")

        return element

    def parse_property(self):
        name = self.expect_type(TokenType.IDENTIFIER).value

        self.expect(":")

        value_token = self.current()

        if value_token.type == TokenType.STRING:
            value = self.advance().value

        elif value_token.type == TokenType.NUMBER:
            raw_value = self.advance().value

            if "." in raw_value:
                value = float(raw_value)
            else:
                value = int(raw_value)

        elif value_token.type == TokenType.IDENTIFIER:
            raw_value = self.advance().value

            if raw_value == "true":
                value = True
            elif raw_value == "false":
                value = False
            elif raw_value == "null":
                value = None
            else:
                value = raw_value

        else:
            self.error("Invalid property value")

        return UIProperty(name, value)
