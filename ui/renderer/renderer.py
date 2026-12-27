
from pathlib import Path

import webview

from ui.runtime.ui_runtime import UIRuntime
from ui.runtime.ui_bridge import UIBridge


class UIRendererError(Exception):
    pass


class UIRenderer:

    def __init__(self):
        self.runtime = UIRuntime()

    def open(self, program, vm, css_path="style.css"):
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
            not isinstance(width, int)
            or not isinstance(height, int)
            or width < 200
            or height < 150
        ):
            raise UIRendererError(
                "Window dimensions must be valid integers"
            )

        css_file = Path(css_path).resolve()

        if not css_file.is_file():
            raise UIRendererError(
                f"CSS file not found: {css_file}"
            )

        html = self.runtime.render(
            program,
            css_path=css_file.as_uri()
        )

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

        webview.create_window(
            title=title,
            html=html,
            width=width,
            height=height,
            js_api=bridge
        )

        webview.start()
