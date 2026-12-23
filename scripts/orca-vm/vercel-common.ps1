#requires -Version 5
Set-StrictMode -Version Latest

function Get-OrcaVmStatePath {
    return (Join-Path $PSScriptRoot 'vercel-state.json')
}

function Read-OrcaVmState {
    $path = Get-OrcaVmStatePath
    if (-not (Test-Path -LiteralPath $path)) {
        return [pscustomobject]@{}
    }
    $raw = Get-Content -LiteralPath $path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return [pscustomobject]@{}
    }
    return ($raw | ConvertFrom-Json)
}

function Write-OrcaVmState {
    param(
        [Parameter(Mandatory = $true)]
        [hashtable]$Updates
    )
    $path = Get-OrcaVmStatePath
    $state = Read-OrcaVmState
    $merged = [ordered]@{}
    foreach ($prop in $state.PSObject.Properties) {
        $merged[$prop.Name] = $prop.Value
    }
    foreach ($key in $Updates.Keys) {
        $merged[$key] = $Updates[$key]
    }
    $json = $merged | ConvertTo-Json -Depth 10
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($path, "$json`n", $utf8NoBom)
    return $json
}

function Resolve-ConfigValue {
    param(
        [string]$EnvName,
        [object]$State,
        [string]$StateKey,
        [string]$Fallback = ''
    )
    if (-not [string]::IsNullOrWhiteSpace($EnvName)) {
        $envVal = [Environment]::GetEnvironmentVariable($EnvName)
        if (-not [string]::IsNullOrWhiteSpace($envVal)) {
            return $envVal.Trim()
        }
    }
    if ($null -ne $State -and -not [string]::IsNullOrWhiteSpace($StateKey)) {
        $prop = $State.PSObject.Properties[$StateKey]
        if ($null -ne $prop -and $null -ne $prop.Value -and -not [string]::IsNullOrWhiteSpace("$($prop.Value)")) {
            return "$($prop.Value)".Trim()
        }
    }
    return $Fallback
}

function Get-GhToken {
    foreach ($varName in @('GH_TOKEN', 'GITHUB_TOKEN')) {
        $val = [Environment]::GetEnvironmentVariable($varName)
        if (-not [string]::IsNullOrWhiteSpace($val)) {
            return $val.Trim()
        }
    }
    $ghCmd = Get-Command gh -ErrorAction SilentlyContinue
    if ($null -ne $ghCmd) {
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $token = (& $ghCmd.Source auth token 2>$null | Out-String).Trim()
            if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($token)) {
                return $token
            }
        } finally {
            $ErrorActionPreference = $prevPref
        }
    }
    return ''
}

function Get-VercelCliPath {
    foreach ($candidate in @('vercel.cmd', 'vercel.exe', 'vercel')) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($null -ne $cmd) {
            return $cmd.Source
        }
    }
    throw 'Vercel CLI (vercel) not found in PATH.'
}

function Get-VercelScopeArgs {
    param(
        [string]$Scope,
        [string]$Project
    )
    $argsList = New-Object System.Collections.Generic.List[string]
    if (-not [string]::IsNullOrWhiteSpace($Scope)) {
        $argsList.Add('--scope')
        $argsList.Add($Scope)
    }
    if (-not [string]::IsNullOrWhiteSpace($Project)) {
        $argsList.Add('--project')
        $argsList.Add($Project)
    }
    return $argsList.ToArray()
}

function Remove-AnsiEscape {
    param([string]$Text)
    if ([string]::IsNullOrEmpty($Text)) {
        return ''
    }
    return [regex]::Replace($Text, '\x1B\[[0-9;?]*[A-Za-z]', '')
}

function Invoke-VercelCapture {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments,
        [switch]$IgnoreExitCode,
        [switch]$QuietStderr
    )
    $vercelPath = Get-VercelCliPath
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $lines = @()
    $exitCode = 0
    try {
        $raw = & $vercelPath @Arguments 2>&1
        $exitCode = $LASTEXITCODE
        $lines = @($raw | ForEach-Object {
            if ($_ -is [System.Management.Automation.ErrorRecord]) {
                $_.Exception.Message
            } else {
                "$_"
            }
        })
    } finally {
        $ErrorActionPreference = $prevPref
    }
    $text = ($lines -join "`n")
    if (-not $QuietStderr -and -not [string]::IsNullOrWhiteSpace($text)) {
        [Console]::Error.WriteLine($text)
    }
    if (-not $IgnoreExitCode -and $exitCode -ne 0) {
        $redactedArgs = ($Arguments | ForEach-Object {
            if ($_ -match '^(GH_TOKEN|GITHUB_TOKEN|VERCEL_TOKEN|VERCEL_AUTH_TOKEN|OPENAI_API_KEY|ANTHROPIC_API_KEY)=') {
                "$($Matches[1])=<REDACTED>"
            } else {
                $_
            }
        }) -join ' '
        throw "vercel $redactedArgs failed with exit code $exitCode"
    }
    return [pscustomobject]@{
        ExitCode = $exitCode
        Output   = $text
    }
}

function Get-SanitizedVercelSandboxName {
    param(
        [string]$RecipeId,
        [string]$InstanceId
    )
    $safeRecipe = if ([string]::IsNullOrWhiteSpace($RecipeId)) { 'vercel-sandbox' } else { $RecipeId.ToLowerInvariant() }
    $safeRecipe = ($safeRecipe -replace '[^a-z0-9_-]', '-').Trim('-')
    if ([string]::IsNullOrWhiteSpace($safeRecipe)) { $safeRecipe = 'sandbox' }

    $safeInstance = if ([string]::IsNullOrWhiteSpace($InstanceId)) { [DateTimeOffset]::UtcNow.ToUnixTimeSeconds().ToString() } else { $InstanceId.ToLowerInvariant() }
    $safeInstance = ($safeInstance -replace '[^a-z0-9_-]', '-').Trim('-')
    if ([string]::IsNullOrWhiteSpace($safeInstance)) { $safeInstance = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds().ToString() }

    $maxRecipeLen = 128 - $safeInstance.Length - 6
    if ($maxRecipeLen -le 0) {
        throw "InstanceId '$safeInstance' is too long for a Vercel sandbox name (128 char limit)."
    }
    if ($safeRecipe.Length -gt $maxRecipeLen) {
        $safeRecipe = $safeRecipe.Substring(0, $maxRecipeLen).TrimEnd('-')
    }
    return "orca-$safeRecipe-$safeInstance"
}

function ConvertTo-BashBase64Command {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ScriptContent,
        [switch]$WithSentinel
    )
    $lfScript = $ScriptContent -replace "`r`n", "`n"
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($lfScript)
    $b64 = [Convert]::ToBase64String($bytes)
    if ($WithSentinel) {
        return "printf '%s' '$b64' | base64 -d | bash -s && echo __ORCA_EXEC_OK__"
    }
    return "printf '%s' '$b64' | base64 -d | bash -s"
}

function Invoke-VercelExecChecked {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SandboxName,
        [Parameter(Mandatory = $true)]
        [string]$ScriptContent,
        [string[]]$ScopeArgs = @(),
        [string[]]$EnvPairs = @(),
        [string]$Timeout = '15m',
        [switch]$Sudo,
        [switch]$QuietStderr
    )
    $cmd = ConvertTo-BashBase64Command -ScriptContent $ScriptContent -WithSentinel
    $execArgs = New-Object System.Collections.Generic.List[string]
    $execArgs.Add('sandbox')
    $execArgs.Add('exec')
    $execArgs.Add($SandboxName)
    if ($Sudo) { $execArgs.Add('--sudo') }
    if (-not [string]::IsNullOrWhiteSpace($Timeout)) {
        $execArgs.Add('--timeout')
        $execArgs.Add($Timeout)
    }
    foreach ($pair in $EnvPairs) {
        if (-not [string]::IsNullOrWhiteSpace($pair)) {
            $execArgs.Add('--env')
            $execArgs.Add($pair)
        }
    }
    foreach ($a in $ScopeArgs) { $execArgs.Add($a) }
    $execArgs.Add('--')
    $execArgs.Add('bash')
    $execArgs.Add('-lc')
    $execArgs.Add($cmd)

    $res = Invoke-VercelCapture -Arguments $execArgs.ToArray() -QuietStderr:$QuietStderr
    if ($res.Output -notmatch '__ORCA_EXEC_OK__') {
        throw "Remote command inside sandbox $SandboxName failed (missing __ORCA_EXEC_OK__ sentinel)."
    }
    return $res
}

function Remove-OrcaSandboxIfPresent {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Name,
        [string[]]$ScopeArgs
    )
    $res = Invoke-VercelCapture -Arguments (@('sandbox', 'remove', $Name) + $ScopeArgs) -IgnoreExitCode
    return ($res.ExitCode -eq 0)
}

function Read-StdinJson {
    $raw = [Console]::In.ReadToEnd()
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return $null
    }
    return ($raw | ConvertFrom-Json)
}
