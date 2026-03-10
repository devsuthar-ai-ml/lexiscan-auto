param(
    [string]$HostAddress = "0.0.0.0",
    [int]$Port = 8000
)

python -m uvicorn src.api:app --reload --host $HostAddress --port $Port

