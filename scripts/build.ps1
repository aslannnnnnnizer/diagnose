$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
python -m pip install -r requirements.lock
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python scripts/build.py
exit $LASTEXITCODE
