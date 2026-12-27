
const vscode = require("vscode");

function activate(context) {
    const provider = vscode.languages.registerCompletionItemProvider(
        "spark",
        {
            provideCompletionItems() {
                const suggestions = [];

                const keywords = [
                    "spark",
                    "create",
                    "change",
                    "when",
                    "otherwise",
                    "task",
                    "give",
                    "repeat"
                ];

                for (const name of keywords) {
                    const item = new vscode.CompletionItem(
                        name,
                        vscode.CompletionItemKind.Keyword
                    );

                    item.detail = "SPARK keyword";
                    item.insertText = name;
                    suggestions.push(item);
                }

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

                for (const snippet of snippets) {
                    const item = new vscode.CompletionItem(
                        snippet.name,
                        vscode.CompletionItemKind.Snippet
                    );

                    item.detail = snippet.detail;
                    item.insertText = new vscode.SnippetString(
                        snippet.snippet
                    );

                    suggestions.push(item);
                }

                const functions = [
                    "type",
                    "length",
                    "number",
                    "string",
                    "boolean",
                    "pause"
                ];

                for (const name of functions) {
                    const item = new vscode.CompletionItem(
                        name,
                        vscode.CompletionItemKind.Function
                    );

                    item.detail = "SPARK built-in function";
                    item.insertText = new vscode.SnippetString(
                        `${name}($1)`
                    );

                    suggestions.push(item);
                }

                const show = new vscode.CompletionItem(
                    "show",
                    vscode.CompletionItemKind.Keyword
                );

                show.detail = "Output statement";
                show.insertText = new vscode.SnippetString("show($1)");
                suggestions.push(show);

                for (const name of ["true", "false", "null"]) {
                    const item = new vscode.CompletionItem(
                        name,
                        vscode.CompletionItemKind.Constant
                    );

                    suggestions.push(item);
                }

                return suggestions;
            }
        }
    );

    const runCommand = vscode.commands.registerCommand(
        "spark.runFile",
        async () => {
            const editor = vscode.window.activeTextEditor;

            if (!editor || editor.document.languageId !== "spark") {
                vscode.window.showErrorMessage(
                    "Open a SPARK file before running it."
                );
                return;
            }

            const document = editor.document;

            if (document.isUntitled) {
                vscode.window.showErrorMessage(
                    "Save the SPARK file before running it."
                );
                return;
            }

            const saved = await document.save();

            if (!saved) {
                vscode.window.showErrorMessage(
                    "Unable to save the SPARK file."
                );
                return;
            }

            const folders = vscode.workspace.workspaceFolders;

            if (!folders || folders.length === 0) {
                vscode.window.showErrorMessage(
                    "Open a project folder in VS Code."
                );
                return;
            }

            const filePath = document.uri.fsPath;

            let terminal = vscode.window.terminals.find(
                item => item.name === "SPARK"
            );

            if (!terminal) {
                terminal = vscode.window.createTerminal({
                    name: "SPARK",
                    cwd: folders[0].uri
                });
            }

            terminal.show();

            terminal.sendText(`spark "${filePath}"`);
        }
    );

    context.subscriptions.push(provider, runCommand);
}

function deactivate() {}

module.exports = {
    activate,
    deactivate
};
