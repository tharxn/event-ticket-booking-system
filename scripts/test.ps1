param()
$ErrorActionPreference = 'Stop'
$env:JWT_SECRET = 'local-test-secret-that-is-at-least-32-characters'
$env:DATABASE_URL = 'sqlite:///:memory:'
$env:PYTHONPATH = (Join-Path $PSScriptRoot '..\backend')
& python -m pytest (Join-Path $PSScriptRoot '..\backend\tests') -q --junitxml (Join-Path $PSScriptRoot '..\test-results.xml')
exit $LASTEXITCODE
