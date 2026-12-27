
import sys
import re
from pathlib import Path

from src.lexer import LexerError
from src.parser import Parser, ParserError
from src.compiler import Compiler, CompilerError
from src.vm import VirtualMachine, VMError


VERSION = "0.4.0"


def print_version():
    print(f"SPARK {VERSION}")


def print_help():
    print(f"""SPARK {VERSION}

Usage:
    spark <file.spark>

Commands:
    --version, -v    Display SPARK version
    --help, -h       Display this help message

Example:
    spark examples/hello.spark
""")


def print_error(category, message, file_path, line=None, column=None):
    print(f"SPARK Error [{category}]", file=sys.stderr)
    print(f"File: {file_path}", file=sys.stderr)

    if line is not None and column is not None:
        print(f"Line: {line}, Column: {column}", file=sys.stderr)

    print(file=sys.stderr)
    print(message, file=sys.stderr)


def extract_location(message):
    match = re.search(
        r"\s+at line (\d+), column (\d+)\s*$",
        message
    )

    if match is None:
        return message, None, None

    clean_message = message[:match.start()]
    line = int(match.group(1))
    column = int(match.group(2))

    return clean_message, line, column


def run_file(file_path):
    path = Path(file_path)

    try:
        if not path.exists():
            print_error(
                "File",
                "File not found.",
                path
            )
            return 1

        if not path.is_file():
            print_error(
                "File",
                "Path is not a file.",
                path
            )
            return 1

    except OSError as error:
        print_error(
            "File",
            f"Unable to access path: {error}",
            path
        )
        return 1

    if path.suffix.lower() != ".spark":
        print_error(
            "File",
            "File must have a .spark extension.",
            path
        )
        return 1

    try:
        source = path.read_text(encoding="utf-8-sig")

    except UnicodeDecodeError:
        print_error(
            "File",
            "Unable to decode file. UTF-8 encoding is required.",
            path
        )
        return 1

    except OSError as error:
        print_error(
            "File",
            f"Unable to read file: {error}",
            path
        )
        return 1

    try:
        program = Parser.from_source(source).parse()

    except LexerError as error:
        message, line, column = extract_location(str(error))

        print_error(
            "Lexical",
            message,
            path,
            line,
            column
        )
        return 1

    except ParserError as error:
        message, line, column = extract_location(str(error))

        print_error(
            "Syntax",
            message,
            path,
            line,
            column
        )
        return 1

    try:
        instructions = Compiler().compile(program)

    except CompilerError as error:
        print_error(
            "Compilation",
            str(error),
            path
        )
        return 1

    try:
        vm = VirtualMachine()
        vm.run(instructions)

    except VMError as error:
        print_error(
            "Runtime",
            str(error),
            path,
            getattr(error, "line", None),
            getattr(error, "column", None)
        )
        return 1

    except Exception as error:
        print_error(
            "Internal",
            str(error),
            path
        )
        return 1

    return 0


def main():
    arguments = sys.argv[1:]

    if not arguments:
        print_help()
        return 1

    if len(arguments) == 1:
        command = arguments[0]

        if command in ("--version", "-v"):
            print_version()
            return 0

        if command in ("--help", "-h"):
            print_help()
            return 0

    if len(arguments) != 1:
        print_error(
            "Arguments",
            "Invalid number of arguments. Use --help for usage.",
            "spark"
        )
        return 1

    if arguments[0].startswith("-"):
        print_error(
            "Command",
            f"Unknown command: {arguments[0]}",
            "spark"
        )
        return 1

    return run_file(arguments[0])


if __name__ == "__main__":
    sys.exit(main())
