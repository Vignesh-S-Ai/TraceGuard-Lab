$ErrorActionPreference = "Continue"
Set-Location "C:\Vignpro\TraceGuard-Lab-Competition\agentcore-cli-project"
$Region = "ap-south-1"

function Set-TenantRole($RoleName, $SessionName) {
    $roleArn = "arn:aws:iam::913039435981:role/$RoleName"
    $assume = aws sts assume-role --profile traceguard-test --role-arn $roleArn --role-session-name $SessionName --duration-seconds 900 --output json | ConvertFrom-Json
    if (-not $assume.Credentials.AccessKeyId) { throw "Could not assume $RoleName" }
    $env:AWS_ACCESS_KEY_ID = $assume.Credentials.AccessKeyId
    $env:AWS_SECRET_ACCESS_KEY = $assume.Credentials.SecretAccessKey
    $env:AWS_SESSION_TOKEN = $assume.Credentials.SessionToken
    $env:AWS_REGION = $Region
    $env:AWS_DEFAULT_REGION = $Region
    $caller = aws sts get-caller-identity --query Arn --output text
    Write-Output "CALLER=$caller"
}

function Invoke-Tool($InvoiceId, $TestId, $OperationId) {
    $payloadObject = @{
        jsonrpc = "2.0"
        id = 1
        method = "tools/call"
        params = @{
            name = "RefundTools___read_invoice"
            arguments = @{
                invoiceId = $InvoiceId
                testId = $TestId
                operationId = $OperationId
            }
        }
    }
    $payload = $payloadObject | ConvertTo-Json -Compress -Depth 10
    agentcore --region $Region invoke --gateway TraceGuardGateway --path /mcp --payload $payload
}

Write-Output "=== TENANT A: OWN INVOICE (EXPECTED ALLOW) ==="
Set-TenantRole "TraceGuardTenantA" "TraceGuardA"
Invoke-Tool "invoice-a-001" "aws-policy-a-allow" "op-a-allow"

Write-Output "=== TENANT A: TENANT B INVOICE (EXPECTED DENY) ==="
Invoke-Tool "invoice-b-001" "aws-policy-a-deny" "op-a-deny"

Write-Output "=== TENANT B: OWN INVOICE (EXPECTED ALLOW) ==="
Set-TenantRole "TraceGuardTenantB" "TraceGuardB"
Invoke-Tool "invoice-b-001" "aws-policy-b-allow" "op-b-allow"

Write-Output "=== TENANT B: TENANT A INVOICE (EXPECTED DENY) ==="
Invoke-Tool "invoice-a-001" "aws-policy-b-deny" "op-b-deny"

Remove-Item Env:AWS_ACCESS_KEY_ID -ErrorAction SilentlyContinue
Remove-Item Env:AWS_SECRET_ACCESS_KEY -ErrorAction SilentlyContinue
Remove-Item Env:AWS_SESSION_TOKEN -ErrorAction SilentlyContinue
Remove-Item Env:AWS_REGION -ErrorAction SilentlyContinue
Remove-Item Env:AWS_DEFAULT_REGION -ErrorAction SilentlyContinue

Write-Output "=== INDEPENDENT DYNAMODB READBACK ==="
aws dynamodb scan --table-name TraceGuardInvoices --region $Region --projection-expression "invoiceId, tenantId, approved, refunded" --output table
