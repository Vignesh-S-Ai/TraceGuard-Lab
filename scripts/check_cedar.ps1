$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$cedar = Join-Path $root ".tools\cedar\cedar.exe"
$policies = Join-Path $root "policies\tenant_isolation.cedar"
$entities = Join-Path $root "policies\entities.json"
$requestSame = Join-Path $root "policies\request_same_tenant.json"
$requestCross = Join-Path $root "policies\request_cross_tenant.json"

if (-not (Test-Path $cedar)) { throw "Cedar CLI not found at $cedar" }

Write-Output "Cedar CLI:"
& $cedar --version

Write-Output "`nSame-tenant request (expected ALLOW):"
$sameTenant = & $cedar authorize --policies $policies --entities $entities --request-json $requestSame --verbose
$sameTenant | ForEach-Object { Write-Output $_ }
if (($sameTenant -join "`n") -notmatch "\bALLOW\b") { throw "Expected same-tenant request to ALLOW." }

Write-Output "`nCross-tenant request (expected DENY):"
$crossTenant = & $cedar authorize --policies $policies --entities $entities --request-json $requestCross --verbose
$crossTenant | ForEach-Object { Write-Output $_ }
if (($crossTenant -join "`n") -notmatch "\bDENY\b") { throw "Expected cross-tenant request to DENY." }

Write-Output "`nCEDAR POLICY CHECK PASSED"
