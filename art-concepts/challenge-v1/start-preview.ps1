$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
node (Join-Path $PSScriptRoot 'preview-server.mjs')
