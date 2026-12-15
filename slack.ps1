param([ValidateSet("serve","test")][string]$Mode="serve")
$ErrorActionPreference = "Stop"
$secret = Get-Content -LiteralPath "$env:LOCALAPPDATA\TranscribeAI\sales-alerts.dpapi" | ConvertTo-SecureString
$previous = $env:SLACK_WEBHOOK_URL
Push-Location $PSScriptRoot
try {
    $env:SLACK_WEBHOOK_URL = [Net.NetworkCredential]::new("",$secret).Password
    if ($Mode -eq "test") {
        py -B slack_test.py
    } else {
        py -B aha_alert.py live
    }
    if ($LASTEXITCODE -ne 0) {throw "Check the project output before retrying."}
} finally {
    $env:SLACK_WEBHOOK_URL = $previous
    Pop-Location
}
