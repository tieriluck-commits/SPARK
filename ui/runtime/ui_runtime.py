
from html import escape
from pathlib import Path

from ui.parser.parser import UIProgram, UIElement


class UIRuntimeError(Exception):
    pass


class UIRuntime:

    def render(self, program, css_path="style.css"):
        if not isinstance(program, UIProgram):
            raise UIRuntimeError("Invalid UI program")

        elements = [
            self.render_element(element)
            for element in program.elements
        ]

        css_link = ""

        if css_path:
            css_link = (
                f'<link rel="stylesheet" '
                f'href="{escape(str(css_path), quote=True)}">'
            )

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{css_link}
<title>SPARK Application</title>
</head>
<body>
{''.join(elements)}
</body>
</html>"""

    def get_properties(self, element):
        return {
            prop.name: prop.value
            for prop in element.properties
        }

    def css_size(self, value, property_name):
        if isinstance(value, bool):
            raise UIRuntimeError(
                f"{property_name} must be a valid size"
            )

        if isinstance(value, (int, float)):
            if value < 0:
                raise UIRuntimeError(
                    f"{property_name} cannot be negative"
                )

            return f"{value}px"

        if isinstance(value, str):
            return value

        raise UIRuntimeError(
            f"{property_name} must be a valid size"
        )

    def build_style(self, properties, rules):
        styles = []

        for property_name, css_name, value_type in rules:
            if property_name not in properties:
                continue

            value = properties[property_name]

            if value_type == "size":
                value = self.css_size(value, property_name)

            elif value_type == "text":
                if not isinstance(value, str):
                    raise UIRuntimeError(
                        f"{property_name} must be a string"
                    )

            styles.append(f"{css_name}: {value}")

        if not styles:
            return ""

        return (
            ' style="'
            + escape("; ".join(styles), quote=True)
            + '"'
        )

    def get_disabled(self, properties):
        value = properties.get("disabled", False)

        if not isinstance(value, bool):
            raise UIRuntimeError(
                "disabled must be a boolean"
            )

        return " disabled" if value else ""

    def render_element(self, element):
        if not isinstance(element, UIElement):
            raise UIRuntimeError("Invalid UI element")

        component = element.component
        properties = self.get_properties(element)

        element_id = ""

        if element.name:
            element_id = (
                f' id="{escape(element.name, quote=True)}"'
            )

        children = "".join(
            self.render_element(child)
            for child in element.children
        )

        if component == "window":
            title = properties.get(
                "title",
                "SPARK Application"
            )

            return (
                f'<main class="spark-window"{element_id} '
                f'data-title="{escape(str(title), quote=True)}">'
                f'{children}</main>'
            )

        if component == "container":
            direction = properties.get("direction", "vertical")
            align = properties.get("align", "center")
            justify = properties.get("justify", "center")
            gap = properties.get("gap", 0)

            directions = {
                "vertical": "column",
                "horizontal": "row"
            }

            alignments = {
                "start": "flex-start",
                "center": "center",
                "end": "flex-end",
                "stretch": "stretch"
            }

            justifications = {
                "start": "flex-start",
                "center": "center",
                "end": "flex-end",
                "between": "space-between"
            }

            if direction not in directions:
                raise UIRuntimeError(
                    f"Invalid container direction: {direction}"
                )

            if align not in alignments:
                raise UIRuntimeError(
                    f"Invalid container alignment: {align}"
                )

            if justify not in justifications:
                raise UIRuntimeError(
                    f"Invalid container justification: {justify}"
                )

            if (
                isinstance(gap, bool)
                or not isinstance(gap, (int, float))
                or gap < 0
            ):
                raise UIRuntimeError(
                    "Container gap must be a non-negative number"
                )

            styles = [
                f"flex-direction: {directions[direction]}",
                f"align-items: {alignments[align]}",
                f"justify-content: {justifications[justify]}",
                f"gap: {gap}px"
            ]

            for name in ("width", "height", "padding"):
                if name in properties:
                    styles.append(
                        f"{name}: {self.css_size(properties[name], name)}"
                    )

            style = escape("; ".join(styles), quote=True)

            return (
                f'<div class="spark-container"{element_id} '
                f'style="{style}">'
                f'{children}</div>'
            )

        if component == "text":
            content = escape(
                str(properties.get("content", ""))
            )

            style = self.build_style(
                properties,
                [
                    ("font_size", "font-size", "size"),
                    ("color", "color", "text"),
                    ("align", "text-align", "text"),
                    ("weight", "font-weight", "text")
                ]
            )

            return (
                f'<p class="spark-text"{element_id}{style}>'
                f'{content}</p>'
            )

        if component == "button":
            content = escape(
                str(properties.get("content", "Button"))
            )

            action = properties.get("action", "")

            style = self.build_style(
                properties,
                [
                    ("width", "width", "size"),
                    ("height", "height", "size"),
                    ("padding", "padding", "size"),
                    ("background", "background", "text"),
                    ("color", "color", "text"),
                    ("radius", "border-radius", "size"),
                    ("font_size", "font-size", "size")
                ]
            )

            disabled = self.get_disabled(properties)

            return (
                f'<button class="spark-button"{element_id} '
                f'data-action="{escape(str(action), quote=True)}"'
                f'{style}{disabled}>'
                f'{content}</button>'
            )

        if component == "input":
            input_type = properties.get("type", "text")
            placeholder = properties.get("placeholder", "")
            value = properties.get("value", "")
            binding = properties.get("bind")

            binding_attribute = ""

            if binding is not None:
                if not isinstance(binding, str) or not binding.strip():
                    raise UIRuntimeError(
                        "Input bind must be a valid variable name"
                    )

                binding_attribute = (
                    f' data-bind="{escape(binding, quote=True)}"'
                )

            style = self.build_style(
                properties,
                [
                    ("width", "width", "size"),
                    ("height", "height", "size"),
                    ("padding", "padding", "size"),
                    ("background", "background", "text"),
                    ("color", "color", "text"),
                    ("radius", "border-radius", "size")
                ]
            )

            disabled = self.get_disabled(properties)

            return (
                f'<input class="spark-input"{element_id} '
                f'type="{escape(str(input_type), quote=True)}" '
                f'placeholder="{escape(str(placeholder), quote=True)}" '
                f'value="{escape(str(value), quote=True)}"'
                f'{binding_attribute}'
                f'{style}{disabled}>'
            )

        if component == "image":
            source = properties.get("source", "")
            alt = properties.get("alt", "")

            style = self.build_style(
                properties,
                [
                    ("width", "width", "size"),
                    ("height", "height", "size"),
                    ("fit", "object-fit", "text")
                ]
            )

            return (
                f'<img class="spark-image"{element_id} '
                f'src="{escape(str(source), quote=True)}" '
                f'alt="{escape(str(alt), quote=True)}"'
                f'{style}>'
            )

        raise UIRuntimeError(
            f"Unsupported UI component: {component}"
        )

    def render_to_file(self, program, output_path, css_path="style.css"):
        html_content = self.render(program, css_path)

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html_content, encoding="utf-8")

        return path
