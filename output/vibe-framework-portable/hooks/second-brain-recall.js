#!/usr/bin/env node
'use strict';

/**
 * UserPromptSubmit / PreCompact hook wrapper for Vibe Second Brain.
 *
 * Zero-overhead fast path: exits immediately with empty string when
 * `<workspace>/.second_brain/vectors.db` does not exist or prompt is too short.
 * Otherwise delegates to `python -m vibe_framework brain hook <event>` with a tight timeout.
 */

const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const MIN_PROMPT_LENGTH = 12;
const MAX_PROMPT_BYTES = 8192;
const DEFAULT_TIMEOUT_MS = 1200;

function resolveWorkspace(env = process.env) {
  return (
    env.SECOND_BRAIN_ROOT ||
    env.WORKSPACE_ROOT ||
    env.CURSOR_WORKSPACE_ROOT ||
    env.CLAUDE_PROJECT_DIR ||
    process.cwd()
  );
}

function resolvePython(env = process.env) {
  return env.SECOND_BRAIN_PYTHON || env.PYTHON || 'python';
}

function run(rawInput, context = {}, env = process.env) {
  const mode = (context.event || env.SECOND_BRAIN_HOOK_EVENT || 'user-prompt').toLowerCase();
  const workspace = resolveWorkspace(env);
  const dbPath = path.join(workspace, '.second_brain', 'vectors.db');

  // Fast exit for user-prompt when workspace has no Second Brain DB yet
  if (mode === 'user-prompt' && !fs.existsSync(dbPath)) {
    return '';
  }

  let parsed = null;
  try {
    parsed = JSON.parse(rawInput || '{}');
  } catch {
    return '';
  }

  if (mode === 'user-prompt') {
    const prompt = String(parsed.prompt || parsed.message || parsed.query || '').trim();
    if (
      prompt.length < MIN_PROMPT_LENGTH ||
      prompt.startsWith('/') ||
      Buffer.byteLength(prompt, 'utf8') > MAX_PROMPT_BYTES
    ) {
      return '';
    }
  }

  const timeoutMs = Math.min(
    Math.max(200, Number(env.SECOND_BRAIN_HOOK_TIMEOUT_MS) || DEFAULT_TIMEOUT_MS),
    5000
  );

  const portableRoot = path.resolve(__dirname, '..');
  const childEnv = { ...env };
  if (fs.existsSync(path.join(portableRoot, 'vibe_framework', '__init__.py'))) {
    childEnv.PYTHONPATH = childEnv.PYTHONPATH
      ? `${portableRoot}${path.delimiter}${childEnv.PYTHONPATH}`
      : portableRoot;
  }

  try {
    const stdout = execFileSync(
      resolvePython(env),
      ['-m', 'vibe_framework', 'brain', '--base-dir', workspace, 'hook', mode],
      {
        input: JSON.stringify(parsed),
        encoding: 'utf8',
        timeout: timeoutMs,
        windowsHide: true,
        env: childEnv,
        stdio: ['pipe', 'pipe', 'pipe'],
      }
    );
    const out = JSON.parse((stdout || '{}').trim() || '{}');
    if (mode === 'user-prompt') {
      return out.inject && out.additionalContext ? `${out.additionalContext}\n` : '';
    }
    return JSON.stringify(out);
  } catch {
    // Hook must never block the host IDE/editor
    return '';
  }
}

if (require.main === module) {
  const chunks = [];
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', chunk => chunks.push(chunk));
  process.stdin.on('end', () => {
    const eventArg = process.argv[2] || 'user-prompt';
    const result = run(chunks.join(''), { event: eventArg }, process.env);
    if (result) {
      process.stdout.write(result);
    }
  });
}

module.exports = { run };
