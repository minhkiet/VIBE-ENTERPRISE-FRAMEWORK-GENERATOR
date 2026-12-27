param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ForwardArgs
)
$PortableRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:VIBE_PORTABLE_HOME = $PortableRoot
& python (Join-Path $PortableRoot "portable.py") @ForwardArgs
exit $LASTEXITCODE
