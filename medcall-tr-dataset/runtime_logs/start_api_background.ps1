Set-Location $PSScriptRoot\..
$env:PYTHONIOENCODING = "utf-8"
& ".\.venv\Scripts\python.exe" "scripts\run_api.py" --host 127.0.0.1 --port 8000 --log-level info *> "runtime_logs\api-live.log"
