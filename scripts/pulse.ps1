param(
    [Parameter(Position=0,Mandatory=$true)]
    [ValidateSet('inspect','setup','start','stop','seed','test','backup','restore','device','firmware')]
    [string]$Action,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Options
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $repo
try {
    $python = Join-Path $repo '.venv\Scripts\python.exe'
    if ($Action -eq 'inspect') {
        Get-Command python,node,pnpm,git,pio,nvidia-smi -ErrorAction SilentlyContinue | Select-Object Name, Source
        Get-PSDrive -Name ([IO.Path]::GetPathRoot($repo).Substring(0,1)) | Select-Object Name,Free,Used
        if (Test-Path $python) { & $python --version }
        if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv }
        return
    }
    if ($Action -eq 'setup') {
        if (-not (Test-Path $python)) {
            if ($env:PULSE_PYTHON) {
                & $env:PULSE_PYTHON -m venv .venv
            } elseif (Get-Command py -ErrorAction SilentlyContinue) {
                py -3.12 -m venv .venv
            } else {
                python -m venv .venv
            }
            if ($LASTEXITCODE) { throw 'Use CPython 3.12 with venv, or set PULSE_PYTHON.' }
        }
        & $python -m pip install --cache-dir .tools/pip -r config/requirements.lock
        if ($LASTEXITCODE) { throw 'Python dependencies failed to install.' }
        Push-Location frontend
        try {
            pnpm install --frozen-lockfile
            if ($LASTEXITCODE) { throw 'Frontend dependencies failed to install.' }
            pnpm run build
            if ($LASTEXITCODE) { throw 'Frontend build failed.' }
        } finally { Pop-Location }
        & $python -m scripts.manage seed
    } elseif ($Action -eq 'test') {
        & $python -m pytest -q tests
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        pnpm --dir frontend run test
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
        & $python firmware/check_native.py
    } elseif ($Action -eq 'device') {
        & $python -m simulator.device @Options
    } elseif ($Action -eq 'firmware') {
        & (Join-Path $repo 'firmware/build.ps1') @Options
    } else {
        & $python -m scripts.manage $Action @Options
    }
    exit $LASTEXITCODE
} finally { Pop-Location }
