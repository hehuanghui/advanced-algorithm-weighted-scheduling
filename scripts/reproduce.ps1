$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$taskPython = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $taskPython)) {
    $taskPython = (Get-Command python -ErrorAction Stop).Source
}
foreach ($taskArgs in @(
    @('-m','unittest','discover','-s','tests','-v'),
    @('benchmark.py','--repeats','5'),
    @('scripts/demo.py'),
    @('scripts/build_artifacts.py')
)) {
    & $taskPython @taskArgs
    if ($LASTEXITCODE -ne 0) { throw "Failed: $taskArgs" }
}
