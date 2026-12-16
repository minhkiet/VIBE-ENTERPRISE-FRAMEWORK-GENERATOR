param(
    [Parameter(Mandatory = $true)][string] $PublishDirectory,
    [Parameter(Mandatory = $true)][string] $OutputDirectory,
    [string] $VpkPath = 'vpk'
)

$ErrorActionPreference = 'Stop'
$publish = (Resolve-Path -LiteralPath $PublishDirectory).ProviderPath
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$publishPrefix = $publish.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
if ($output.TrimEnd('\', '/') -eq $publish.TrimEnd('\', '/') -or
    $output.StartsWith($publishPrefix, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Put the package output outside the published application directory.'
}

$project = [xml](Get-Content -LiteralPath (Join-Path $PSScriptRoot 'CursorSetupWpf.csproj') -Raw)
$version = $project.SelectSingleNode('/Project/PropertyGroup/Version').InnerText
$toolVersion = $project.SelectSingleNode("/Project/ItemGroup/PackageReference[@Include='Velopack']").Version
$mainExe = 'VibeCodeEnterpriseFramework.exe'
$executable = Get-Item -LiteralPath (Join-Path $publish $mainExe)
$payload = Get-Item -LiteralPath (Join-Path $publish 'vibe-setup.zip')
$metadata = Get-Content -LiteralPath (Join-Path $publish 'cursor-setup-build.json') -Raw | ConvertFrom-Json
if ($executable.VersionInfo.FileVersion -notin @($version, "$version.0") -or
    $metadata.version -ne $version -or $metadata.config -ne 'Release' -or
    $metadata.size_bytes -ne $payload.Length -or $payload.Length -le 0) {
    throw "Publish the Release build and regenerate its payload for v$version before packaging."
}

$compiler = Get-Command $VpkPath -CommandType Application
$versionOutput = (& $compiler.Source '--help' | Out-String)
if ($LASTEXITCODE -ne 0 -or $versionOutput -notmatch "Velopack CLI $([regex]::Escape($toolVersion)),") {
    throw "Use vpk $toolVersion to match the project's Velopack runtime."
}

if (-not (Test-Path -LiteralPath $output)) { [void](New-Item -ItemType Directory -Path $output) }
elseif (Get-ChildItem -LiteralPath $output -Force | Select-Object -First 1) {
    throw 'Choose a new or empty output directory for this release.'
}
& $compiler.Source --skip-updates pack --packId 'VibeCodeEnterpriseFramework' --packTitle 'VibeCode Enterprise Framework' `
    --packAuthors 'VibeCode' --packVersion $version --packDir $publish --mainExe $mainExe `
    --runtime win-x64 --channel win --delta None --instLocation PerUser --shortcuts StartMenuRoot `
    --icon (Join-Path $PSScriptRoot 'setup.ico') --outputDir $output `
    --exclude '(?i)(\.pdb$|(?:^|[\\/])(?:cursor-setup\.zip|cursor-setup-build\.json)$)'
if ($LASTEXITCODE -ne 0) { throw "Velopack packaging failed (exit $LASTEXITCODE)." }

foreach ($file in @('VibeCodeEnterpriseFramework-win-Setup.exe', "VibeCodeEnterpriseFramework-$version-full.nupkg", 'releases.win.json')) {
    if (-not (Test-Path -LiteralPath (Join-Path $output $file) -PathType Leaf)) {
        throw "Expected release asset is missing: $file"
    }
}
Write-Output "Windows installer and update feed: $output"
