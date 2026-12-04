param([string]$Python = "python", [switch]$Install)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$venv = Join-Path $root '.tools\pio-venv'
$py = Join-Path $venv 'Scripts\python.exe'
$env:PLATFORMIO_CORE_DIR = Join-Path $root '.tools\platformio'
$env:PLATFORMIO_SETTING_ENABLE_TELEMETRY = 'false'
if ($Install) {
    if (!(Test-Path -LiteralPath $py)) {
        & $Python -m venv $venv
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    & $py -m pip install --disable-pip-version-check --no-cache-dir -r (Join-Path $PSScriptRoot 'requirements-pio.txt')
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
if (!(Test-Path -LiteralPath $py)) { throw "Run build.ps1 -Install with CPython 3.12 first." }
& $py (Join-Path $PSScriptRoot 'check_native.py')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py -m platformio run -j 4 -d $PSScriptRoot -e simulation -e hardware
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py (Join-Path $PSScriptRoot 'merge_image.py')
exit $LASTEXITCODE
