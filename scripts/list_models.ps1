$modelsDir = "models"

if (!(Test-Path $modelsDir)) {
    Write-Output "models directory not found"
    exit 0
}

Get-ChildItem $modelsDir -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName "meta.json") } |
    Sort-Object LastWriteTime -Descending |
    Select-Object Name, LastWriteTime

