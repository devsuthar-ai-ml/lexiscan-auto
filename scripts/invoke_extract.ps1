param(
    [Parameter(Mandatory = $true)]
    [string]$PdfPath,
    [string]$ApiBaseUrl = "http://127.0.0.1:8000"
)

if (!(Test-Path $PdfPath)) {
    throw "PDF not found: $PdfPath"
}

$form = @{
    file = Get-Item $PdfPath
}

Invoke-RestMethod -Method Post -Uri "$ApiBaseUrl/extract" -Form $form | ConvertTo-Json -Depth 8

