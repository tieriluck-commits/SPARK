
from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    KEYWORD = auto()
    IDENTIFIER = auto()
    NUMBER = auto()
    STRING = auto()
    OPERATOR = auto()
    PUNCTUATION = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: object
    line: int
    column: int

    def __repr__(self):
        return (
            f"Token({self.type.name}, "
            f"{self.value!r}, "
            f"line={self.line}, column={self.column})"
        )


class LexerError(Exception):
    pass


class Lexer:
    KEYWORDS = {
        "spark",
        "create",
        "change",
        "show",
        "when",
        "otherwise",
        "task",
        "give",
        "repeat",
        "true",
        "false",
        "null",
    }

    TWO_CHAR_OPERATORS = {
        "==", "!=", ">=", "<=", "&&", "||"
    }

    SINGLE_CHAR_OPERATORS = {
        "+", "-", "*", "/", "%", "=", ">", "<", "!"
    }

    PUNCTUATION = {
        "(", ")", "{", "}", "[", "]", ",", ":"
    }

    def __init__(self, source):
        self.source = source
        self.position = 0
        self.line = 1
        self.column = 1

    def current(self):
        if self.position >= len(self.source):
            return None
        return self.source[self.position]

    def peek(self, offset=1):
        index = self.position + offset
        if index >= len(self.source):
            return None
        return self.source[index]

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

    def skip_whitespace(self):
        while self.current() is not None:
            if self.current().isspace():
                self.advance()
            elif self.current() == "/" and self.peek() == "/":
                while self.current() is not None:
                    if self.advance() == "\n":
                        break
            else:
                break

    def read_number(self):
        start_line = self.line
        start_column = self.column
        number = ""

        while self.current() is not None and self.current().isdigit():
            number += self.advance()

        if self.current() == "." and self.peek() is not None and self.peek().isdigit():
            number += self.advance()

            while self.current() is not None and self.current().isdigit():
                number += self.advance()

            value = float(number)
        else:
            value = int(number)

        return Token(
            TokenType.NUMBER,
            value,
            start_line,
            start_column
        )

    def read_string(self):
        start_line = self.line
        start_column = self.column
        quote = self.advance()
        value = ""

        while self.current() is not None:
            char = self.advance()

            if char == quote:
                return Token(
                    TokenType.STRING,
                    value,
                    start_line,
                    start_column
                )

            if char == "\\":
                escaped = self.current()

                if escaped is None:
                    break

                self.advance()

                escapes = {
                    "n": "\n",
                    "t": "\t",
                    "r": "\r",
                    "\\": "\\",
                    '"': '"',
                    "'": "'",
                }

                value += escapes.get(escaped, escaped)
            else:
                value += char

        raise LexerError(
            f"Unterminated string at line {start_line}, "
            f"column {start_column}"
        )

    def read_identifier(self):
        start_line = self.line
        start_column = self.column
        identifier = ""

        while self.current() is not None:
            char = self.current()

            if char.isalnum() or char == "_":
                identifier += self.advance()
            else:
                break

        token_type = (
            TokenType.KEYWORD
            if identifier in self.KEYWORDS
            else TokenType.IDENTIFIER
        )

        return Token(
            token_type,
            identifier,
            start_line,
            start_column
        )

    def read_operator(self):
        start_line = self.line
        start_column = self.column

        pair = (self.current() or "") + (self.peek() or "")

        if pair in self.TWO_CHAR_OPERATORS:
            self.advance()
            self.advance()
            operator = pair
        else:
            operator = self.advance()

        return Token(
            TokenType.OPERATOR,
            operator,
            start_line,
            start_column
        )

    def tokenize(self):
        tokens = []

        while self.current() is not None:
            self.skip_whitespace()

            char = self.current()

            if char is None:
                break

            if char.isdigit():
                tokens.append(self.read_number())

            elif char.isalpha() or char == "_":
                tokens.append(self.read_identifier())

            elif char in ('"', "'"):
                tokens.append(self.read_string())

            elif char in self.SINGLE_CHAR_OPERATORS:
                tokens.append(self.read_operator())

            elif char in self.PUNCTUATION:
                tokens.append(
                    Token(
                        TokenType.PUNCTUATION,
                        self.advance(),
                        self.line,
                        self.column - 1
                    )
                )

            else:
                raise LexerError(
                    f"Unexpected character {char!r} "
                    f"at line {self.line}, column {self.column}"
                )

        tokens.append(
            Token(
                TokenType.EOF,
                None,
                self.line,
                self.column
            )
        )

        return tokens
