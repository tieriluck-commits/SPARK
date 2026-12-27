
import unittest

from src.lexer import Lexer, TokenType


class LexerTests(unittest.TestCase):

    def test_keywords(self):
        tokens = Lexer("spark create show").tokenize()

        self.assertEqual(tokens[0].type, TokenType.KEYWORD)
        self.assertEqual(tokens[1].type, TokenType.KEYWORD)
        self.assertEqual(tokens[2].type, TokenType.KEYWORD)

    def test_numbers(self):
        tokens = Lexer("123 3.14").tokenize()

        self.assertEqual(tokens[0].value, 123)
        self.assertEqual(tokens[1].value, 3.14)

    def test_strings(self):
        tokens = Lexer('"Hello SPARK!"').tokenize()

        self.assertEqual(tokens[0].value, "Hello SPARK!")

    def test_identifiers(self):
        tokens = Lexer("player_name").tokenize()

        self.assertEqual(tokens[0].type, TokenType.IDENTIFIER)

    def test_operators(self):
        tokens = Lexer("== + >=").tokenize()

        self.assertEqual(tokens[0].value, "==")
        self.assertEqual(tokens[1].value, "+")
        self.assertEqual(tokens[2].value, ">=")


if __name__ == "__main__":
    unittest.main()
