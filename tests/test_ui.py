
import unittest

from ui.parser.lexer import Lexer, TokenType
from ui.parser.parser import Parser, ParserError
from ui.runtime.ui_runtime import UIRuntime


class UITests(unittest.TestCase):

    def test_lexer_identifiers(self):
        tokens = Lexer("window Main").tokenize()

        self.assertEqual(tokens[0].value, "window")
        self.assertEqual(tokens[1].value, "Main")

    def test_lexer_strings(self):
        tokens = Lexer('"Hello SPARK"').tokenize()

        self.assertEqual(tokens[0].type, TokenType.STRING)
        self.assertEqual(tokens[0].value, "Hello SPARK")

    def test_parser_window(self):
        program = Parser.from_source("""
            window Main {
                title: "My Application"
                width: 900
                height: 600
            }
        """).parse()

        self.assertEqual(len(program.elements), 1)
        self.assertEqual(program.elements[0].component, "window")
        self.assertEqual(program.elements[0].name, "Main")

    def test_parser_children(self):
        program = Parser.from_source("""
            window Main {
                text Greeting {
                    content: "Hello SPARK!"
                }
            }
        """).parse()

        window = program.elements[0]

        self.assertEqual(len(window.children), 1)
        self.assertEqual(window.children[0].component, "text")

    def test_parser_invalid_component(self):
        with self.assertRaises(ParserError):
            Parser.from_source("""
                unknown Main {
                }
            """).parse()

    def test_runtime_render(self):
        program = Parser.from_source("""
            window Main {
                title: "My Application"

                text Greeting {
                    content: "Hello SPARK!"
                }

                button Start {
                    content: "Get Started"
                    action: startApp
                }
            }
        """).parse()

        html = UIRuntime().render(program)

        self.assertIn("My Application", html)
        self.assertIn("Hello SPARK!", html)
        self.assertIn("Get Started", html)
        self.assertIn('data-action="startApp"', html)

    def test_runtime_escapes_html(self):
        program = Parser.from_source("""
            window Main {
                text Greeting {
                    content: "<script>"
                }
            }
        """).parse()

        html = UIRuntime().render(program)

        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)


if __name__ == "__main__":
    unittest.main()
