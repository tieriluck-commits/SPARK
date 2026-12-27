
from pathlib import Path

from src.parser import Parser as SparkParser
from src.compiler import Compiler
from src.vm import VirtualMachine

from ui.parser.parser import Parser as UIParser
from ui.renderer.renderer import UIRenderer


ROOT = Path(__file__).parent
EXAMPLES = ROOT / "examples"

SPARK_FILE = EXAMPLES / "app.spark"
UI_FILE = EXAMPLES / "app.sui"
CSS_FILE = EXAMPLES / "style.css"


def main():
    spark_source = SPARK_FILE.read_text(encoding="utf-8")
    spark_program = SparkParser.from_source(spark_source).parse()

    instructions = Compiler().compile(spark_program)

    vm = VirtualMachine()
    vm.run(instructions)

    ui_source = UI_FILE.read_text(encoding="utf-8")
    ui_program = UIParser.from_source(ui_source).parse()

    renderer = UIRenderer()
    renderer.open(
        ui_program,
        vm,
        css_path=str(CSS_FILE)
    )


if __name__ == "__main__":
    main()
