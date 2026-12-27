
from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    IDENTIFIER = auto()
    STRING = auto()
    NUMBER = auto()
    SYMBOL = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int


class LexerError(Exception):
    pass


class Lexer:

    SYMBOLS = {
        "{",
        "}",
        ":",
        ";",
        ",",
        "#",
        ".",
        "(",
        ")",
    }

    def __init__(self, source):
        self.source = source
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def current(self):
        if self.position >= len(self.source):
            return None

        return self.source[self.position]

    def advance(self):
        char = self.current()

        if char is None:
            return None

        self.position += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def tokenize(self):
        while self.current() is not None:
            char = self.current()

            if char.isspace():
                self.advance()
                continue

            if char == "/" and self.peek() == "/":
                self.skip_comment()
                continue

            if char == '"':
                self.read_string()
                continue

            if char.isdigit():
                self.read_number()
                continue

            if char.isalpha() or char == "_":
                self.read_identifier()
                continue

            if char in self.SYMBOLS:
                self.tokens.append(
                    Token(
                        TokenType.SYMBOL,
                        self.advance(),
                        self.line,
                        self.column - 1
                    )
                )
                continue

            raise LexerError(
                f"Unexpected character '{char}' "
                f"at line {self.line}, column {self.column}"
            )

        self.tokens.append(
            Token(TokenType.EOF, "", self.line, self.column)
        )

        return self.tokens

    def peek(self):
        next_position = self.position + 1

        if next_position >= len(self.source):
            return None

        return self.source[next_position]

    def skip_comment(self):
        while self.current() is not None and self.current() != "\n":
            self.advance()

    def read_string(self):
        line = self.line
        column = self.column

        self.advance()
        value = ""

        while self.current() is not None:
            char = self.advance()

            if char == '"':
                self.tokens.append(
                    Token(TokenType.STRING, value, line, column)
                )
                return

            if char == "\\":
                escaped = self.advance()

                if escaped is None:
                    break

                escapes = {
                    "n": "\n",
                    "t": "\t",
                    '"': '"',
                    "\\": "\\"
                }

                value += escapes.get(escaped, escaped)
                continue

            value += char

        raise LexerError(
            f"Unterminated string at line {line}, column {column}"
        )

    def read_number(self):
        line = self.line
        column = self.column
        value = ""

        while self.current() is not None and self.current().isdigit():
            value += self.advance()

        if self.current() == "." and self.peek() is not None and self.peek().isdigit():
            value += self.advance()

            while self.current() is not None and self.current().isdigit():
                value += self.advance()

        self.tokens.append(
            Token(TokenType.NUMBER, value, line, column)
        )

    def read_identifier(self):
        line = self.line
        column = self.column
        value = ""

        while self.current() is not None:
            char = self.current()

            if not (char.isalnum() or char == "_" or char == "-"):
                break

            value += self.advance()

        self.tokens.append(
            Token(TokenType.IDENTIFIER, value, line, column)
        )
