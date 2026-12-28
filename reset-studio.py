import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="theme-color" content="#181818">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Martian+Mono:wght@100..800&family=Gantari:wght@400..800&display=swap">
    <title>SPARK Studio</title>
</head>
<body>
    <div id="app">
        <header class="topbar">
            <div class="brand">
                <img src="data:image/png;base64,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" alt="SPARK" width="22" height="22">
                <span class="brand-name">SPARK Studio</span>
            </div>

            <nav class="filemenu" aria-label="File">
                <button id="newButton">New</button>
                <button id="openButton">Open</button>
                <button id="saveButton">Save</button>
                <button id="saveAsButton">Save As</button>
            </nav>

            <button id="runButton" class="run">▶ Run</button>
        </header>

        <div class="layout">
            <aside class="rail" aria-label="Resources">
                <a href="https://learnspark-language.pages.dev/" target="_blank" rel="noopener noreferrer" data-tip="Documentation" aria-label="Documentation">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6c-2-1.5-5-2-9-1.5v14c4-.5 7 0 9 1.5 2-1.5 5-2 9-1.5v-14c-4-.5-7 0-9 1.5zm0 0v14"/></svg>
                </a>
                <a href="https://marketplace.visualstudio.com/items?itemName=spark-language.spark-language-support" target="_blank" rel="noopener noreferrer" data-tip="VS Code extension" aria-label="VS Code extension">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h6v6H4zM4 13h6v6H4zM10 13h6v6h-6zM14 4h6v6h-6z"/></svg>
                </a>
            </aside>

            <main class="workspace">
                <section class="editor-panel">
                    <div class="panel-header">
                        <div class="tab"><span id="fileName">untitled.spark</span></div>
                        <span id="fileStatus">Ready</span>
                    </div>
                    <div id="editor"></div>
                </section>

                <section class="output-panel">
                    <div class="output-header">
                        <span>Output</span>
                        <button id="clearButton">Clear</button>
                    </div>
                    <pre id="output">Program output will appear here.</pre>
                </section>
            </main>
        </div>

        <footer class="statusbar">
            <span id="statusText">SPARK Studio ready</span>
            <span>SPARK 0.4.2</span>
        </footer>
    </div>

    <script type="module" src="/src/main.js"></script>
</body>
</html>
'''

CSS = r'''* { box-sizing: border-box; }

:root {
    --editor: #1e1e1e;
    --chrome: #181818;
    --line: #2b2b2b;
    --hover: #2a2a2a;
    --text: #d4d4d4;
    --muted: #858585;
    --flame: #f59e0b;
    font-family: "Gantari", "Segoe UI", sans-serif;
    font-size: 13px;
    color: var(--text);
    background: var(--chrome);
    color-scheme: dark;
}

html, body, #app { width: 100%; height: 100%; margin: 0; overflow: hidden; }
#app { display: flex; flex-direction: column; }

button { border: 0; padding: 0; background: none; color: inherit; font: inherit; cursor: pointer; }
button:focus-visible, a:focus-visible { outline: 1px solid var(--flame); outline-offset: -1px; }

/* barra in alto */
.topbar {
    height: 40px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    padding: 0 10px 0 13px;
    border-bottom: 1px solid var(--line);
}
.brand { display: flex; align-items: center; gap: 9px; margin-right: 22px; }
.brand img { display: block; }
.brand-name { font-size: 14px; font-weight: 700; }

.filemenu { display: flex; gap: 2px; }
.filemenu button { height: 28px; padding: 0 10px; border-radius: 4px; }
.filemenu button:hover { background: var(--hover); color: #fff; }

.run { margin-left: auto; height: 28px; padding: 0 12px; border-radius: 4px; color: #89d185; font-weight: 700; }
.run:hover { background: var(--hover); }
.run:active, .filemenu button:active { background: #333; }

/* barra laterale stretta */
.layout { flex: 1; min-height: 0; display: flex; }
.rail {
    width: 46px;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    border-right: 1px solid var(--line);
    padding-top: 4px;
}
.rail a { position: relative; height: 44px; display: grid; place-items: center; color: var(--muted); }
.rail a:hover { color: #fff; }
.rail svg { width: 21px; height: 21px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linejoin: round; }
.rail a::after {
    content: attr(data-tip);
    position: absolute;
    left: 44px;
    z-index: 50;
    padding: 4px 8px;
    border: 1px solid #454545;
    border-radius: 3px;
    background: #252526;
    color: var(--text);
    font-size: 12px;
    white-space: nowrap;
    pointer-events: none;
    opacity: 0;
}
.rail a:hover::after, .rail a:focus-visible::after { opacity: 1; transition: opacity .1s .3s; }

/* editor e output, a filo */
.workspace { flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column; }
.editor-panel { flex: 1; min-height: 0; display: flex; flex-direction: column; background: var(--editor); }

.panel-header {
    height: 34px;
    flex-shrink: 0;
    display: flex;
    justify-content: space-between;
    align-items: stretch;
    background: var(--chrome);
}
.tab {
    display: flex;
    align-items: center;
    min-width: 150px;
    padding: 0 16px;
    border-top: 1px solid var(--flame);
    border-right: 1px solid var(--line);
    background: var(--editor);
    color: #fff;
}
#fileStatus { align-self: center; padding-right: 14px; color: var(--muted); font-size: 12px; }
#editor { flex: 1; min-height: 0; width: 100%; }

.output-panel { height: 180px; flex-shrink: 0; display: flex; flex-direction: column; border-top: 1px solid var(--line); }
.output-header {
    height: 32px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 14px;
    font-weight: 600;
}
#clearButton { color: var(--muted); font-size: 12px; font-weight: 400; }
#clearButton:hover { color: #fff; }

#output {
    flex: 1;
    min-height: 0;
    overflow: auto;
    margin: 0;
    padding: 4px 14px 10px;
    font-family: "Martian Mono", Consolas, monospace;
    font-size: 12px;
    line-height: 1.7;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
#output:empty::before { content: "Program output will appear here."; color: var(--muted); }
#output.error { color: #f48771; }

.statusbar {
    height: 23px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 12px;
    border-top: 1px solid var(--line);
    color: var(--muted);
    font-size: 12px;
}

.monaco-editor,
.monaco-editor .margin,
.monaco-editor-background { background-color: var(--editor) !important; }
'''

ROOT = Path(__file__).resolve().parent
EDITOR = ROOT / "studio-editor"
BACKUP = ROOT / ("backup-ui-" + datetime.now().strftime("%Y%m%d-%H%M%S"))


def write(path, text):
    if path.is_file():
        copy = BACKUP / path.relative_to(ROOT)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, copy)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("Scritto:", path.relative_to(ROOT))


def imported_css():
    """I file CSS del progetto importati dal JavaScript."""
    found = []
    for script in sorted((EDITOR / "src").rglob("*")):
        if script.suffix not in (".js", ".ts"):
            continue
        code = script.read_text(encoding="utf-8", errors="ignore")
        if "innerHTML" in code and "topbar" in code:
            print("ATTENZIONE:", script.name, "ricrea l'interfaccia da solo: mandami quel file.")
        for name in re.findall(r"""^\s*import\s+["']([./][^"']+\.css)["']""", code, re.M):
            base = EDITOR if name.startswith("/") else script.parent
            path = (base / name.lstrip("/")).resolve()
            if "node_modules" not in path.parts and EDITOR in path.parents:
                found.append(path)
    return list(dict.fromkeys(found))


def main():
    if not (EDITOR / "package.json").is_file():
        sys.exit("Non trovo studio-editor: metti questo file accanto a studio.py.")

    html = HTML
    targets = imported_css()
    if not targets:
        targets = [EDITOR / "src" / "style.css"]
        html = html.replace("</head>", '    <link rel="stylesheet" href="/src/style.css">\n</head>')

    write(EDITOR / "index.html", html)
    # il primo CSS riceve il nuovo stile, gli altri con la vecchia UI vengono svuotati
    write(targets[0], CSS)
    for other in targets[1:]:
        if other.is_file() and ".topbar" in other.read_text(encoding="utf-8", errors="ignore"):
            write(other, "")

    print("\nBuild in corso...")
    if subprocess.run("npm run build", cwd=EDITOR, shell=True).returncode != 0:
        sys.exit("La build è fallita: mandami l'errore qui sopra.")

    built = EDITOR / "dist" / "index.html"
    if built.is_file() and 'class="rail"' in built.read_text(encoding="utf-8"):
        print("\nFATTO. Ora lancia: python studio.py")
    else:
        print("\nLa build non contiene la nuova UI: mandami vite.config.js e main.js.")


if __name__ == "__main__":
    main()