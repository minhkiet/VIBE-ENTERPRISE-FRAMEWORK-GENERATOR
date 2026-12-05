# fast-anything Integration

Upstream: [EL4CTEO/fast-anything](https://github.com/EL4CTEO/fast-anything) (v1.5.1, MIT / Apache-2.0)

> **Don't rewrite it in Rust. Rewrite the 5% that's slow.**

`fast-anything` profiles your application, ranks functions by runtime share and portability, records real calls, generates a one-function Rust crate (`TASK.md`), replays up to 500 recorded calls + edge cases to prove parity, and swaps the Rust implementation in reversibly.

## Install

```sh
npm i -g @el4cteo/fast-anything      # or: cargo install fast-anything
```

Check installed runtimes and Rust toolchain:

```sh
fast-anything doctor
```

## CLI Workflow

```sh
fast-anything scan -- python app.py
fast-anything port <id>
fast-anything verify <id>
fast-anything enable <id>
fast-anything bench
fast-anything report
```

To revert at any time:

```sh
fast-anything disable <id>
# or for a single run:
FAST_ANYTHING_DISABLE=1 python app.py
```

## MCP Server

Generate MCP config with `fast-anything` included:

```sh
python tools/mcp_config_generator.py --add fast-anything --target all
```

Or run directly:

```sh
fast-anything mcp
```

Exposed MCP tools: `fast_scan`, `fast_port`, `fast_verify`, `fast_enable`, `fast_bench`, `fast_report`, `fast_languages`, `fast_doctor`.

## Supported Languages

Python 3.10+, JavaScript / TypeScript (`node` 22+, `bun`, `deno`), Ruby 3.3+, Java 22+, Kotlin/JVM, Go 1.22+, PHP 8.1+ (FFI), C / C++, C# / .NET 8+, R 4.0+, PowerShell 7+ / Windows PowerShell 5.1, plus Android method ranking via `scan --android <package>`.
