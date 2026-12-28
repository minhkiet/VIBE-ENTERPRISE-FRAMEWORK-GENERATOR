# sync-repos.ps1 - Sync conventions and skills from remote repositories
# Usage: .\sync-repos.ps1 [-Repo <name>] [-Force] [-DryRun]
#
# Supported repos:
#   - thaofvn-coca06/2026 (AGENTS.md, CLAUDE.md conventions)
#   - mikiarlo3/ai-copywriter (SKILL.md, references copywriting)
#   - virgiliojr94/book-to-skill (SKILL.md, convert books to skills)
#   - all (default - sync all)

param(
    [ValidateSet("thaofvn-coca06/2026", "mikiarlo3/ai-copywriter", "virgiliojr94/book-to-skill", "AminBlg/SimpleEnglish", "Nutlope/hallmark", "nextlevelbuilder/ui-ux-pro-max-skill", "all")]
    [string]$Repo = "all",
    [switch]$Force,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$ScriptDir = $PSScriptRoot
$TargetDir = Split-Path $ScriptDir -Parent
$RepoRoot = Split-Path $TargetDir -Parent

function Get-GitHubBlobPaths {
    param(
        [string]$RepoKey,
        [string]$Branch
    )

    $encodedBranch = [uri]::EscapeDataString($Branch)
    $treeUrl = "https://api.github.com/repos/{0}/git/trees/{1}?recursive=1" -f $RepoKey, $encodedBranch
    $treeHeaders = @{
        "Accept" = "application/vnd.github.v3+json"
        "User-Agent" = "vibe-framework-sync"
    }
    $tree = Invoke-RestMethod -Uri $treeUrl -Headers $treeHeaders
    return @($tree.tree | Where-Object { $_.type -eq "blob" } | ForEach-Object { $_.path })
}

function Get-RawFileUrl {
    param(
        [string]$RepoKey,
        [string]$Branch,
        [string]$RemotePath
    )

    $encodedBranch = [uri]::EscapeDataString($Branch)
    $encodedPath = ($RemotePath -split "/" | ForEach-Object { [uri]::EscapeDataString($_) }) -join "/"
    return "https://raw.githubusercontent.com/$RepoKey/$encodedBranch/$encodedPath"
}

function Sync-RemoteBlob {
    param(
        [string]$DownloadUrl,
        [string]$LocalPath,
        [string]$Label,
        [switch]$Force,
        [switch]$DryRun
    )

    $destDir = Split-Path $LocalPath -Parent
    if (-not (Test-Path -LiteralPath $destDir)) {
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    }

    if ($DryRun) {
        Write-Host "  [DRY RUN] Would check/update: $Label" -ForegroundColor Yellow
        return "skipped"
    }

    if (-not $Force -and (Test-Path -LiteralPath $LocalPath)) {
        $tempPath = Join-Path $env:TEMP "sync_repo_$([guid]::NewGuid().ToString('N')).tmp"
        try {
            Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempPath -UseBasicParsing
            $localHash = (Get-FileHash -LiteralPath $LocalPath -Algorithm SHA256).Hash
            $remoteHash = (Get-FileHash -LiteralPath $tempPath -Algorithm SHA256).Hash

            if ($localHash -ne $remoteHash) {
                Copy-Item -LiteralPath $tempPath -Destination $LocalPath -Force
                Write-Host "  [UPDATE] $Label" -ForegroundColor Green
                return "updated"
            }

            Write-Host "  [SKIP] $Label - no changes" -ForegroundColor DarkGray
            return "skipped"
        } catch {
            Write-Warning "  [ERROR] Failed to update $Label : $_"
            return "error"
        } finally {
            Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue
        }
    }

    $tempPath = Join-Path $env:TEMP "sync_repo_$([guid]::NewGuid().ToString('N')).tmp"
    try {
        Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempPath -UseBasicParsing
        if ($Force -and (Test-Path -LiteralPath $LocalPath)) {
            Write-Host "  [UPDATE] $Label" -ForegroundColor Green
        } else {
            Write-Host "  [CREATE] $Label" -ForegroundColor Green
        }
        Copy-Item -LiteralPath $tempPath -Destination $LocalPath -Force
        return "updated"
    } catch {
        Write-Warning "  [ERROR] Failed to create $Label : $_"
        return "error"
    } finally {
        Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue
    }
}

$Repos = @{
    "thaofvn-coca06/2026" = @{
        Branch = "main"
        Files = @{
            "AGENTS.md" = Join-Path $TargetDir "AGENTS.md"
            "CLAUDE.md" = Join-Path $TargetDir "CLAUDE.md"
            "README.md" = Join-Path $TargetDir "README.md"
        }
        DestDir = $TargetDir
    }
    "mikiarlo3/ai-copywriter" = @{
        Branch = "claude/humanizer-copywriting-skill-u5x4vd"
        Files = @{
            "SKILL.md" = Join-Path $TargetDir "skills\ai-copywriter\SKILL.md"
            "AGENTS.md" = Join-Path $TargetDir "skills\ai-copywriter\AGENTS.md"
            "references\linkedin-virality.md" = Join-Path $TargetDir "skills\ai-copywriter\references\linkedin-virality.md"
            "references\strategic-blog-template.md" = Join-Path $TargetDir "skills\ai-copywriter\references\strategic-blog-template.md"
        }
        DestDir = Join-Path $TargetDir "skills\ai-copywriter"
    }
    "virgiliojr94/book-to-skill" = @{
        Branch = "master"
        Files = @{
            "SKILL.md" = Join-Path $TargetDir "skills\book-to-skill\SKILL.md"
            "CHANGELOG.md" = Join-Path $TargetDir "skills\book-to-skill\CHANGELOG.md"
        }
        DestDir = Join-Path $TargetDir "skills\book-to-skill"
    }
    "AminBlg/SimpleEnglish" = @{
        Branch = "main"
        Files = @{
            "SKILL.md" = Join-Path $TargetDir "skills\simple-english\SKILL.md"
        }
        DestDir = Join-Path $TargetDir "skills\simple-english"
    }
    "Nutlope/hallmark" = @{
        Branch = "main"
        Files = @{
            "SKILL.md" = Join-Path $TargetDir "skills\hallmark\SKILL.md"
            "ROADMAP.md" = Join-Path $TargetDir "skills\hallmark\ROADMAP.md"
        }
        DestDir = Join-Path $TargetDir "skills\hallmark"
    }
    "nextlevelbuilder/ui-ux-pro-max-skill" = @{
        Branch = "main"
        RemoteFiles = @(
            @{
                Remote = "skill.json"
                Local = @(
                    Join-Path $TargetDir "skills\ui-ux-pro-max\skill.json"
                    Join-Path $RepoRoot ".agents\skills\ui-ux-pro-max\skill.json"
                )
            }
        )
        CopyDirs = @(
            @{
                Remote = "src/ui-ux-pro-max/data"
                Local = @(
                    Join-Path $TargetDir "skills\ui-ux-pro-max\data"
                    Join-Path $RepoRoot ".agents\skills\ui-ux-pro-max\data"
                )
            },
            @{
                Remote = "src/ui-ux-pro-max/scripts"
                Local = @(
                    Join-Path $TargetDir "skills\ui-ux-pro-max\scripts"
                    Join-Path $RepoRoot ".agents\skills\ui-ux-pro-max\scripts"
                )
            },
            @{
                Remote = "src/ui-ux-pro-max/templates"
                Local = @(
                    Join-Path $TargetDir "skills\ui-ux-pro-max\templates"
                    Join-Path $RepoRoot ".agents\skills\ui-ux-pro-max\templates"
                )
            }
        )
        DestDir = Join-Path $TargetDir "skills\ui-ux-pro-max"
    }
}

Write-Host "=== Sync Repos Script ===" -ForegroundColor Cyan
Write-Host "Target: $Repo" -ForegroundColor Yellow
Write-Host ""

$reposToSync = if ($Repo -eq "all") { $Repos.Keys } else { @($Repo) }

foreach ($repoKey in $reposToSync) {
    $repoConfig = $Repos[$repoKey]
    Write-Host "=== Syncing $repoKey ===" -ForegroundColor Green
    
    $apiUrl = "https://api.github.com/repos/$repoKey/contents"
    $headers = @{ "Accept" = "application/vnd.github.v3+json" }
    
    try {
        $response = Invoke-RestMethod -Uri $apiUrl -Headers $headers
        $remoteFiles = $response | Where-Object { $_.type -eq "file" }
    } catch {
        Write-Warning "Failed to fetch ${repoKey}: $_"
        continue
    }
    
    Write-Host "Remote files: $($remoteFiles.Count)" -ForegroundColor Gray
    
    $updated = 0
    $skipped = 0
    $errors = 0
    $usesTreeSources = [bool]($repoConfig.RemoteFiles -or $repoConfig.CopyDirs)
    
    if (-not $usesTreeSources) {
        foreach ($file in $remoteFiles) {
        $localPath = $repoConfig.Files[$file.name]
        
        # Handle subdirectory files
        if (-not $localPath) {
            $relativePath = $file.path -replace "$repoKey/", ""
            $localPath = Join-Path $repoConfig.DestDir $relativePath
        }
        
        if (-not $localPath) {
            Write-Host "  [SKIP] $($file.name) - no local mapping" -ForegroundColor DarkGray
            $skipped++
            continue
        }
        
        # Ensure directory exists
        $destDir = Split-Path $localPath -Parent
        if (-not (Test-Path $destDir)) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
        
        $downloadUrl = $file.download_url
        
        if (-not $Force -and (Test-Path $localPath)) {
            $localHash = (Get-FileHash $localPath -Algorithm SHA256 -ErrorAction SilentlyContinue).Hash
            
            if ($DryRun) {
                Write-Host "  [DRY RUN] Would update: $($file.name)" -ForegroundColor Yellow
                continue
            }
            
            try {
                $tempPath = "$env:TEMP\sync_repo_$([guid]::NewGuid().ToString('N')).tmp"
                Invoke-WebRequest -Uri $downloadUrl -OutFile $tempPath -UseBasicParsing
                $remoteHash = (Get-FileHash $tempPath -Algorithm SHA256).Hash
                
                if ($localHash -ne $remoteHash) {
                    Write-Host "  [UPDATE] $($file.name)" -ForegroundColor Green
                    Copy-Item $tempPath $localPath -Force
                    $updated++
                } else {
                    Write-Host "  [SKIP] $($file.name) - no changes" -ForegroundColor DarkGray
                    $skipped++
                }
                Remove-Item $tempPath -Force -ErrorAction SilentlyContinue
            } catch {
                Write-Warning "  [ERROR] Failed to update $($file.name): $_"
            }
        } else {
            if ($DryRun) {
                Write-Host "  [DRY RUN] Would create: $($file.name)" -ForegroundColor Yellow
                continue
            }
            
            try {
                Write-Host "  [CREATE] $($file.name)" -ForegroundColor Green
                Invoke-WebRequest -Uri $downloadUrl -OutFile $localPath -UseBasicParsing
                $updated++
            } catch {
                Write-Warning "  [ERROR] Failed to create $($file.name): $_"
                $errors++
            }
        }
        }
    }

    if ($usesTreeSources) {
        try {
            $blobPaths = Get-GitHubBlobPaths -RepoKey $repoKey -Branch $repoConfig.Branch
        } catch {
            Write-Warning "Failed to read GitHub tree for ${repoKey}: $_"
            continue
        }

        foreach ($entry in @($repoConfig.RemoteFiles)) {
            if ($blobPaths -notcontains $entry.Remote) {
                Write-Warning "  [MISSING] $($entry.Remote) not found on $repoKey"
                $skipped++
                continue
            }

            $downloadUrl = Get-RawFileUrl -RepoKey $repoKey -Branch $repoConfig.Branch -RemotePath $entry.Remote
            foreach ($localRoot in @($entry.Local)) {
                $result = Sync-RemoteBlob -DownloadUrl $downloadUrl -LocalPath $localRoot -Label $entry.Remote -Force:$Force -DryRun:$DryRun
                if ($result -eq "updated") { $updated++ } elseif ($result -eq "error") { $errors++ } else { $skipped++ }
            }
        }

        # CopyDirs is intentionally additive: stale local files are never deleted.
        foreach ($copy in @($repoConfig.CopyDirs)) {
            $prefix = $copy.Remote.TrimEnd("/") + "/"
            $children = @($blobPaths | Where-Object { $_.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) })
            Write-Host "  Tree files: $($children.Count) in $($copy.Remote)" -ForegroundColor Gray

            foreach ($child in $children) {
                $relativePath = $child.Substring($prefix.Length)
                $downloadUrl = Get-RawFileUrl -RepoKey $repoKey -Branch $repoConfig.Branch -RemotePath $child
                foreach ($localRoot in @($copy.Local)) {
                    $localPath = Join-Path $localRoot $relativePath.Replace("/", [IO.Path]::DirectorySeparatorChar)
                    $result = Sync-RemoteBlob -DownloadUrl $downloadUrl -LocalPath $localPath -Label $child -Force:$Force -DryRun:$DryRun
                    if ($result -eq "updated") { $updated++ } elseif ($result -eq "error") { $errors++ } else { $skipped++ }
                }
            }
        }
    }
    
    Write-Host ""
    Write-Host "  Updated: $updated | Skipped: $skipped | Errors: $errors" -ForegroundColor Cyan
    Write-Host ""
}

Write-Host "=== Done ===" -ForegroundColor Green
