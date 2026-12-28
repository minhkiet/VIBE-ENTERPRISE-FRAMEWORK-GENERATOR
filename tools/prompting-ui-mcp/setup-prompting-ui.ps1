# Setup and Sanity Check for Prompting UI MCP in Vibe Enterprise Framework
param(
    [switch]$Full,
    [switch]$SkipBrowserInstall
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$McpDir = Join-Path $ScriptDir "mcp"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Prompting UI MCP (Catalog + Studio) Setup & Check" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Check Node.js
Write-Host "[1/4] Checking Node.js runtime..." -ForegroundColor Yellow
$nodeVersion = node -v 2>$null
if (-not $nodeVersion) {
    Write-Host "ERROR: Node.js is not found on PATH. Install Node.js >= 22.15 (Node 24 recommended for standalone Studio)." -ForegroundColor Red
    exit 1
}
Write-Host "      Node.js version: $nodeVersion" -ForegroundColor Green

# 2. Install lightweight MCP dependencies (for prompting-catalog)
Write-Host "[2/4] Ensuring lightweight MCP dependencies in mcp/..." -ForegroundColor Yellow
if (-not (Test-Path (Join-Path $McpDir "node_modules"))) {
    Push-Location $McpDir
    try {
        npm install --no-audit --no-fund
    } finally {
        Pop-Location
    }
} else {
    Write-Host "      mcp/node_modules already present" -ForegroundColor Green
}

# 3. Optional full setup (root deps + Chromium headless shell for prompting-studio)
if ($Full) {
    Write-Host "[3/4] Installing full Studio dependencies (npm ci + Chromium headless shell)..." -ForegroundColor Yellow
    Push-Location $ScriptDir
    try {
        npm ci --no-audit --no-fund
        if (-not $SkipBrowserInstall) {
            npx playwright-core install --only-shell chromium
        }
    } finally {
        Pop-Location
    }
} else {
    Write-Host "[3/4] Skipping full Studio install (pass -Full to install root deps + Chromium)" -ForegroundColor Gray
}

# 4. Syntax & catalog verification
Write-Host "[4/4] Verifying catalog.json and MCP entrypoint syntax..." -ForegroundColor Yellow
$catalogJson = Join-Path $McpDir "catalog.json"
if (-not (Test-Path $catalogJson -PathType Leaf)) {
    Write-Host "ERROR: Missing mcp/catalog.json" -ForegroundColor Red
    exit 1
}

node --check (Join-Path $McpDir "catalog.mjs")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
node --check (Join-Path $McpDir "studio.mjs")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
node --check (Join-Path $McpDir "studio-gate.mjs")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Prompting UI MCP is ready!" -ForegroundColor Green
Write-Host "  Catalog: node tools/prompting-ui-mcp/mcp/catalog.mjs" -ForegroundColor Green
Write-Host "  Studio : node tools/prompting-ui-mcp/mcp/studio.mjs" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan
exit 0
