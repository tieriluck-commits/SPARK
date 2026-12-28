import builtins
import ctypes
import re
import sys
import webbrowser
from pathlib import Path

import webview

from src.lexer import LexerError
from src.parser import Parser, ParserError
from src.compiler import Compiler, CompilerError
from src.vm import VirtualMachine, VMError

from ui.parser.parser import Parser as UIParser
from ui.parser.parser import ParserError as UIParserError
from ui.parser.lexer import LexerError as UILexerError
from ui.renderer.renderer import UIRenderer, UIRendererError


VERSION = "0.4.2"

ROOT = Path(__file__).resolve().parent
STUDIO_HTML = ROOT / "studio-editor" / "dist" / "index.html"
ICON_PATH = ROOT / "spark.ico"

SUPPORTED_EXTENSIONS = {
    ".spark",
    ".sui",
    ".css"
}

LINK_PREFIX = "open:"

_original_print = builtins.print


def link_print(*args, **kwargs):
    """Se SPARK mostra 'open:https://...', apre il link nel browser."""
    if args and str(args[0]).startswith(LINK_PREFIX + "https://"):
        url = str(args[0])[len(LINK_PREFIX):].strip()
        _original_print("Apro il link:", url)
        webbrowser.open(url)
        return

    _original_print(*args, **kwargs)


builtins.print = link_print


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

    @staticmethod
    def normalize_extension(value, default=".spark"):
        if not isinstance(value, str) or not value.strip():
            value = default

        extension = value.strip().lower()

        if not extension.startswith("."):
            extension = "." + extension

        if extension not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file extension: {extension}"
            )

        return extension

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

    def run_application(
        self,
        spark_source,
        sui_source,
        css_source=""
    ):
        if not isinstance(spark_source, str):
            return self.application_error(
                "Input",
                "Invalid SPARK source."
            )

        if not isinstance(sui_source, str):
            return self.application_error(
                "Input",
                "Invalid SUI source."
            )

        if not isinstance(css_source, str):
            return self.application_error(
                "Input",
                "Invalid CSS source."
            )

        if not spark_source.strip():
            return self.application_error(
                "Input",
                "The SPARK file is empty."
            )
 
        if not sui_source.strip():
            result = self.run_code(spark_source)

            if not result["success"]:
                result["category"] = "SPARK " + result["category"]

            return result

        try:
            spark_program = Parser.from_source(
                spark_source
            ).parse()

            instructions = Compiler().compile(
                spark_program
            )

            vm = VirtualMachine()
            vm.run(instructions)

            ui_program = UIParser.from_source(
                sui_source
            ).parse()

            renderer = UIRenderer()

            old_windows = list(webview.windows)

            renderer.open(
                ui_program,
                vm,
                css_source=css_source,
                start=False
            )

            # Mette spark.ico sulla finestra appena aperta
            for window in list(webview.windows):
                if window not in old_windows:
                    if window.events.shown.wait(10):
                        set_window_icon(window)

            return {
                "success": True,
                "output": self.format_output(vm.output),
                "message": "Application launched successfully."
            }

        except LexerError as error:
            return self.format_error("SPARK Lexical", error)

        except ParserError as error:
            return self.format_error("SPARK Syntax", error)

        except CompilerError as error:
            return self.format_error("SPARK Compilation", error)

        except VMError as error:
            return self.format_error("SPARK Runtime", error)

        except UILexerError as error:
            return self.format_error("SUI Lexical", error)

        except UIParserError as error:
            return self.format_error("SUI Syntax", error)

        except UIRendererError as error:
            return self.application_error(
                "UI Rendering",
                str(error)
            )

        except Exception as error:
            return self.application_error(
                "Application",
                str(error)
            )

    def application_error(self, category, message):
        return {
            "success": False,
            "category": category,
            "error": message,
            "output": ""
        }

    def format_output(self, values):
        return "\n".join(str(value) for value in values)

    def format_error(self, category, error):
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

    def open_file(self, file_type=None):
        try:
            if file_type is None:
                file_types = (
                    "SPARK files (*.spark)",
                    "SUI files (*.sui)",
                    "CSS files (*.css)",
                    "All files (*.*)"
                )
            else:
                extension = self.normalize_extension(file_type)

                descriptions = {
                    ".spark": "SPARK files (*.spark)",
                    ".sui": "SUI files (*.sui)",
                    ".css": "CSS files (*.css)"
                }

                file_types = (
                    descriptions[extension],
                    "All files (*.*)"
                )

            result = self._window.create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=file_types
            )

            path = self.normalize_path(result)

            if path is None:
                return {"cancelled": True}

            if not path.is_file():
                return {
                    "success": False,
                    "error": "Selected file does not exist."
                }

            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                return {
                    "success": False,
                    "error": "Unsupported file type."
                }

            return {
                "success": True,
                "path": str(path),
                "name": path.name,
                "extension": path.suffix.lower(),
                "content": path.read_text(encoding="utf-8-sig")
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }

    def save_file(
        self,
        source,
        current_path=None,
        save_as=False,
        file_type=None
    ):
        try:
            if not isinstance(source, str):
                raise ValueError("Invalid source code.")

            current = self.normalize_path(current_path)

            if file_type is None and current is not None:
                extension = current.suffix.lower()
            else:
                extension = self.normalize_extension(file_type)

            if extension not in SUPPORTED_EXTENSIONS:
                raise ValueError("Unsupported file extension.")

            path = None

            if (
                current is not None
                and not save_as
                and current.is_file()
            ):
                path = current

            if path is None:
                descriptions = {
                    ".spark": "SPARK files (*.spark)",
                    ".sui": "SUI files (*.sui)",
                    ".css": "CSS files (*.css)"
                }

                result = self._window.create_file_dialog(
                    webview.FileDialog.SAVE,
                    save_filename=f"untitled{extension}",
                    file_types=(descriptions[extension],)
                )

                path = self.normalize_path(result)

                if path is None:
                    return {"cancelled": True}

            if path.suffix.lower() != extension:
                path = path.with_suffix(extension)

            path.write_text(source, encoding="utf-8")

            return {
                "success": True,
                "path": str(path),
                "name": path.name,
                "extension": extension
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
        from System import Action ## type: ignore
        from System.Drawing import Icon ## type: ignore

        def apply():
            window.native.Icon = Icon(str(ICON_PATH))

        # La finestra va modificata dal thread dell'interfaccia
        if window.native.InvokeRequired:
            window.native.Invoke(Action(apply))
        else:
            apply()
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