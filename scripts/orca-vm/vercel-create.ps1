#requires -Version 5
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'vercel-common.ps1')

$state = Read-OrcaVmState
$snapshotId = Resolve-ConfigValue -EnvName 'ORCA_SNAPSHOT_ID' -State $state -StateKey 'snapshotId'
$scope = Resolve-ConfigValue -EnvName 'VERCEL_SCOPE' -State $state -StateKey 'scope'
$project = Resolve-ConfigValue -EnvName 'VERCEL_PROJECT' -State $state -StateKey 'project'
$region = Resolve-ConfigValue -EnvName 'VERCEL_SANDBOX_REGION' -State $state -StateKey 'region' -Fallback 'iad1'
$portStr = Resolve-ConfigValue -EnvName 'ORCA_PORT' -State $state -StateKey 'port' -Fallback '7331'
$repoUrl = Resolve-ConfigValue -EnvName 'ORCA_REPO_URL' -State $state -StateKey 'repoUrl'
$repoRef = Resolve-ConfigValue -EnvName 'ORCA_REPO_REF' -State $state -StateKey 'repoRef' -Fallback 'main'
$projectRoot = Resolve-ConfigValue -EnvName 'ORCA_PROJECT_ROOT' -State $state -StateKey 'projectRoot' -Fallback '/vercel/sandbox/repo'

if ([string]::IsNullOrWhiteSpace($snapshotId)) {
    throw 'snapshotId is missing in scripts/orca-vm/vercel-state.json; build the base and auth snapshots first.'
}
if ([string]::IsNullOrWhiteSpace($scope) -or [string]::IsNullOrWhiteSpace($project)) {
    throw 'Vercel scope and project must be set in env or scripts/orca-vm/vercel-state.json.'
}

$ghToken = Get-GhToken
$scopeArgs = Get-VercelScopeArgs -Scope $scope -Project $project
$recipeId = [Environment]::GetEnvironmentVariable('ORCA_RECIPE_ID')
$instanceId = [Environment]::GetEnvironmentVariable('ORCA_VM_INSTANCE_ID')
$name = Get-SanitizedVercelSandboxName -RecipeId $recipeId -InstanceId $instanceId

# Clean up any leftover sandbox from an earlier timed-out attempt with the same instanceId.
$null = Remove-OrcaSandboxIfPresent -Name $name -ScopeArgs $scopeArgs

$created = $false
$succeeded = $false

$syncScript = @'
set -euo pipefail
export PATH="/usr/local/bin:$HOME/.local/bin:$PATH"
export GIT_TERMINAL_PROMPT=0

if [ ! -d "$ORCA_PROJECT_ROOT/.git" ]; then
  if [ -n "${GH_TOKEN:-}" ]; then
    printf '%s\n' '#!/usr/bin/env bash' 'case "$1" in *Username*) echo x-access-token;; *Password*) echo "$GH_TOKEN";; esac' > /tmp/askpass.sh
    chmod 700 /tmp/askpass.sh
    export GIT_ASKPASS=/tmp/askpass.sh
  fi
  rm -rf "$ORCA_PROJECT_ROOT"
  mkdir -p "$(dirname "$ORCA_PROJECT_ROOT")"
  git clone --branch "$ORCA_REPO_REF" "$ORCA_REPO_URL" "$ORCA_PROJECT_ROOT"
  rm -f /tmp/askpass.sh
  unset GIT_ASKPASS || true
fi

cd "$ORCA_PROJECT_ROOT"
if [ -n "${GH_TOKEN:-}" ]; then
  printf '%s\n' '#!/usr/bin/env bash' 'case "$1" in *Username*) echo x-access-token;; *Password*) echo "$GH_TOKEN";; esac' > /tmp/askpass.sh
  chmod 700 /tmp/askpass.sh
  export GIT_ASKPASS=/tmp/askpass.sh
fi
git fetch origin "$ORCA_REPO_REF"
git checkout -B "$ORCA_REPO_REF" FETCH_HEAD
git branch --set-upstream-to="origin/$ORCA_REPO_REF" "$ORCA_REPO_REF" >/dev/null 2>&1 || true
rm -f /tmp/askpass.sh
unset GIT_ASKPASS || true

head_sha="$(git rev-parse HEAD)"
if [ ! -f .orca-built ] || [ "$(cat .orca-built)" != "$head_sha" ]; then
  uv sync --frozen --extra dev
  npm --prefix vibe_framework_web ci
  printf '%s' "$head_sha" > .orca-built
fi
'@

$serveScript = @'
set -euo pipefail
export PATH="/usr/local/bin:$HOME/.local/bin:$PATH"
cd "$ORCA_PROJECT_ROOT"
rm -f /tmp/orca-recipe.json /tmp/orca-serve.log
nohup orca serve \
  --port "$ORCA_PORT" \
  --project-root "$ORCA_PROJECT_ROOT" \
  --pairing-address "$ORCA_PAIRING_ADDRESS" \
  --recipe-json >/tmp/orca-recipe.json 2>/tmp/orca-serve.log </dev/null &
pid=$!
for _ in $(seq 1 120); do
  if compact="$(node -e 'console.log(JSON.stringify(JSON.parse(require("node:fs").readFileSync("/tmp/orca-recipe.json", "utf8"))))' 2>/dev/null)"; then
    printf '%s\n' "$compact"
    exit 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    cat /tmp/orca-serve.log >&2 || true
    exit 1
  fi
  sleep 0.25
done
cat /tmp/orca-serve.log >&2 || true
echo "orca serve recipe JSON timed out" >&2
exit 1
'@

try {
    [Console]::Error.WriteLine("[create] Booting sandbox $name from snapshot $snapshotId...")
    $createArgs = @(
        'sandbox', 'create',
        '--name', $name,
        '--snapshot', $snapshotId,
        '--timeout', '30m',
        '--region', $region,
        '--publish-port', $portStr
    ) + $scopeArgs
    $createRes = Invoke-VercelCapture -Arguments $createArgs
    $created = $true

    $cleanCreateOut = Remove-AnsiEscape -Text $createRes.Output
    $urlMatch = [regex]::Match($cleanCreateOut, 'https://[^\s"''`]+?\.vercel\.run')
    if (-not $urlMatch.Success) {
        throw 'No published *.vercel.run URL found in vercel sandbox create output.'
    }
    $publicUrl = $urlMatch.Value
    $pairingWs = $publicUrl -replace '^https://', 'wss://'

    [Console]::Error.WriteLine("[create] Syncing $repoRef and verifying dependencies...")
    $syncEnv = @("ORCA_PROJECT_ROOT=$projectRoot", "ORCA_REPO_URL=$repoUrl", "ORCA_REPO_REF=$repoRef")
    if (-not [string]::IsNullOrWhiteSpace($ghToken)) {
        $syncEnv += "GH_TOKEN=$ghToken"
    }
    $null = Invoke-VercelExecChecked -SandboxName $name -Timeout '15m' `
        -ScopeArgs $scopeArgs -EnvPairs $syncEnv -ScriptContent $syncScript

    [Console]::Error.WriteLine("[create] Starting orca serve on port $portStr ($pairingWs)...")
    $serveCmd = ConvertTo-BashBase64Command -ScriptContent $serveScript
    $serveArgs = @(
        'sandbox', 'exec', $name,
        '--timeout', '60s',
        '--env', "ORCA_PORT=$portStr",
        '--env', "ORCA_PROJECT_ROOT=$projectRoot",
        '--env', "ORCA_PAIRING_ADDRESS=$pairingWs",
        '--env', "ORCA_INSTANCE_ID=$name"
    )
    if (-not [string]::IsNullOrWhiteSpace($ghToken)) {
        $serveArgs += @('--env', "GH_TOKEN=$ghToken")
    }
    $serveArgs += $scopeArgs + @('--', 'bash', '-lc', $serveCmd)

    # Capture stdout cleanly without echoing the recipe JSON to stderr, while still logging errors.
    $vercelPath = Get-VercelCliPath
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $serveLines = @()
    $serveExit = 0
    try {
        $rawServe = & $vercelPath @serveArgs 2>&1
        $serveExit = $LASTEXITCODE
        $serveLines = @($rawServe | ForEach-Object {
            if ($_ -is [System.Management.Automation.ErrorRecord]) {
                $_.Exception.Message
            } else {
                "$_"
            }
        })
    } finally {
        $ErrorActionPreference = $prevPref
    }
    $serveText = ($serveLines -join "`n").Trim()
    if ($serveExit -ne 0) {
        if (-not [string]::IsNullOrWhiteSpace($serveText)) {
            [Console]::Error.WriteLine($serveText)
        }
        throw "orca serve failed inside sandbox $name with exit code $serveExit"
    }

    $jsonLine = $serveLines | ForEach-Object { (Remove-AnsiEscape -Text $_).Trim() } | Where-Object { $_.StartsWith('{') -and $_.EndsWith('}') } | Select-Object -Last 1
    if ([string]::IsNullOrWhiteSpace($jsonLine)) {
        [Console]::Error.WriteLine($serveText)
        throw 'orca serve did not emit valid recipe JSON.'
    }
    $serveObj = $jsonLine | ConvertFrom-Json

    $userData = [ordered]@{}
    if ($null -ne $serveObj.PSObject.Properties['userData'] -and $null -ne $serveObj.userData) {
        foreach ($prop in $serveObj.userData.PSObject.Properties) {
            $userData[$prop.Name] = $prop.Value
        }
    }
    $userData['provider'] = 'vercel-sandbox'
    $userData['resourceId'] = $name
    $userData['snapshotId'] = $snapshotId
    $userData['scope'] = $scope
    $userData['project'] = $project

    $result = [ordered]@{}
    foreach ($prop in $serveObj.PSObject.Properties) {
        if ($prop.Name -ne 'userData') {
            $result[$prop.Name] = $prop.Value
        }
    }
    $result['schemaVersion'] = 1
    $result['userData'] = $userData

    $finalJson = $result | ConvertTo-Json -Compress -Depth 10
    [Console]::Out.WriteLine($finalJson)
    $succeeded = $true
} finally {
    if ($created -and -not $succeeded) {
        [Console]::Error.WriteLine("[create] Cleaning up failed sandbox $name...")
        $null = Remove-OrcaSandboxIfPresent -Name $name -ScopeArgs $scopeArgs
    }
}
