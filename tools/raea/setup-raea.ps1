<#
.SYNOPSIS
    Install Render Anything Engine (raea) on Windows and optionally register its MCP server.
.DESCRIPTION
    Downloads and installs the official raea binary from https://raea.io/install.ps1,
    verifies the CLI is available on PATH, and optionally runs tools/mcp_config_generator.py
    to register the `raea` stdio MCP server across your Vibe coding tools.
.PARAMETER RegisterMcp
    Also register the `raea` MCP server via tools/mcp_config_generator.py.
.PARAMETER Target
    Target platform for mcp_config_generator.py (cursor, codex, claude, antigravity, windsurf, all).
    Defaults to "cursor".
.PARAMETER Force
    Re-run the official installer even if `raea` is already on PATH.
.EXAMPLE
    .\tools\raea\setup-raea.ps1
.EXAMPLE
    .\tools\raea\setup-raea.ps1 -RegisterMcp -Target all
#>
param(
    [switch]$RegisterMcp,
    [ValidateSet("cursor", "antigravity", "claude", "codex", "windsurf", "cline", "roo", "all")]
    [string]$Target = "cursor",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)

Write-Host ""
Write-Host "Render Anything Engine (raea) Setup" -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan

$existing = Get-Command raea -ErrorAction SilentlyContinue
if ($existing -and -not $Force) {
    Write-Host "[OK] raea is already installed at: $($existing.Source)" -ForegroundColor Green
} else {
    Write-Host "[1/2] Running official raea Windows installer (https://raea.io/install.ps1)..." -ForegroundColor Yellow
    $installScript = Invoke-RestMethod -Uri "https://raea.io/install.ps1"
    Invoke-Expression $installScript

    # Refresh PATH in current process so newly installed binary is found
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$userPath;$machinePath"

    $existing = Get-Command raea -ErrorAction SilentlyContinue
    if (-not $existing) {
        Write-Host "[WARN] raea installed, but not yet visible in current PATH. Open a new terminal and run: raea help" -ForegroundColor Yellow
    } else {
        Write-Host "[OK] raea installed at: $($existing.Source)" -ForegroundColor Green
    }
}

if ($existing) {
    try {
        $helpOut = & raea help 2>&1 | Select-Object -First 5
        Write-Host "[OK] raea CLI responded:" -ForegroundColor Green
        $helpOut | ForEach-Object { Write-Host "     $_" -ForegroundColor Gray }
    } catch {
        Write-Host "[WARN] Could not execute 'raea help': $_" -ForegroundColor Yellow
    }
}

if ($RegisterMcp) {
    $genScript = Join-Path $RepoRoot "tools\mcp_config_generator.py"
    if (Test-Path $genScript) {
        Write-Host "[2/2] Registering raea MCP server (target=$Target)..." -ForegroundColor Yellow
        & python $genScript --workspace $RepoRoot --target $Target --add raea
    } else {
        Write-Host "[WARN] mcp_config_generator.py not found at $genScript" -ForegroundColor Yellow
    }
} else {
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Start local workspace UI:  raea serve" -ForegroundColor Gray
    Write-Host "  2. Register MCP server:       python tools/mcp_config_generator.py --add raea" -ForegroundColor Gray
    Write-Host "  3. Register for Codex:        python tools/mcp_config_generator.py --target codex --add raea" -ForegroundColor Gray
}
