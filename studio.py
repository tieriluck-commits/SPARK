
import ctypes
import sys
from pathlib import Path

import webview

from src.lexer import LexerError
from src.parser import Parser, ParserError
from src.compiler import Compiler, CompilerError
from src.vm import VirtualMachine, VMError


VERSION = "0.4.0"

ROOT = Path(__file__).resolve().parent
STUDIO_HTML = ROOT / "studio-editor" / "dist" / "index.html"
ICON_PATH = ROOT / "spark.ico"


class SparkStudioAPI:

    def __init__(self):
        self._window = None

    @staticmethod
    def normalize_path(value):
        if isinstance(value, (tuple, list)):
            if not value:
                return None
            value = value[0]

        if not isinstance(value, (str, Path)):
            return None

        if not str(value).strip():
            return None

        return Path(value)

    def run_code(self, source):
        if not isinstance(source, str):
            return {
                "success": False,
                "category": "Input",
                "error": "Invalid source code.",
                "output": ""
            }

        if not source.strip():
            return {
                "success": False,
                "category": "Input",
                "error": "The editor is empty.",
                "output": ""
            }

        try:
            program = Parser.from_source(source).parse()
            instructions = Compiler().compile(program)

            vm = VirtualMachine()
            vm.run(instructions)

            return {
                "success": True,
                "output": self.format_output(vm.output),
                "message": "Program executed successfully."
            }

        except LexerError as error:
            return self.format_error("Lexical", error)

        except ParserError as error:
            return self.format_error("Syntax", error)

        except CompilerError as error:
            return self.format_error("Compilation", error)

        except VMError as error:
            return self.format_error("Runtime", error)

        except Exception as error:
            return self.format_error("Internal", error)

    def format_output(self, values):
        return "\n".join(str(value) for value in values)

    def format_error(self, category, error):
        import re

        message = str(error)

        match = re.search(
            r" at line (\d+), column (\d+)$",
            message
        )

        line = getattr(error, "line", None)
        column = getattr(error, "column", None)

        if match:
            message = message[:match.start()]
            line = int(match.group(1))
            column = int(match.group(2))

        location = ""

        if line is not None:
            location = f"Line {line}"

            if column is not None:
                location += f", Column {column}"

        return {
            "success": False,
            "category": category,
            "error": message,
            "location": location,
            "output": ""
        }

    def open_file(self):
        try:
            result = self._window.create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=(
                    "SPARK files (*.spark)",
                    "All files (*.*)"
                )
            )

            path = self.normalize_path(result)

            if path is None:
                return {"cancelled": True}

            if not path.is_file():
                return {
                    "success": False,
                    "error": "Selected file does not exist."
                }

            return {
                "success": True,
                "path": str(path),
                "name": path.name,
                "content": path.read_text(encoding="utf-8-sig")
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }

    def save_file(self, source, current_path=None, save_as=False):
        try:
            if not isinstance(source, str):
                raise ValueError("Invalid source code.")

            path = None

            if current_path and not save_as:
                candidate = self.normalize_path(current_path)

                if candidate is not None and candidate.is_file():
                    path = candidate

            if path is None:
                result = self._window.create_file_dialog(
                    webview.FileDialog.SAVE,
                    save_filename="untitled.spark",
                    file_types=("SPARK files (*.spark)",)
                )

                path = self.normalize_path(result)

                if path is None:
                    return {"cancelled": True}

            if path.suffix.lower() != ".spark":
                path = path.with_suffix(".spark")

            path.write_text(source, encoding="utf-8")

            return {
                "success": True,
                "path": str(path),
                "name": path.name
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }


def set_window_icon(window):
    if sys.platform != "win32":
        return

    if not ICON_PATH.is_file():
        print(f"Icona non trovata: {ICON_PATH}")
        return

    try:
        from System.Drawing import Icon  # type: ignore

        window.native.Icon = Icon(str(ICON_PATH))
        print("Icona SPARK impostata.")
    except Exception as error:
        print(f"Icona non impostata: {error}")


def main():
    if not STUDIO_HTML.is_file():
        raise FileNotFoundError(
            "SPARK Studio editor not found. "
            "Run 'npm run build' inside studio-editor first."
        )

    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Spark.Studio"
        )

    api = SparkStudioAPI()

    window = webview.create_window(
        title="SPARK Studio",
        url=STUDIO_HTML.as_uri(),
        width=1200,
        height=800,
        min_size=(850, 600),
        background_color="#181818",
        js_api=api
    )

    api._window = window
    window.events.before_show += lambda: set_window_icon(window)

    webview.start(debug=False)


if __name__ == "__main__":
    main()
