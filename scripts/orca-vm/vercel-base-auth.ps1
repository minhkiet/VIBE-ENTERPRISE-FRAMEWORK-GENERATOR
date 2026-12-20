#requires -Version 5
param(
    [ValidateSet('interactive', 'start', 'finalize')]
    [string]$Mode = 'interactive',
    [string]$AuthSandbox = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'vercel-common.ps1')

$state = Read-OrcaVmState
$baseName = Resolve-ConfigValue -EnvName 'ORCA_BASE_NAME' -State $state -StateKey 'baseName' -Fallback 'orca-vibe-base'
$sourceSnapshotId = Resolve-ConfigValue -EnvName 'ORCA_SOURCE_SNAPSHOT_ID' -State $state -StateKey 'snapshotId'
$scope = Resolve-ConfigValue -EnvName 'VERCEL_SCOPE' -State $state -StateKey 'scope'
$project = Resolve-ConfigValue -EnvName 'VERCEL_PROJECT' -State $state -StateKey 'project'
$region = Resolve-ConfigValue -EnvName 'VERCEL_SANDBOX_REGION' -State $state -StateKey 'region' -Fallback 'iad1'
$portStr = Resolve-ConfigValue -EnvName 'ORCA_PORT' -State $state -StateKey 'port' -Fallback '7331'

if ([string]::IsNullOrWhiteSpace($sourceSnapshotId)) {
    throw 'state.snapshotId is empty. Run vercel-base-snapshot.ps1 first.'
}
if ([string]::IsNullOrWhiteSpace($scope) -or [string]::IsNullOrWhiteSpace($project)) {
    throw 'Vercel scope and project must be set in env or scripts/orca-vm/vercel-state.json.'
}

$scopeArgs = Get-VercelScopeArgs -Scope $scope -Project $project

function Test-CodexLoggedIn {
    param([string]$SandboxName)
    $checkScript = @'
set -euo pipefail
export PATH="/usr/local/bin:$HOME/.local/bin:$PATH"
if codex login status >/dev/null 2>&1; then
  echo ORCA_AGENT_LOGGED_IN
else
  echo ORCA_AGENT_LOGGED_OUT
fi
'@
    $cmd = ConvertTo-BashBase64Command -ScriptContent $checkScript
    $res = Invoke-VercelCapture -Arguments (@('sandbox', 'exec', $SandboxName, '--timeout', '30s') + $scopeArgs + @('--', 'bash', '-lc', $cmd)) -IgnoreExitCode
    if ($res.Output -match 'ORCA_AGENT_LOGGED_IN') {
        return $true
    }
    return $false
}

function Clear-OrcaUserDataBeforeSnapshot {
    param([string]$SandboxName)
    $cleanScript = @'
set -euo pipefail
orca_user_data_path="${ORCA_USER_DATA_PATH:-${XDG_CONFIG_HOME:-$HOME/.config}/orca}"
if [ -e "$orca_user_data_path" ]; then
  resolved_data="$(readlink -f "$orca_user_data_path")"
  resolved_home="$(readlink -f "$HOME")"
  case "$resolved_data" in
    ""|"/"|"$resolved_home")
      echo "Refusing unsafe orca_user_data_path: $resolved_data" >&2
      exit 1
      ;;
  esac
  case "$resolved_home" in
    "$resolved_data"/*)
      echo "Refusing ancestor of HOME: $resolved_data" >&2
      exit 1
      ;;
  esac
  rm -rf "$resolved_data"
fi
'@
    $null = Invoke-VercelExecChecked -SandboxName $SandboxName -Timeout '30s' -ScopeArgs $scopeArgs -ScriptContent $cleanScript
}

if ($Mode -eq 'start') {
    $stamp = [DateTimeOffset]::UtcNow.ToString('yyyyMMddHHmmss')
    $authName = "$baseName-auth-$stamp"
    $created = $false
    try {
        [Console]::Error.WriteLine("[base-auth] Creating auth sandbox $authName from $sourceSnapshotId...")
        $createArgs = @(
            'sandbox', 'create',
            '--name', $authName,
            '--snapshot', $sourceSnapshotId,
            '--timeout', '30m',
            '--region', $region,
            '--publish-port', $portStr,
            '--snapshot-expiration', '30d',
            '--keep-last-snapshots', '2'
        ) + $scopeArgs
        $null = Invoke-VercelCapture -Arguments $createArgs
        $created = $true
        $loginCmd = "vercel sandbox exec --interactive --tty $authName --scope $scope --project $project -- bash -lc 'codex login --device-auth'"
        [Console]::Error.WriteLine("[base-auth] Run this in your terminal to authenticate Codex:")
        [Console]::Error.WriteLine("  $loginCmd")
        [Console]::Out.WriteLine((@{
            authSandboxName  = $authName
            sourceSnapshotId = $sourceSnapshotId
            loginCommand     = $loginCmd
        } | ConvertTo-Json -Compress))
    } catch {
        if ($created) {
            $null = Remove-OrcaSandboxIfPresent -Name $authName -ScopeArgs $scopeArgs
        }
        throw
    }
    exit 0
}

if ($Mode -eq 'interactive') {
    $stamp = [DateTimeOffset]::UtcNow.ToString('yyyyMMddHHmmss')
    $authName = "$baseName-auth-$stamp"
    $created = $false
    $cleanupFailed = $false
    try {
        [Console]::Error.WriteLine("[base-auth] Creating auth sandbox $authName from $sourceSnapshotId...")
        $createArgs = @(
            'sandbox', 'create',
            '--name', $authName,
            '--snapshot', $sourceSnapshotId,
            '--timeout', '30m',
            '--region', $region,
            '--publish-port', $portStr,
            '--snapshot-expiration', '30d',
            '--keep-last-snapshots', '2'
        ) + $scopeArgs
        $null = Invoke-VercelCapture -Arguments $createArgs
        $created = $true

        [Console]::Error.WriteLine('[base-auth] Launching interactive Codex device-auth login...')
        $vercelPath = Get-VercelCliPath
        $execArgs = @('sandbox', 'exec', '--interactive', '--tty', $authName) + $scopeArgs + @('--', 'bash', '-lc', 'codex login --device-auth')
        & $vercelPath @execArgs
        if ($LASTEXITCODE -ne 0) {
            throw "Interactive codex login failed with exit code $LASTEXITCODE"
        }

        if (-not (Test-CodexLoggedIn -SandboxName $authName)) {
            throw 'Codex login status did not report logged in; refusing to snapshot.'
        }
        Clear-OrcaUserDataBeforeSnapshot -SandboxName $authName

        $snapRes = Invoke-VercelCapture -Arguments (@('sandbox', 'snapshot', $authName, '--stop', '--expiration', '30d') + $scopeArgs)
        $snapMatches = [regex]::Matches($snapRes.Output, 'snap_[A-Za-z0-9]+')
        if ($snapMatches.Count -eq 0) {
            throw 'Failed to parse authenticated snapshot id.'
        }
        $newSnapshotId = $snapMatches[$snapMatches.Count - 1].Value

        $updatedJson = Write-OrcaVmState -Updates @{
            snapshotId           = $newSnapshotId
            authSourceSnapshotId = $sourceSnapshotId
        }
        [Console]::Out.WriteLine(($updatedJson | ConvertFrom-Json | ConvertTo-Json -Compress -Depth 10))
    } finally {
        if ($created) {
            [Console]::Error.WriteLine("[base-auth] Removing auth sandbox $authName...")
            if (-not (Remove-OrcaSandboxIfPresent -Name $authName -ScopeArgs $scopeArgs)) {
                [Console]::Error.WriteLine("Sandbox cleanup failed for $authName; inspect and remove it before continuing.")
                $cleanupFailed = $true
            }
        }
        if ($cleanupFailed) {
            exit 1
        }
    }
    exit 0
}

# Mode -eq 'finalize'
if ([string]::IsNullOrWhiteSpace($AuthSandbox)) {
    throw '-AuthSandbox is required with -Mode finalize.'
}

$cleanupFailed = $false
try {
    if (-not (Test-CodexLoggedIn -SandboxName $AuthSandbox)) {
        throw "Codex is not logged in on $AuthSandbox; refusing to snapshot."
    }
    Clear-OrcaUserDataBeforeSnapshot -SandboxName $AuthSandbox

    [Console]::Error.WriteLine("[base-auth] Snapshotting authenticated sandbox $AuthSandbox...")
    $snapRes = Invoke-VercelCapture -Arguments (@('sandbox', 'snapshot', $AuthSandbox, '--stop', '--expiration', '30d') + $scopeArgs)
    $snapMatches = [regex]::Matches($snapRes.Output, 'snap_[A-Za-z0-9]+')
    if ($snapMatches.Count -eq 0) {
        throw 'Failed to parse authenticated snapshot id.'
    }
    $newSnapshotId = $snapMatches[$snapMatches.Count - 1].Value

    $updatedJson = Write-OrcaVmState -Updates @{
        snapshotId           = $newSnapshotId
        authSourceSnapshotId = $sourceSnapshotId
    }
    [Console]::Out.WriteLine(($updatedJson | ConvertFrom-Json | ConvertTo-Json -Compress -Depth 10))
} finally {
    [Console]::Error.WriteLine("[base-auth] Removing auth sandbox $AuthSandbox...")
    if (-not (Remove-OrcaSandboxIfPresent -Name $AuthSandbox -ScopeArgs $scopeArgs)) {
        [Console]::Error.WriteLine("Sandbox cleanup failed for $AuthSandbox; inspect and remove it before continuing.")
        $cleanupFailed = $true
    }
    if ($cleanupFailed) {
        exit 1
    }
}
