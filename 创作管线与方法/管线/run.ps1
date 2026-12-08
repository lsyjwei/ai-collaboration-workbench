param([Parameter(ValueFromRemainingArguments = $true)][string[]]$PipelineArgs)
$python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if ($python) {
    & $python.Source -X utf8 (Join-Path $PSScriptRoot 'pipeline.py') @PipelineArgs
} else {
    & py -3 -X utf8 (Join-Path $PSScriptRoot 'pipeline.py') @PipelineArgs
}
exit $LASTEXITCODE
