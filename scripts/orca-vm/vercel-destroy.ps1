#requires -Version 5
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'vercel-common.ps1')

$payload = Read-StdinJson
$state = Read-OrcaVmState

$userData = $null
if ($null -ne $payload -and $null -ne $payload.PSObject.Properties['recipeResult'] -and $null -ne $payload.recipeResult) {
    if ($null -ne $payload.recipeResult.PSObject.Properties['userData']) {
        $userData = $payload.recipeResult.userData
    }
}

$scope = Resolve-ConfigValue -EnvName 'VERCEL_SCOPE' -State $userData -StateKey 'scope'
if ([string]::IsNullOrWhiteSpace($scope)) {
    $scope = Resolve-ConfigValue -EnvName 'VERCEL_SCOPE' -State $state -StateKey 'scope'
}
$project = Resolve-ConfigValue -EnvName 'VERCEL_PROJECT' -State $userData -StateKey 'project'
if ([string]::IsNullOrWhiteSpace($project)) {
    $project = Resolve-ConfigValue -EnvName 'VERCEL_PROJECT' -State $state -StateKey 'project'
}
$scopeArgs = Get-VercelScopeArgs -Scope $scope -Project $project

$resourceId = ''
if ($null -ne $userData -and $null -ne $userData.PSObject.Properties['resourceId']) {
    $resourceId = "$($userData.resourceId)".Trim()
}

if ([string]::IsNullOrWhiteSpace($resourceId)) {
    $instanceId = ''
    if ($null -ne $payload -and $null -ne $payload.PSObject.Properties['instanceId'] -and -not [string]::IsNullOrWhiteSpace("$($payload.instanceId)")) {
        $instanceId = "$($payload.instanceId)".Trim()
    } elseif (-not [string]::IsNullOrWhiteSpace($env:ORCA_VM_INSTANCE_ID)) {
        $instanceId = $env:ORCA_VM_INSTANCE_ID.Trim()
    }

    if (-not [string]::IsNullOrWhiteSpace($instanceId)) {
        $recipeId = [Environment]::GetEnvironmentVariable('ORCA_RECIPE_ID')
        if ([string]::IsNullOrWhiteSpace($recipeId) -and $null -ne $payload -and $null -ne $payload.PSObject.Properties['recipeId']) {
            $recipeId = "$($payload.recipeId)".Trim()
        }
        $candidate = Get-SanitizedVercelSandboxName -RecipeId $recipeId -InstanceId $instanceId
        $safeInstance = ($instanceId.ToLowerInvariant() -replace '[^a-z0-9_-]', '-').Trim('-')

        $listRes = Invoke-VercelCapture -Arguments (@('sandbox', 'list', '--all') + $scopeArgs) -IgnoreExitCode -QuietStderr
        $matched = $null
        if ($listRes.ExitCode -eq 0 -and -not [string]::IsNullOrWhiteSpace($listRes.Output)) {
            $cleanListOut = Remove-AnsiEscape -Text $listRes.Output
            foreach ($line in ($cleanListOut -split "`r?`n")) {
                $trimmed = $line.Trim()
                if ($trimmed -match '^(orca-[^\s]+)\s+') {
                    $sbName = $Matches[1]
                    if ($sbName -eq $candidate -or $sbName.EndsWith("-$safeInstance")) {
                        $matched = $sbName
                        break
                    }
                }
            }
        }
        $resourceId = if ($null -ne $matched) { $matched } else { $candidate }
    }
}

if ([string]::IsNullOrWhiteSpace($resourceId)) {
    throw 'No resourceId or instanceId found in destroy payload.'
}

[Console]::Error.WriteLine("[destroy] Removing sandbox $resourceId...")
$null = Invoke-VercelCapture -Arguments (@('sandbox', 'remove', $resourceId) + $scopeArgs)
[Console]::Out.WriteLine((@{
    removed    = $true
    resourceId = $resourceId
} | ConvertTo-Json -Compress))
