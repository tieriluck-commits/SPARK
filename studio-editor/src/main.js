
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


const FILES = {
    spark: {
        name: "app.spark",
        extension: ".spark",
        language: "spark",
        initial: [
            "spark {",
            "    create username = \"Guest\"",
            "",
            "    show(\"Hello, \" + username)",
            "}"
        ].join("\n")
    },

    sui: {
        name: "app.sui",
        extension: ".sui",
        language: "sui",
        initial: [
            "window Main {",
            "    title: \"My SPARK App\"",
            "    width: 600",
            "    height: 400",
            "",
            "    container Content {",
            "        direction: vertical",
            "        align: center",
            "        gap: 16",
            "",
            "        text Greeting {",
            "            content: \"Hello from SPARK!\"",
            "        }",
            "    }",
            "}"
        ].join("\n")
    },

    css: {
        name: "style.css",
        extension: ".css",
        language: "css",
        initial: ""
    }
};


let editor = null;
let activeFile = "spark";
let apiReady = false;
let dialogOpen = false;

const models = {};
const fileStates = {};
const tabButtons = {};


function setStatus(message) {
    statusTextElement.textContent = message;
}


function showOutput(message, type = "") {
    outputElement.textContent =
        message || "Program output will appear here.";

    outputElement.className = type;
}


function getFileState(type = activeFile) {
    return fileStates[type];
}


function getFileModel(type = activeFile) {
    return models[type];
}


function markChanged(type) {
    const state = getFileState(type);

    if (!state) return;

    state.dirty = true;

    updateTab(type);

    if (type === activeFile) {
        fileStatusElement.textContent = "Modified";
    }
}


function updateTab(type) {
    const state = getFileState(type);
    const button = tabButtons[type];

    if (!state || !button) return;

    const name = state.name;
    const modified = state.dirty ? " ●" : "";

    button.textContent = name + modified;
    button.classList.toggle("active", type === activeFile);
    button.classList.toggle("modified", state.dirty);
}


function updateAllTabs() {
    for (const type of Object.keys(FILES)) {
        updateTab(type);
    }
}


function setActiveFile(type) {
    if (!models[type]) return;

    activeFile = type;

    editor.setModel(models[type]);

    const state = getFileState(type);

    fileNameElement.textContent = state.name;
    fileStatusElement.textContent = state.dirty
        ? "Modified"
        : "Ready";

    updateAllTabs();
    editor.focus();
}


function setFileState(type, name, path = null) {
    const state = getFileState(type);

    state.name = name;
    state.path = path;
    state.dirty = false;

    updateTab(type);

    if (type === activeFile) {
        fileNameElement.textContent = name;
        fileStatusElement.textContent = "Ready";
    }
}


function getFileTypeFromExtension(extension) {
    const normalized = String(extension || "").toLowerCase();

    if (normalized === ".spark") return "spark";
    if (normalized === ".sui") return "sui";
    if (normalized === ".css") return "css";

    return null;
}


function setEditorError(result) {
    const model = getFileModel();

    if (!model) return;

    monaco.editor.setModelMarkers(
        model,
        "spark",
        []
    );

    if (!result || result.success || !result.location) {
        return;
    }

    const match = result.location.match(
        /Line\s+(\d+)(?:,\s*Column\s+(\d+))?/i
    );

    if (!match) return;

    const line = Number(match[1]);
    const column = Number(match[2] || 1);

    monaco.editor.setModelMarkers(
        model,
        "spark",
        [
            {
                severity: monaco.MarkerSeverity.Error,
                message: `${result.category || "Error"}: ${result.error}`,
                startLineNumber: line,
                endLineNumber: line,
                startColumn: column,
                endColumn: column + 1
            }
        ]
    );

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


function registerSUILanguage() {
    monaco.languages.register({
        id: "sui"
    });

    monaco.languages.setLanguageConfiguration(
        "sui",
        {
            brackets: [
                ["{", "}"]
            ],
            autoClosingPairs: [
                { open: "{", close: "}" },
                { open: '"', close: '"' }
            ],
            surroundingPairs: [
                { open: "{", close: "}" },
                { open: '"', close: '"' }
            ],
            indentationRules: {
                increaseIndentPattern: /^\s*[a-zA-Z_][\w-]*(?:\s+[\w-]+)?\s*\{\s*$/,
                decreaseIndentPattern: /^\s*\}/
            }
        }
    );

    monaco.languages.setMonarchTokensProvider(
        "sui",
        {
            defaultToken: "",
            tokenPostfix: ".sui",

            keywords: [
                "window",
                "container",
                "text",
                "button",
                "image",
                "input",
                "true",
                "false",
                "null"
            ],

            tokenizer: {
                root: [
                    [/\/\/.*$/, "comment"],
                    [/"([^"\\]|\\.)*$/, "string.invalid"],
                    [/"([^"\\]|\\.)*"/, "string"],
                    [/\b\d+(\.\d+)?\b/, "number"],
                    [/[{}]/, "delimiter.bracket"],
                    [/:/, "delimiter"],
                    [/[a-zA-Z_][\w-]*/, {
                        cases: {
                            "@keywords": "keyword",
                            "@default": "identifier"
                        }
                    }]
                ]
            }
        }
    );
}


async function registerTextMateGrammar() {
    const wasmResponse = await fetch(onigWasmUrl);

    if (!wasmResponse.ok) {
        throw new Error(
            "Unable to load the SPARK syntax engine."
        );
    }

    await loadWASM(
        await wasmResponse.arrayBuffer()
    );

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

    monaco.languages.registerCompletionItemProvider(
        "spark",
        {
            triggerCharacters: "abcdefghijklmnopqrstuvwxyz".split(""),

            provideCompletionItems(model, position) {
                const word = model.getWordUntilPosition(position);

                const range = new monaco.Range(
                    position.lineNumber,
                    word.startColumn,
                    position.lineNumber,
                    position.column
                );

                return {
                    suggestions: allItems.map(item => ({
                        ...item,
                        range
                    }))
                };
            }
        }
    );
}


function createTabs() {
    const tabsContainer = document.getElementById("editorTabs");

    if (!tabsContainer) {
        throw new Error("Editor tabs container not found.");
    }

    for (const [type, config] of Object.entries(FILES)) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "editor-tab";

        button.addEventListener(
            "click",
            () => setActiveFile(type)
        );

        tabsContainer.appendChild(button);

        tabButtons[type] = button;
    }

    updateAllTabs();
}


function createModels() {
    for (const [type, config] of Object.entries(FILES)) {
        models[type] = monaco.editor.createModel(
            config.initial,
            config.language
        );

        fileStates[type] = {
            name: config.name,
            path: null,
            dirty: false
        };

        models[type].onDidChangeContent(() => {
            markChanged(type);
        });
    }
}


function createEditor() {
    editor = monaco.editor.create(
        editorElement,
        {
            model: models.spark,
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
        }
    );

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
        runApplication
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
        throw new Error(
            "SPARK Studio Python API is unavailable."
        );
    }

    return window.pywebview.api;
}


async function runApplication() {
    setStatus("Running application...");
    fileStatusElement.textContent = "Executing";

    for (const type of Object.keys(FILES)) {
        monaco.editor.setModelMarkers(
            models[type],
            "spark",
            []
        );
    }

    try {
        const api = await getPythonAPI();

        const result = await api.run_application(
            models.spark.getValue(),
            models.sui.getValue(),
            models.css.getValue()
        );

        if (result.success) {
            showOutput(
                result.output ||
                "Application launched successfully."
            );

            setStatus("Application launched");
        } else {
            const errorText =
                `${result.category || "Application"} Error: ${result.error}` +
                (result.location ? `\n${result.location}` : "");

            showOutput(errorText, "error");

            const category = String(result.category || "").toLowerCase();

            if (category.includes("sui")) {
                setActiveFile("sui");
                setEditorError(result);
            } else if (category.includes("spark")) {
                setActiveFile("spark");
                setEditorError(result);
            }

            setStatus("Execution failed");
        }
    } catch (error) {
        showOutput(String(error), "error");
        setStatus("Studio error");
    }

    const state = getFileState();

    fileStatusElement.textContent = state.dirty
        ? "Modified"
        : "Ready";
}


async function openFile() {
    if (dialogOpen) return;

    dialogOpen = true;

    try {
        const api = await getPythonAPI();
        const result = await api.open_file();

        if (result.cancelled) return;

        if (!result.success) {
            showOutput(result.error, "error");
            return;
        }

        const type = getFileTypeFromExtension(
            result.extension
        );

        if (!type) {
            showOutput(
                "Unsupported file type.",
                "error"
            );
            return;
        }

        if (!confirmDiscardChanges(type)) {
    return;
}

        models[type].setValue(result.content);

        setFileState(
            type,
            result.name,
            result.path
        );

        setActiveFile(type);

        monaco.editor.setModelMarkers(
            models[type],
            "spark",
            []
        );

        showOutput("");
        setStatus(`${result.name} opened`);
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
        const state = getFileState();

        const result = await api.save_file(
            getFileModel().getValue(),
            state.path,
            saveAs,
            FILES[activeFile].extension
        );

        if (result.cancelled) return;

        if (!result.success) {
            showOutput(result.error, "error");
            return;
        }

        setFileState(
            activeFile,
            result.name,
            result.path
        );

        setStatus(`${result.name} saved`);
    } catch (error) {
        showOutput(String(error), "error");
    } finally {
        dialogOpen = false;
    }
}

function confirmDiscardChanges(type) {
    const state = getFileState(type);

    if (!state || !state.dirty) {
        return true;
    }

    return window.confirm(
        `You have unsaved changes in ${state.name}. Continue and discard them?`
    );
}


function newFile() {
    const type = activeFile;
    const config = FILES[type];
    if (!confirmDiscardChanges(type)) {
    return;
}

    models[type].setValue("");

    setFileState(
        type,
        `untitled${config.extension}`,
        null
    );

    monaco.editor.setModelMarkers(
        models[type],
        "spark",
        []
    );

    showOutput("");
    setStatus(`New ${type.toUpperCase()} file`);
    editor.focus();
}


function clearOutput() {
    showOutput("");
}


async function initialize() {
    registerSparkLanguage();
    registerSUILanguage();
    registerIntelliSense();

    await registerTextMateGrammar();

    createModels();
    createEditor();
    createTabs();

    newButton.addEventListener("click", newFile);
    openButton.addEventListener("click", openFile);
    saveButton.addEventListener(
        "click",
        () => saveFile(false)
    );
    saveAsButton.addEventListener(
        "click",
        () => saveFile(true)
    );
    runButton.addEventListener(
        "click",
        runApplication
    );
    clearButton.addEventListener(
        "click",
        clearOutput
    );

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
