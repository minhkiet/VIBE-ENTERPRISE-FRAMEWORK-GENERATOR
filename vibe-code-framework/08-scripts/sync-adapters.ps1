# Sync Adapters Script - Full Version

<#
.SYNOPSIS
    Sync Vibe Code Framework adapters to tool-specific format.

.DESCRIPTION
    Converts source content from 01-core-rules, 03-skills, 04-agents, 05-workflows
    to tool-specific format (Cursor, Claude Code, Codex, Copilot, Windsurf, Antigravity)

.PARAMETER Tool
    The tool to sync adapters for: Cursor, ClaudeCode, Codex, Copilot, Windsurf, Antigravity, All
    Default: All

.PARAMETER Category
    The category to sync: rules, skills, agents, all
    Default: all

.PARAMETER SourcePath
    Path to the framework source
    Default: Script directory

.PARAMETER TargetPath
    Path to the target project
    Required: an explicit consumer project directory outside the Resource Hub

.EXAMPLE
    .\sync-adapters.ps1 -Tool Cursor -SourcePath "C:\Framework\vibe-code-framework" -TargetPath "C:\Projects\MyApp"
    Sync all content to Cursor format

.EXAMPLE
    .\sync-adapters.ps1 -Tool All -SourcePath "C:\Framework\vibe-code-framework" -TargetPath "C:\Projects\MyApp"
    Sync to all supported tools
#>

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet('Cursor', 'ClaudeCode', 'Codex', 'Copilot', 'Windsurf', 'Antigravity', 'Trae', 'OpenCode', 'Continue', 'Zed', 'Kiro', 'OpenHands', 'Augment', 'Junie', 'All')]
    [string]$Tool = 'All',
    
    [Parameter(Mandatory=$false)]
    [ValidateSet('rules', 'skills', 'agents', 'workflows', 'all')]
    [string]$Category = 'all',
    
    [Parameter(Mandatory=$false)]
    [string]$SourcePath = (Split-Path $PSScriptRoot -Parent),
    
    [Parameter(Mandatory=$false)]
    [string]$TargetPath = '',

    [Parameter(Mandatory=$false)]
    [string]$ManifestPath = '',

    [Parameter(Mandatory=$false)]
    [switch]$AllowOverwrite
)

if ([string]::IsNullOrWhiteSpace($ManifestPath)) {
    $ManifestPath = Join-Path $SourcePath '00-governance\resource-manifest.json'
}

# Colors for output
function Write-Success($message) {
    Write-Host "✅ $message" -ForegroundColor Green
}

function Write-Info($message) {
    Write-Host "ℹ️  $message" -ForegroundColor Cyan
}

function Write-Warning($message) {
    Write-Host "⚠️  $message" -ForegroundColor Yellow
}

function Write-Error($message) {
    Write-Host "❌ $message" -ForegroundColor Red
}

function Test-ExecutionInput {
    if ([string]::IsNullOrWhiteSpace($TargetPath)) {
        Write-Error "TargetPath is required; provide an explicit consumer project directory"
        return $false
    }

    if (-not (Test-Path -LiteralPath $SourcePath -PathType Container)) {
        Write-Error "SourcePath must be an existing Resource Hub directory: $SourcePath"
        return $false
    }

    if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) {
        Write-Error "ManifestPath must point to the canonical Resource Hub manifest: $ManifestPath"
        return $false
    }

    if (-not (Test-Path -LiteralPath $TargetPath -PathType Container)) {
        Write-Error "TargetPath must be an existing consumer project directory: $TargetPath"
        return $false
    }

    $sourceFullPath = [IO.Path]::GetFullPath((Resolve-Path -LiteralPath $SourcePath).Path)
    $targetFullPath = [IO.Path]::GetFullPath((Resolve-Path -LiteralPath $TargetPath).Path)
    $sourcePrefix = $sourceFullPath.TrimEnd('\', '/') + '\'
    $targetPrefix = $targetFullPath.TrimEnd('\', '/') + '\'
    if ($sourceFullPath.Equals($targetFullPath, [StringComparison]::OrdinalIgnoreCase) -or
        $targetFullPath.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase) -or
        $sourceFullPath.StartsWith($targetPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        Write-Error "TargetPath must be an external consumer directory, not the Resource Hub or a parent/child of it"
        return $false
    }

    try {
        $manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
    } catch {
        Write-Error "ManifestPath is not valid JSON: $ManifestPath"
        return $false
    }

    foreach ($requiredPath in $manifest.executionInputContract.sourcePath.mustContain) {
        if (-not (Test-Path -LiteralPath (Join-Path $SourcePath $requiredPath))) {
            Write-Error "SourcePath is missing required canonical path: $requiredPath"
            return $false
        }
    }

    return $true
}

function Test-TargetFileWrite {
    param([string]$TargetFile)

    if ((Test-Path -LiteralPath $TargetFile -PathType Leaf) -and -not $AllowOverwrite) {
        Write-Warning "Target exists; skipped (pass -AllowOverwrite to replace): $TargetFile"
        return $false
    }

    return $true
}

# Tool configurations
$ToolConfigs = @{
    Cursor = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".cursor\rules"
            Extension = ".mdc"
            Description = "Cursor Rules"
            HasFrontmatter = $true
        }
        Skills = @{
            Source = "03-skills"
            Target = ".cursor\skills"
            Extension = ".md"
            Description = "Cursor Skills"
        }
        Agents = @{
            Source = "04-agents"
            Target = ".cursor\agents"
            Extension = ".md"
            Description = "Cursor Agents"
        }
        Files = @(
            @{ Source = "07-adapters\cursor\AGENTS.md"; Target = ".cursor\AGENTS.md" }
        )
    }
    ClaudeCode = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".claude\rules"
            Extension = ".md"
            Description = "Claude Code Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".claude\skills"
            Extension = ".md"
            Description = "Claude Code Skills"
        }
        Agents = @{
            Source = "04-agents"
            Target = ".claude\agents"
            Extension = ".md"
            Description = "Claude Code Agents"
        }
        Files = @(
            @{ Source = "CLAUDE.md"; Target = ".claude\CLAUDE.md" }
        )
    }
    Codex = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".codex\rules"
            Extension = ".md"
            Description = "Codex Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".codex\skills"
            Extension = ".md"
            Description = "Codex Skills"
        }
        Agents = @{
            Source = "04-agents"
            Target = ".agents\agents"
            Extension = ".md"
            Description = "Codex / Universal Agents"
        }
        Files = @(
            @{ Source = "AGENTS.md"; Target = "AGENTS.md" }
        )
    }
    Copilot = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".github\rules"
            Extension = ".md"
            Description = "Copilot Rules"
        }
        Files = @(
            @{ Source = "07-adapters\copilot\copilot-instructions.md"; Target = ".github\copilot-instructions.md" }
        )
    }
    Windsurf = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".windsurf\rules"
            Extension = ".md"
            Description = "Windsurf Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".windsurf\skills"
            Extension = ".md"
            Description = "Windsurf Skills"
        }
    }
    Antigravity = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".gemini\rules"
            Extension = ".md"
            Description = "Antigravity / Gemini Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".agents\skills"
            Extension = ".md"
            Description = "Antigravity Skills"
        }
        Agents = @{
            Source = "04-agents"
            Target = ".agents\agents"
            Extension = ".md"
            Description = "Antigravity Agents"
        }
        Files = @(
            @{ Source = "GEMINI.md"; Target = "GEMINI.md" }
        )
    }
    Trae = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".trae\rules"
            Extension = ".md"
            Description = "Trae Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".trae\skills"
            Extension = ".md"
            Description = "Trae Skills"
        }
    }
    OpenCode = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".opencode\rules"
            Extension = ".md"
            Description = "OpenCode Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".opencode\skills"
            Extension = ".md"
            Description = "OpenCode Skills"
        }
        Agents = @{
            Source = "04-agents"
            Target = ".opencode\agents"
            Extension = ".md"
            Description = "OpenCode Agents"
        }
    }
    Continue = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".continue\rules"
            Extension = ".md"
            Description = "Continue Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".continue\skills"
            Extension = ".md"
            Description = "Continue Skills"
        }
    }
    Zed = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".zed\rules"
            Extension = ".md"
            Description = "Zed AI Rules"
        }
    }
    Kiro = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".kiro\steering"
            Extension = ".md"
            Description = "Kiro Steering Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".kiro\skills"
            Extension = ".md"
            Description = "Kiro Skills"
        }
    }
    OpenHands = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".openhands\microagents"
            Extension = ".md"
            Description = "OpenHands Microagents"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".openhands\skills"
            Extension = ".md"
            Description = "OpenHands Skills"
        }
    }
    Augment = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".augment\rules"
            Extension = ".md"
            Description = "Augment Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".augment\skills"
            Extension = ".md"
            Description = "Augment Skills"
        }
    }
    Junie = @{
        Rules = @{
            Source = "01-core-rules"
            Target = ".junie\rules"
            Extension = ".md"
            Description = "JetBrains Junie Rules"
        }
        Skills = @{
            Source = "03-skills"
            Target = ".junie\skills"
            Extension = ".md"
            Description = "JetBrains Junie Skills"
        }
    }
}

function Sync-Rules {
    param($Config, $SourcePath, $TargetPath)
    
    if (-not $Config) {
        Write-Warning "No rules config for this tool"
        return
    }
    
    $sourceDir = Join-Path $SourcePath $Config.Source
    $targetDir = Join-Path $TargetPath $Config.Target
    
    Write-Info "Syncing rules: $sourceDir → $targetDir"
    
    if (-not (Test-Path $sourceDir)) {
        Write-Warning "Source not found: $sourceDir"
        return
    }
    
    if (-not (Test-Path $targetDir)) {
        New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    }
    
    Get-ChildItem -LiteralPath $sourceDir -File | Where-Object { $_.Extension -eq '.md' -and $_.Name -ne 'README.md' } | ForEach-Object {
        $targetFile = Join-Path $targetDir ($_.BaseName + $Config.Extension)
        if (-not (Test-TargetFileWrite -TargetFile $targetFile)) { return }
        $content = Get-Content $_.FullName -Raw
        
        # Add frontmatter for Cursor
        if ($Config.HasFrontmatter -and -not $content.StartsWith("---")) {
            $frontmatter = @"
---
description: $([System.IO.Path]::GetFileNameWithoutExtension($_.Name))
trigger: ""
version: 1.0.0
---

"@
            $content = $frontmatter + $content
        }
        
        $content | Set-Content -Path $targetFile -NoNewline
        Write-Success "Synced: $($_.Name) → $([System.IO.Path]::GetFileName($targetFile))"
    }
}

function Sync-Skills {
    param($Config, $SourcePath, $TargetPath)
    
    if (-not $Config) {
        Write-Warning "No skills config for this tool"
        return
    }
    
    $sourceDir = Join-Path $SourcePath $Config.Source
    $targetDir = Join-Path $TargetPath $Config.Target
    
    Write-Info "Syncing skills: $sourceDir → $targetDir"
    
    if (-not (Test-Path $sourceDir)) {
        Write-Warning "Source not found: $sourceDir"
        return
    }
    
    Get-ChildItem -LiteralPath $sourceDir -Directory | Where-Object { $_.Name -notin @('README.md', 'SKILL-FORMAT.md') } | ForEach-Object {
        $targetSkillDir = Join-Path $targetDir $_.Name
        $skillFile = Join-Path $_.FullName "SKILL.md"
        
        if (-not (Test-Path $targetSkillDir)) {
            New-Item -ItemType Directory -Path $targetSkillDir -Force | Out-Null
        }
        
        if (Test-Path $skillFile) {
            $targetFile = Join-Path $targetSkillDir 'SKILL.md'
            if (-not (Test-TargetFileWrite -TargetFile $targetFile)) { return }
            Copy-Item -Path $skillFile -Destination $targetSkillDir -Force
            Write-Success "Synced: $($_.Name)/SKILL.md"
        }
    }
}

function Sync-Agents {
    param($Config, $SourcePath, $TargetPath)
    
    if (-not $Config) {
        Write-Warning "No agents config for this tool"
        return
    }
    
    $sourceDir = Join-Path $SourcePath $Config.Source
    $targetDir = Join-Path $TargetPath $Config.Target
    
    Write-Info "Syncing agents: $sourceDir → $targetDir"
    
    if (-not (Test-Path $sourceDir)) {
        Write-Warning "Source not found: $sourceDir"
        return
    }
    
    if (-not (Test-Path $targetDir)) {
        New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    }
    
    Get-ChildItem -LiteralPath $sourceDir -File | Where-Object { $_.Extension -eq '.md' -and $_.Name -ne 'README.md' } | ForEach-Object {
        $targetFile = Join-Path $targetDir $_.Name
        if (-not (Test-TargetFileWrite -TargetFile $targetFile)) { return }
        Copy-Item -Path $_.FullName -Destination $targetFile -Force
        Write-Success "Synced: $($_.Name)"
    }
}

function Sync-Files {
    param($Files, $SourcePath, $TargetPath)
    
    if (-not $Files) {
        return
    }
    
    foreach ($file in $Files) {
        $sourceFile = Join-Path $SourcePath $file.Source
        $targetFile = Join-Path $TargetPath $file.Target
        
        if (-not (Test-Path $sourceFile)) {
            Write-Warning "Source file not found: $sourceFile"
            continue
        }
        
        $targetDir = Split-Path $targetFile -Parent
        if (-not (Test-Path $targetDir)) {
            New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
        }
        
        if (-not (Test-TargetFileWrite -TargetFile $targetFile)) { continue }
        Copy-Item -Path $sourceFile -Destination $targetFile -Force
        Write-Success ("Synced: {0} → {1}" -f $file.Source, $file.Target)
    }
}

function Sync-Tool {
    param($ToolName)
    
    if (-not $ToolConfigs.ContainsKey($ToolName)) {
        Write-Warning "Tool not supported: $ToolName"
        return
    }
    
    $config = $ToolConfigs[$ToolName]
    Write-Info ""
    Write-Info "═══════════════════════════════════════════════════"
    Write-Info "  Syncing: $ToolName"
    Write-Info "═══════════════════════════════════════════════════"
    
    if ($Category -eq "all" -or $Category -eq "rules") {
        Sync-Rules -Config $config.Rules -SourcePath $SourcePath -TargetPath $TargetPath
    }
    
    if ($Category -eq "all" -or $Category -eq "skills") {
        Sync-Skills -Config $config.Skills -SourcePath $SourcePath -TargetPath $TargetPath
    }
    
    if ($Category -eq "all" -or $Category -eq "agents") {
        Sync-Agents -Config $config.Agents -SourcePath $SourcePath -TargetPath $TargetPath
    }
    
    if ($config.Files) {
        Sync-Files -Files $config.Files -SourcePath $SourcePath -TargetPath $TargetPath
    }
    
    Write-Success "Completed: $ToolName"
}

# Main
Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Magenta
Write-Host "   Vibe Code Framework — Adapter Sync" -ForegroundColor Magenta
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Magenta
Write-Host ""
Write-Info "Source: $SourcePath"
Write-Info "Target: $TargetPath"
Write-Info "Tool: $Tool"
Write-Info "Category: $Category"
Write-Info "Manifest: $ManifestPath"
Write-Info "AllowOverwrite: $AllowOverwrite"
Write-Host ""

if (-not (Test-ExecutionInput)) {
    exit 1
}

if ($Tool -eq "All") {
    foreach ($toolName in $ToolConfigs.Keys) {
        Sync-Tool -ToolName $toolName
    }
} else {
    Sync-Tool -ToolName $Tool
}

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
Write-Success "All syncs completed!"
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
