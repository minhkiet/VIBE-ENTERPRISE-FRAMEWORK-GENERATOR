# REA: Reverse Engineer Anything — Upstream Sync

This folder tracks the upstream synchronization with [morluto/rea](https://github.com/morluto/rea) (v7.0.0, skill version 63, commit `fc6867c5145d81031fe7637a56b75e4b720f20c9`).
It provides a unified CLI and Model Context Protocol (MCP) server for reverse engineering across native binaries, managed .NET assemblies, JavaScript/Electron applications, Android APKs, WebAssembly, EVM bytecode, Go binaries, firmware, packaged formats, agent environment generation (AgentEnv), and runtime process observation.

The v7 source tree was overlaid from tag `rea-agents-7.0.0`. Local-only framework files (`SYNC.md`, `setup-rea.ps1`, build/cache folders) were preserved. REA v7 requires Node `^22.23.4 || ^24.22.1 || >=26.12.1`; older Node versions are rejected before the CLI runtime loads.

In this workspace the vendored `tools/rea/dist` build is not present, so the local script cannot run yet even with a supported Node. Build it with `npm ci && npm run build:cached` inside `tools/rea` using Node 24.22.1 or another supported version. The current framework configuration invokes the vendored script with system Node 22.14.0, which REA v7 rejects; use the pinned npm command below until the vendored runtime and Node version are updated.

The Vibe Enterprise Framework bridge skills live in:
- `.cursor/skills/reverse-engineer-anything/`
- `.cursor/skills/sec_reverse-engineer-anything/`
- `.cursor/skills/rea-analysis-optimization/`
- `.cursor/skills/rea-ci-tests-audit/`
- `.cursor/skills/rea-tool-design/`
- `.cursor/skills/rea-changelog-update/`
- `.agents/skills/reverse-engineer-anything/`
- `.agents/skills/sec_reverse-engineer-anything/`
- `.agents/skills/rea-analysis-optimization/`
- `.agents/skills/rea-ci-tests-audit/`
- `.agents/skills/rea-tool-design/`
- `.agents/skills/rea-changelog-update/`

The slash command lives in:
- `.cursor/commands/rea.md`

---

## Capabilities & Architecture

| Target Type | Supported Analysis & Tools | Engines / Providers |
|-------------|----------------------------|---------------------|
| **JavaScript / Electron** | AST parsing, module dependencies, ASAR extraction, source maps, Electron IPC boundaries | Built-in AST / Acorn / Babel |
| **Native Binaries (PE/ELF/Mach-O)** | Decompilation, disassembly, symbol extraction, xrefs, control-flow graph | Hopper, Ghidra, IDA Pro |
| **Managed .NET Assemblies** | CIL decompilation, P/Invoke boundary verification, metadata inspection | Built-in managed static provider |
| **Android Applications (APK)** | Manifest analysis, class/method search, JADX bridge, decompilation | JADX, ADB, Apktool |
| **WebAssembly (WASM)** | Section analysis, WAT disassembly, export/import analysis | WABT integration |
| **EVM Bytecode** | Contract interface recovery, selector matching, mutability analysis | evmole integration |
| **Go Binaries** | Module path, build settings, compiler version, embedded metadata | Built-in Go binary parser |
| **Network & Web** | HAR inspection, mitmproxy captures, CDP browser passive observation | CDP / mitmproxy |
| **Runtime Processes** | Memory layout, register states, crash dumps, Frida instrumentation | Frida, pwntools, pwndbg, LLDB |
| **Firmware & Packaged Formats** | Raw 8051/ARM M-profile/RISC-V, macOS installers, Debian packages, VS Code extensions, OCI image layouts, ISO 9660/tar/Zip64/UnityFS, Apple Image4, Qualcomm MBN, UBI, Android sparse/AVB/DTBO, console ROMs | Ghidra, Kuna, built-in readers |
| **Analysis Automation** | Audit logs, YARA scanning, provider configuration, procedure discovery | `rea config`, `rea list-procedures`, YARA |

---

## MCP Server Integration

To start the REA MCP server directly:
```bash
node tools/rea/scripts/rea.mjs mcp
```
The direct command requires a supported Node runtime and a built `tools/rea/dist`.

Or via the published npm artifact with both the runtime and REA pinned:
```bash
npx -y --package=node@24.22.1 --package=rea-agents@7.0.0 rea mcp
```
Pinning only `rea-agents@7.0.0` is not sufficient on a host whose system Node is older than the supported range.

### Config in Vibe Enterprise Framework (`mcp/mcp_config.json`):
```json
{
  "mcpServers": {
    "rea": {
      "command": "node",
      "args": ["${workspaceFolder}/tools/rea/scripts/rea.mjs", "mcp"],
      "description": "REA - Reverse Engineer Anything: native binaries, Electron/JS, APK, WASM via MCP"
    }
  }
}
```

---

## CLI Usage

Run any command directly:
```bash
node tools/rea/scripts/rea.mjs --help
node tools/rea/scripts/rea.mjs --version
node tools/rea/scripts/rea.mjs analyze-javascript-application <path-to-asar-or-folder> --json
node tools/rea/scripts/rea.mjs inspect-artifact <path-to-binary-or-archive>
node tools/rea/scripts/rea.mjs list-procedures
node tools/rea/scripts/rea.mjs config
```

---

## v7 Result & Error Contract Notes

- Result delivery is compact/summary-first, retains Evidence and `delivery.next`. Pass `detail: "complete"` or CLI `--detail complete` for full inline Evidence.
- Over-budget CLI results may retain complete Evidence in a private cache; opt out with `--no-retain` or `REA_CLI_RETAINED_EVIDENCE_BYTES=0`.
- Breaking result shapes: Android summaries replace declaration lists; `search_android_classes` defaults to 256; `inspect_elf_unwind_ranges` defaults to 64; UEFI needs `detail: "complete"` for full maps.
- Breaking error shapes: `details.format_failure` became `details.failure_kind`, top-level `retry` was added, and `artifact_changed`, `target_integrity_mismatch`, `input_conflict`, `details.limit`, `details.refusal` were introduced.
- Evidence uses `evidence_format: 2` and `subject.identity` instead of `subject.digest` / `subject.format` / `subject.architecture`. MCP uses `rea mcp`; the old `<command> --mcp` route and `full` schema profile were removed.

---

## Quick Sanity Check

```powershell
# Run verification script
.\tools\rea\setup-rea.ps1
```

---

## Known Upstream Docs Debt

The overlaid upstream tag still contains `6.4.0` strings in `website/public/get-started/index.html`, generated locale catalogs under `website/locales/`, and historical compatibility notes in `docs/installation.md`. These were left unchanged to keep the vendored source aligned with tag `rea-agents-7.0.0`; they are not the active framework metadata. Active package/server metadata is pinned to `7.0.0` and the mirrored skill to version `63`.
