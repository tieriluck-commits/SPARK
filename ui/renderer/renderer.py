
from pathlib import Path

import webview

from ui.runtime.ui_runtime import UIRuntime, UIRuntimeError
from ui.runtime.ui_bridge import UIBridge


class UIRendererError(Exception):
    pass


class UIRenderer:

    def __init__(self):
        self.runtime = UIRuntime()

    def open(
        self,
        program,
        vm,
        css_path=None,
        css_source=None,
        start=True
    ):
        window_element = next(
            (
                element
                for element in program.elements
                if element.component == "window"
            ),
            None
        )

        if window_element is None:
            raise UIRendererError(
                "The UI program must contain a window component"
            )

        properties = {
            prop.name: prop.value
            for prop in window_element.properties
        }

        title = str(
            properties.get("title", "SPARK Application")
        )

        width = properties.get("width", 900)
        height = properties.get("height", 600)

        if (
            isinstance(width, bool)
            or isinstance(height, bool)
            or not isinstance(width, int)
            or not isinstance(height, int)
            or width < 200
            or height < 150
        ):
            raise UIRendererError(
                "Window dimensions must be valid integers"
            )

        try:
            if css_source is not None:
                if not isinstance(css_source, str):
                    raise UIRendererError(
                        "CSS source must be a string"
                    )

                html = self.runtime.render(
                    program,
                    css_path=None
                )

                if css_source.strip():
                    safe_css = css_source.replace(
                        "</style",
                        "<\\/style"
                    ).replace(
                        "</STYLE",
                        "<\\/STYLE"
                    )

                    style_tag = (
                        "<style>\n"
                        + safe_css
                        + "\n</style>"
                    )

                    html = html.replace(
                        "</head>",
                        style_tag + "\n</head>",
                        1
                    )

            else:
                resolved_css = None

                if css_path:
                    candidate = Path(css_path).resolve()

                    if not candidate.is_file():
                        raise UIRendererError(
                            f"CSS file not found: {candidate}"
                        )

                    resolved_css = candidate.as_uri()

                html = self.runtime.render(
                    program,
                    css_path=resolved_css
                )

        except UIRuntimeError as error:
            raise UIRendererError(str(error)) from error

        bridge = UIBridge(vm)

        script = """
        <script>
        function bindSparkActions() {
            document.querySelectorAll("button[data-action]").forEach(button => {
                if (button.dataset.sparkBound) return;

                button.dataset.sparkBound = "true";

                button.addEventListener("click", async () => {
                    const action = button.dataset.action;

                    try {
                        const result = await window.pywebview.api.call_function(action);

                        if (!result.success) {
                            alert(result.error);
                        }
                    } catch (error) {
                        alert(String(error));
                    }
                });
            });

            document.querySelectorAll("input[data-bind]").forEach(input => {
                if (input.dataset.sparkBound) return;

                input.dataset.sparkBound = "true";

                input.addEventListener("input", async () => {
                    const variable = input.dataset.bind;

                    try {
                        const result = await window.pywebview.api.set_variable(
                            variable,
                            input.value
                        );

                        if (!result.success) {
                            alert(result.error);
                        }
                    } catch (error) {
                        alert(String(error));
                    }
                });
            });
        }

        window.addEventListener("pywebviewready", bindSparkActions);
        </script>
        """

        if "</body>" in html:
            html = html.replace(
                "</body>",
                script + "</body>",
                1
            )
        else:
            html += script

        window = webview.create_window(
            title=title,
            html=html,
            width=width,
            height=height,
            js_api=bridge
        )

        if start:
            webview.start()

        return window
