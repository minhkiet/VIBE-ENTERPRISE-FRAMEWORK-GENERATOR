#requires -Version 5
param(
    [string]$OrcaReleaseTag = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'vercel-common.ps1')

$state = Read-OrcaVmState
$baseName = Resolve-ConfigValue -EnvName 'ORCA_BASE_NAME' -State $state -StateKey 'baseName' -Fallback 'orca-vibe-base'
$scope = Resolve-ConfigValue -EnvName 'VERCEL_SCOPE' -State $state -StateKey 'scope'
$project = Resolve-ConfigValue -EnvName 'VERCEL_PROJECT' -State $state -StateKey 'project'
$region = Resolve-ConfigValue -EnvName 'VERCEL_SANDBOX_REGION' -State $state -StateKey 'region' -Fallback 'iad1'
$portStr = Resolve-ConfigValue -EnvName 'ORCA_PORT' -State $state -StateKey 'port' -Fallback '7331'
$repoUrl = Resolve-ConfigValue -EnvName 'ORCA_REPO_URL' -State $state -StateKey 'repoUrl'
$repoRef = Resolve-ConfigValue -EnvName 'ORCA_REPO_REF' -State $state -StateKey 'repoRef' -Fallback 'main'
$projectRoot = Resolve-ConfigValue -EnvName 'ORCA_PROJECT_ROOT' -State $state -StateKey 'projectRoot' -Fallback '/vercel/sandbox/repo'

if ([string]::IsNullOrWhiteSpace($scope) -or [string]::IsNullOrWhiteSpace($project)) {
    throw 'Vercel scope and project must be set in env or scripts/orca-vm/vercel-state.json.'
}
if ([string]::IsNullOrWhiteSpace($repoUrl)) {
    throw 'repoUrl must be set in env or scripts/orca-vm/vercel-state.json.'
}

if ([string]::IsNullOrWhiteSpace($OrcaReleaseTag)) {
    $OrcaReleaseTag = [Environment]::GetEnvironmentVariable('ORCA_RELEASE_TAG')
}
if ([string]::IsNullOrWhiteSpace($OrcaReleaseTag)) {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $ver = (& orca --version 2>$null | Out-String).Trim()
        if ($LASTEXITCODE -eq 0 -and $ver -match '^\d+\.\d+\.\d+$') {
            $OrcaReleaseTag = "v$ver"
        }
    } finally {
        $ErrorActionPreference = $prevPref
    }
}
if ([string]::IsNullOrWhiteSpace($OrcaReleaseTag)) {
    $OrcaReleaseTag = 'v1.4.312'
}

$ghToken = Get-GhToken
$scopeArgs = Get-VercelScopeArgs -Scope $scope -Project $project
$stamp = [DateTimeOffset]::UtcNow.ToString('yyyyMMddHHmmss')
$buildName = "$baseName-build-$stamp"
$created = $false
$cleanupFailed = $false

$rootSetupScript = @'
set -euo pipefail
export PATH="/usr/local/bin:$HOME/.local/bin:$PATH"

if command -v dnf >/dev/null 2>&1; then
  dnf install -y git tar gzip ca-certificates python3 python3-pip procps-ng findutils which
  command -v curl >/dev/null 2>&1 || dnf install -y --allowerasing curl
elif command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -y
  apt-get install -y git curl tar gzip ca-certificates python3 python3-pip procps findutils
else
  echo "Unsupported package manager (expected dnf or apt-get)" >&2
  exit 1
fi

if ! command -v gh >/dev/null 2>&1; then
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y 'dnf-command(config-manager)' || true
    dnf config-manager --add-repo https://cli.github.com/packages/rpm/gh-cli.repo || true
    if ! dnf install -y --repo gh-cli gh; then
      gh_ver="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/cli/cli/releases/latest | sed -E 's#.*/v##')"
      curl -fsSL "https://github.com/cli/cli/releases/download/v${gh_ver}/gh_${gh_ver}_linux_amd64.tar.gz" -o /tmp/gh.tgz
      tar -xzf /tmp/gh.tgz -C /tmp
      install -m 0755 "/tmp/gh_${gh_ver}_linux_amd64/bin/gh" /usr/local/bin/gh
      rm -rf /tmp/gh.tgz "/tmp/gh_${gh_ver}_linux_amd64"
    fi
  else
    gh_ver="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/cli/cli/releases/latest | sed -E 's#.*/v##')"
    curl -fsSL "https://github.com/cli/cli/releases/download/v${gh_ver}/gh_${gh_ver}_linux_amd64.tar.gz" -o /tmp/gh.tgz
    tar -xzf /tmp/gh.tgz -C /tmp
    install -m 0755 "/tmp/gh_${gh_ver}_linux_amd64/bin/gh" /usr/local/bin/gh
    rm -rf /tmp/gh.tgz "/tmp/gh_${gh_ver}_linux_amd64"
  fi
fi

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
fi

if ! command -v codex >/dev/null 2>&1; then
  npm install -g @openai/codex
fi

rm -rf /opt/orca-server
mkdir -p /opt/orca-server
if ! curl -fsSL "https://github.com/stablyai/orca/releases/download/${ORCA_RELEASE_TAG}/orca-server-linux-x64.tar.gz" -o /tmp/orca-server.tar.gz; then
  echo "Falling back to latest orca-server-linux-x64.tar.gz release..." >&2
  curl -fsSL "https://github.com/stablyai/orca/releases/latest/download/orca-server-linux-x64.tar.gz" -o /tmp/orca-server.tar.gz
fi
tar -xzf /tmp/orca-server.tar.gz -C /opt/orca-server
rm -f /tmp/orca-server.tar.gz

orca_bin="$(find /opt/orca-server -maxdepth 4 -type f \( -name 'orca' -o -name 'orca-ide' \) -perm -111 | head -n 1 || true)"
if [ -z "$orca_bin" ]; then
  orca_bin="$(find /opt/orca-server -maxdepth 4 -type f \( -name 'orca' -o -name 'orca-ide' \) | head -n 1 || true)"
  [ -n "$orca_bin" ] && chmod 0755 "$orca_bin"
fi
[ -n "$orca_bin" ] || { echo "Unable to locate orca binary under /opt/orca-server" >&2; find /opt/orca-server -maxdepth 3 >&2; exit 1; }

cat > /usr/local/bin/orca <<EOF
#!/usr/bin/env bash
exec "$orca_bin" "\$@"
EOF
chmod 0755 /usr/local/bin/orca

git config --system credential.https://github.com.helper '!f() { test -n "${GH_TOKEN:-}" && printf "username=x-access-token\npassword=%s\n" "$GH_TOKEN"; }; f'

orca --version >&2
orca serve --help >/dev/null
orca vm env doctor --help >/dev/null
'@

$userSetupScript = @'
set -euo pipefail
export PATH="/usr/local/bin:$HOME/.local/bin:$PATH"
export GIT_TERMINAL_PROMPT=0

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

cd "$ORCA_PROJECT_ROOT"
uv python install 3.12
uv sync --frozen --extra dev
npm --prefix vibe_framework_web ci
git rev-parse HEAD > .orca-built

# Smoke-check tools as the runtime user (do NOT run `orca serve` before snapshotting).
git --version >&2
uv --version >&2
node --version >&2
npm --version >&2
gh --version >&2
codex --version >&2
orca --version >&2

# Ensure no Orca user-data directory is baked into the snapshot.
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

try {
    [Console]::Error.WriteLine("[base-snapshot] Creating build sandbox $buildName (region=$region, port=$portStr)...")
    $createArgs = @(
        'sandbox', 'create',
        '--name', $buildName,
        '--runtime', 'node24',
        '--timeout', '30m',
        '--vcpus', '4',
        '--region', $region,
        '--publish-port', $portStr,
        '--snapshot-expiration', '30d',
        '--keep-last-snapshots', '2'
    ) + $scopeArgs
    $null = Invoke-VercelCapture -Arguments $createArgs
    $created = $true

    [Console]::Error.WriteLine('[base-snapshot] Installing system tools, gh, uv, codex, and orca-server...')
    $null = Invoke-VercelExecChecked -SandboxName $buildName -Sudo -Timeout '20m' `
        -ScopeArgs $scopeArgs -EnvPairs @("ORCA_RELEASE_TAG=$OrcaReleaseTag") -ScriptContent $rootSetupScript

    [Console]::Error.WriteLine('[base-snapshot] Cloning repo and installing Python + frontend dependencies...')
    $userEnv = @("ORCA_PROJECT_ROOT=$projectRoot", "ORCA_REPO_URL=$repoUrl", "ORCA_REPO_REF=$repoRef")
    if (-not [string]::IsNullOrWhiteSpace($ghToken)) {
        $userEnv += "GH_TOKEN=$ghToken"
    }
    $null = Invoke-VercelExecChecked -SandboxName $buildName -Timeout '25m' `
        -ScopeArgs $scopeArgs -EnvPairs $userEnv -ScriptContent $userSetupScript

    [Console]::Error.WriteLine("[base-snapshot] Snapshotting stopped sandbox $buildName...")
    $snapArgs = @('sandbox', 'snapshot', $buildName, '--stop', '--expiration', '30d') + $scopeArgs
    $snapRes = Invoke-VercelCapture -Arguments $snapArgs
    $snapMatches = [regex]::Matches($snapRes.Output, 'snap_[A-Za-z0-9]+')
    if ($snapMatches.Count -eq 0) {
        throw "Failed to parse snapshot id from vercel sandbox snapshot output."
    }
    $snapshotId = $snapMatches[$snapMatches.Count - 1].Value

    $updatedJson = Write-OrcaVmState -Updates @{
        baseName             = $baseName
        snapshotId           = $snapshotId
        authSourceSnapshotId = ''
        scope                = $scope
        project              = $project
        region               = $region
        port                 = [int]$portStr
        repoUrl              = $repoUrl
        repoRef              = $repoRef
        projectRoot          = $projectRoot
    }

    [Console]::Out.WriteLine(($updatedJson | ConvertFrom-Json | ConvertTo-Json -Compress -Depth 10))
} finally {
    if ($created) {
        [Console]::Error.WriteLine("[base-snapshot] Removing temporary build sandbox $buildName...")
        if (-not (Remove-OrcaSandboxIfPresent -Name $buildName -ScopeArgs $scopeArgs)) {
            [Console]::Error.WriteLine("Sandbox cleanup failed for $buildName; inspect and remove it before continuing.")
            $cleanupFailed = $true
        }
    }
    if ($cleanupFailed) {
        exit 1
    }
}
