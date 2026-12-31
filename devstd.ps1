param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Args
)
$script = Join-Path $PSScriptRoot "scripts\devstd.py"
& python $script @Args
exit $LASTEXITCODE