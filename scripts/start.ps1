Set-Location (Split-Path $PSScriptRoot -Parent)
python -m backend.app
exit $LASTEXITCODE
