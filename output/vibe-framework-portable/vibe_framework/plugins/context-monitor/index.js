/**
 * Vibe Framework Context Monitor Plugin
 * 
 * Provides session memory analysis, prompt inspection, token budget advisor,
 * and Redis observability.
 */

const { execFile } = require('child_process');
const path = require('path');
const vscode = require('vscode');

function getWorkspaceRoot() {
    return vscode.workspace.workspaceFolders?.[0]?.uri.fsPath || '.';
}

function getConfig(key, defaultValue = null) {
    return vscode.workspace.getConfiguration('vibeFramework').get(key, defaultValue);
}

async function execPython(args = []) {
    const workspaceFolder = getWorkspaceRoot();
    return new Promise((resolve, reject) => {
        execFile('vibe-framework', args, { cwd: workspaceFolder, windowsHide: true }, (error, stdout, stderr) => {
            if (error) {
                reject(new Error(stderr || error.message));
                return;
            }
            resolve(stdout.trim());
        });
    });
}

async function showInDocument(title, content, language = 'json') {
    const doc = await vscode.workspace.openTextDocument({ content, language });
    await vscode.window.showTextDocument(doc, { preview: false });
}

function formatJson(str) {
    try {
        return JSON.stringify(JSON.parse(str), null, 2);
    } catch {
        return str;
    }
}

async function activate(context) {
    const workspaceRoot = getWorkspaceRoot();
    const rootPath = getConfig('rootPath', '.cursor');
    const frameworkRoot = path.join(workspaceRoot, rootPath);

    // Session Stats
    const statsCmd = vscode.commands.registerCommand('vibe-framework.context-monitor.stats', async () => {
        try {
            const out = await execPython(['session-stats', '--root', frameworkRoot]);
            await showInDocument('Session Memory Stats', formatJson(out));
        } catch (err) {
            vscode.window.showErrorMessage(`Session stats failed: ${err.message}`);
        }
    });

    // Inspect Prompt Context
    const inspectPromptCmd = vscode.commands.registerCommand('vibe-framework.context-monitor.inspectPrompt', async () => {
        const editor = vscode.window.activeTextEditor;
        const targetPath = editor ? editor.document.fileName : workspaceRoot;

        try {
            const out = await execPython(['context', targetPath, '--root', frameworkRoot]);
            await showInDocument('Context Prompt Preview', out, 'markdown');
        } catch (err) {
            vscode.window.showErrorMessage(`Context preview failed: ${err.message}`);
        }
    });

    // Token Budget Advisor
    const tokenBudgetCmd = vscode.commands.registerCommand('vibe-framework.context-monitor.tokenBudget', async () => {
        const maxTokens = getConfig('contextMonitor.maxTokens', 4000);
        try {
            const raw = await execPython(['session-stats', '--root', frameworkRoot]);
            const { total_tokens, usage } = JSON.parse(raw);
            const report = [
                '# Token Budget & Context Analysis',
                '',
                `- File memory: ${total_tokens} / ${maxTokens} tokens`,
                `- Workflow: ${usage.requests} requests, ~${usage.context_tokens} context tokens`,
                `- Codex: ${usage.total_tokens ?? 'unavailable'} tokens across ${usage.measured_sessions} measured sessions`,
                `- Cursor: ${usage.cursor_responses} responses, ~${usage.cursor_estimated_tokens} output tokens`,
                `- Last Cursor context before compaction: ${usage.cursor_context_tokens ?? 'unavailable'}`
            ].join('\n');

            await showInDocument('Token Budget Analysis', report, 'markdown');
        } catch (err) {
            vscode.window.showErrorMessage(`Token budget analysis failed: ${err.message}`);
        }
    });

    // Redis Observability
    const redisStatsCmd = vscode.commands.registerCommand('vibe-framework.context-monitor.redisStats', async () => {
        try {
            const out = await execPython(['redis', 'stats']).catch(e => `Redis is offline or standalone fallback is active: ${e.message}`);
            await showInDocument('Redis Observability', formatJson(out));
        } catch (err) {
            vscode.window.showErrorMessage(`Redis stats failed: ${err.message}`);
        }
    });

    // Clear Session Memory
    const clearSessionCmd = vscode.commands.registerCommand('vibe-framework.context-monitor.clearSession', async () => {
        const confirm = await vscode.window.showWarningMessage('Reset active session memory?', 'Reset', 'Cancel');
        if (confirm === 'Reset') {
            try {
                await execPython(['session-clear', '--force', '--root', frameworkRoot]);
                vscode.window.showInformationMessage('Session memory reset successfully.');
            } catch (err) {
                vscode.window.showErrorMessage(`Reset failed: ${err.message}`);
            }
        }
    });

    context.subscriptions.push(statsCmd, inspectPromptCmd, tokenBudgetCmd, redisStatsCmd, clearSessionCmd);
}

function deactivate() {}

module.exports = { activate, deactivate };
