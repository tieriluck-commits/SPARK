import * as monaco from "monaco-editor";

import { Registry } from "vscode-textmate";
import {
    OnigScanner,
    OnigString,
    loadWASM
} from "vscode-oniguruma";

import { wireTmGrammars } from "monaco-editor-textmate";

import grammar from "../../vscode-extension/syntaxes/spark.tmLanguage.json";
import languageConfiguration from "../../vscode-extension/language-configuration.json";

import onigWasmUrl from "vscode-oniguruma/release/onig.wasm?url";

import "./style.css";


self.MonacoEnvironment = {
    getWorker() {
        return new Worker(
            new URL("./editor.worker.js", import.meta.url),
            { type: "module" }
        );
    }
};


const editorElement = document.getElementById("editor");
const outputElement = document.getElementById("output");
const fileNameElement = document.getElementById("fileName");
const fileStatusElement = document.getElementById("fileStatus");
const statusTextElement = document.getElementById("statusText");

const newButton = document.getElementById("newButton");
const openButton = document.getElementById("openButton");
const saveButton = document.getElementById("saveButton");
const runButton = document.getElementById("runButton");
const clearButton = document.getElementById("clearButton");
const saveAsButton = document.getElementById("saveAsButton");


let editor = null;
let currentPath = null;
let dirty = false;
let apiReady = false;
let dialogOpen = false;


function setStatus(message) {
    statusTextElement.textContent = message;
}


function showOutput(message, type = "") {
    outputElement.textContent =
        message || "Program output will appear here.";

    outputElement.className = type;
}


function markChanged() {
    dirty = true;
    fileStatusElement.textContent = "Modified";
}


function setFileState(name, path = null) {
    fileNameElement.textContent = name;
    currentPath = path;
    dirty = false;
    fileStatusElement.textContent = "Ready";
}


function setEditorError(result) {
    const model = editor.getModel();

    monaco.editor.setModelMarkers(model, "spark", []);

    if (!result || result.success || !result.location) {
        return;
    }

    const match = result.location.match(
        /Line\s+(\d+)(?:,\s*Column\s+(\d+))?/i
    );

    if (!match) {
        return;
    }

    const line = Number(match[1]);
    const column = Number(match[2] || 1);

    monaco.editor.setModelMarkers(model, "spark", [
        {
            severity: monaco.MarkerSeverity.Error,
            message: `${result.category || "SPARK"} Error: ${result.error}`,
            startLineNumber: line,
            endLineNumber: line,
            startColumn: column,
            endColumn: column + 1
        }
    ]);

    editor.revealLineInCenter(line);
    editor.setPosition({
        lineNumber: line,
        column
    });

    editor.focus();
}


function registerSparkLanguage() {
    monaco.languages.register({
        id: "spark"
    });

    monaco.languages.setLanguageConfiguration(
        "spark",
        {
            ...languageConfiguration,
            indentationRules: {
                increaseIndentPattern: /^\s*(spark|when|otherwise|task|repeat)\b.*\{\s*$/,
                decreaseIndentPattern: /^\s*\}/
            }
        }
    );

    monaco.editor.defineTheme("spark-dark", {
        base: "vs-dark",
        inherit: true,
        rules: [
            {
                token: "keyword.control.spark",
                foreground: "C792EA",
                fontStyle: "bold"
            },
            {
                token: "string.quoted.double.spark",
                foreground: "C3E88D"
            },
            {
                token: "constant.numeric.spark",
                foreground: "F78C6C"
            },
            {
                token: "constant.language.spark",
                foreground: "FF9CAC"
            },
            {
                token: "support.function.spark",
                foreground: "82AAFF"
            },
            {
                token: "entity.name.function.spark",
                foreground: "82AAFF"
            },
            {
                token: "variable.function.spark",
                foreground: "89DDFF"
            },
            {
                token: "keyword.operator.spark",
                foreground: "89DDFF"
            },
            {
                token: "variable.other.spark",
                foreground: "EEFFFF"
            },
            {
                token: "comment.line.double-slash.spark",
                foreground: "676E95",
                fontStyle: "italic"
            },
            {
                token: "constant.character.escape.spark",
                foreground: "F78C6C"
            }
        ],
        colors: {
            "editor.background": "#15161D",
            "editor.foreground": "#E5E7F0",
            "editorLineNumber.foreground": "#555968",
            "editorLineNumber.activeForeground": "#C7CAD5",
            "editorCursor.foreground": "#E8E9ED",
            "editor.selectionBackground": "#353849",
            "editor.lineHighlightBackground": "#1D1F29",
            "editorIndentGuide.background1": "#292B36",
            "editorIndentGuide.activeBackground1": "#555968",
            "editorWidget.background": "#20222D",
            "editorWidget.border": "#343744",
            "editorSuggestWidget.background": "#20222D",
            "editorSuggestWidget.border": "#343744",
            "editorSuggestWidget.selectedBackground": "#343747"
        }
    });
}


async function registerTextMateGrammar() {
    const wasmResponse = await fetch(onigWasmUrl);

    if (!wasmResponse.ok) {
        throw new Error("Unable to load the SPARK syntax engine.");
    }

    await loadWASM(await wasmResponse.arrayBuffer());

    const registry = new Registry({
        onigLib: Promise.resolve({
            createOnigScanner(patterns) {
                return new OnigScanner(patterns);
            },
            createOnigString(value) {
                return new OnigString(value);
            }
        }),

        loadGrammar(scopeName) {
            if (scopeName === "source.spark") {
                return grammar;
            }

            return null;
        },

        theme: {
            name: "spark-dark",
            settings: [
                {
                    scope: ["comment", "comment.line"],
                    settings: {
                        foreground: "#676E95",
                        fontStyle: "italic"
                    }
                },
                {
                    scope: ["keyword", "keyword.control"],
                    settings: {
                        foreground: "#C792EA"
                    }
                },
                {
                    scope: ["string"],
                    settings: {
                        foreground: "#C3E88D"
                    }
                },
                {
                    scope: ["constant.numeric"],
                    settings: {
                        foreground: "#F78C6C"
                    }
                },
                {
                    scope: ["constant.language"],
                    settings: {
                        foreground: "#FF9CAC"
                    }
                },
                {
                    scope: ["support.function"],
                    settings: {
                        foreground: "#82AAFF"
                    }
                },
                {
                    scope: ["entity.name.function"],
                    settings: {
                        foreground: "#82AAFF"
                    }
                },
                {
                    scope: ["variable.function"],
                    settings: {
                        foreground: "#89DDFF"
                    }
                },
                {
                    scope: ["keyword.operator"],
                    settings: {
                        foreground: "#89DDFF"
                    }
                },
                {
                    scope: ["variable.other"],
                    settings: {
                        foreground: "#EEFFFF"
                    }
                }
            ]
        }
    });

    const grammars = new Map([
        ["spark", "source.spark"]
    ]);

    await wireTmGrammars(
        monaco,
        registry,
        grammars
    );
}


function registerIntelliSense() {
    const keywords = [
        "spark",
        "create",
        "change",
        "show",
        "when",
        "otherwise",
        "task",
        "give",
        "repeat"
    ];

    const snippets = [
        {
            name: "spark block",
            detail: "Create a SPARK program",
            snippet: "spark {\n\t$0\n}"
        },
        {
            name: "create variable",
            detail: "Create a variable",
            snippet: "create ${1:name} = ${2:value}"
        },
        {
            name: "when block",
            detail: "Create a conditional block",
            snippet: "when ${1:condition} {\n\t$0\n}"
        },
        {
            name: "task block",
            detail: "Declare a task",
            snippet: "task ${1:name}() {\n\t$0\n}"
        },
        {
            name: "repeat block",
            detail: "Create a repeat block",
            snippet: "repeat ${1:count} {\n\t$0\n}"
        }
    ];

    const functions = [
        "type",
        "length",
        "number",
        "string",
        "boolean",
        "pause"
    ];

    const constants = [
        "true",
        "false",
        "null"
    ];

    const allItems = [
        ...keywords.map(name => ({
            label: name,
            kind: monaco.languages.CompletionItemKind.Keyword,
            detail: "SPARK keyword",
            insertText: name
        })),

        ...snippets.map(item => ({
            label: item.name,
            kind: monaco.languages.CompletionItemKind.Snippet,
            detail: item.detail,
            insertText: item.snippet,
            insertTextRules:
                monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet
        })),

        ...functions.map(name => ({
            label: name,
            kind: monaco.languages.CompletionItemKind.Function,
            detail: "SPARK built-in function",
            insertText: `${name}($1)`,
            insertTextRules:
                monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet
        })),

        ...constants.map(name => ({
            label: name,
            kind: monaco.languages.CompletionItemKind.Constant,
            detail: "SPARK constant",
            insertText: name
        }))
    ];

    monaco.languages.registerCompletionItemProvider("spark", {
        triggerCharacters: "abcdefghijklmnopqrstuvwxyz".split(""),

        provideCompletionItems(model, position) {
            const word = model.getWordUntilPosition(position);

            const range = new monaco.Range(
                position.lineNumber,
                word.startColumn,
                position.lineNumber,
                position.column
            );

            const suggestions = allItems.map(item => ({
                ...item,
                range
            }));

            return {
                suggestions
            };
        }
    });
}


function createEditor() {
    editor = monaco.editor.create(editorElement, {
        value: [
            "spark {",
            "    create username = \"Guest\"",
            "",
            "    show(\"Hello, \" + username)",
            "}"
        ].join("\n"),

        language: "spark",
        theme: "spark-dark",

        automaticLayout: true,
        fontFamily: "Consolas, 'Courier New', monospace",
        fontSize: 14,
        lineHeight: 25,
        tabSize: 4,
        insertSpaces: true,

        minimap: {
            enabled: false
        },

        scrollBeyondLastLine: false,
        smoothScrolling: true,
        cursorBlinking: "smooth",
        cursorSmoothCaretAnimation: "on",
        renderLineHighlight: "line",
        roundedSelection: true,

        padding: {
            top: 18,
            bottom: 18
        },

        guides: {
            indentation: true,
            bracketPairs: true,
            highlightActiveIndentation: true
        },

        bracketPairColorization: {
            enabled: true
        },

        autoIndent: "advanced",
        formatOnPaste: true,
        formatOnType: true,

        suggest: {
            preview: true,
            showKeywords: true,
            showSnippets: true,
            showFunctions: true,
            filterGraceful: true
        },

        quickSuggestions: {
            other: true,
            comments: false,
            strings: false
        },

        quickSuggestionsDelay: 0,
        suggestOnTriggerCharacters: true,

        wordBasedSuggestions: "off"
    });

    editor.onDidChangeModelContent(markChanged);

    editor.addCommand(
        monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS,
        () => saveFile(false)
    );

    editor.addCommand(
        monaco.KeyMod.CtrlCmd |
        monaco.KeyMod.Shift |
        monaco.KeyCode.KeyS,
        () => saveFile(true)
    );

    editor.addCommand(
        monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter,
        runCode
    );

    editor.focus();
}


function waitForPythonAPI() {
    return new Promise(resolve => {
        if (window.pywebview && window.pywebview.api) {
            apiReady = true;
            resolve();
            return;
        }

        window.addEventListener(
            "pywebviewready",
            () => {
                apiReady = true;
                resolve();
            },
            { once: true }
        );
    });
}


async function getPythonAPI() {
    if (!apiReady) {
        await waitForPythonAPI();
    }

    if (!window.pywebview || !window.pywebview.api) {
        throw new Error("SPARK Studio Python API is unavailable.");
    }

    return window.pywebview.api;
}


async function runCode() {
    const source = editor.getValue();

    setStatus("Running...");
    fileStatusElement.textContent = "Executing";

    monaco.editor.setModelMarkers(
        editor.getModel(),
        "spark",
        []
    );

    try {
        const api = await getPythonAPI();
        const result = await api.run_code(source);

        if (result.success) {
            showOutput(
                result.output || "Program executed successfully. No output."
            );

            setStatus("Execution completed");
        } else {
            const errorText =
                `${result.category || "SPARK"} Error: ${result.error}` +
                (result.location ? `\n${result.location}` : "");

            showOutput(
                result.output
                    ? `${result.output}\n\n${errorText}`
                    : errorText,
                "error"
            );

            setEditorError(result);
            setStatus("Execution failed");
        }
    } catch (error) {
        showOutput(String(error), "error");
        setStatus("Studio error");
    }

    fileStatusElement.textContent = dirty ? "Modified" : "Ready";
}


async function openFile() {
    if (dialogOpen) return;
    dialogOpen = true;

    try {
        const api = await getPythonAPI();
        const result = await api.open_file();

        if (result.cancelled) {
            return;
        }

        if (!result.success) {
            showOutput(result.error, "error");
            return;
        }

        editor.setValue(result.content);
        setFileState(result.name, result.path);

        monaco.editor.setModelMarkers(
            editor.getModel(),
            "spark",
            []
        );

        showOutput("");
        setStatus("File opened");
    } catch (error) {
        showOutput(String(error), "error");
    } finally {
        dialogOpen = false;
    }
}


async function saveFile(saveAs = false) {
    if (dialogOpen) return;
    dialogOpen = true;

    try {
        const api = await getPythonAPI();

        const result = await api.save_file(
            editor.getValue(),
            currentPath,
            saveAs
        );

        if (result.cancelled) {
            return;
        }

        if (!result.success) {
            showOutput(result.error, "error");
            return;
        }

        setFileState(result.name, result.path);
        setStatus("File saved");
    } catch (error) {
        showOutput(String(error), "error");
    } finally {
        dialogOpen = false;
    }
}


function newFile() {
    editor.setValue("");
    setFileState("untitled.spark");
    showOutput("");
    setStatus("New file");
    editor.focus();
}


function clearOutput() {
    showOutput("");
}


async function initialize() {
    registerSparkLanguage();
    registerIntelliSense();

    await registerTextMateGrammar();

    createEditor();

    newButton.addEventListener("click", newFile);
    openButton.addEventListener("click", openFile);
    saveButton.addEventListener("click", () => saveFile(false));
    saveAsButton.addEventListener("click", () => saveFile(true));
    runButton.addEventListener("click", runCode);
    clearButton.addEventListener("click", clearOutput);

    await waitForPythonAPI();

    setStatus("SPARK Studio ready");
}


initialize().catch(error => {
    console.error(error);

    showOutput(
        `Unable to initialize SPARK Studio:\n${error.message}`,
        "error"
    );

    setStatus("Initialization failed");
});