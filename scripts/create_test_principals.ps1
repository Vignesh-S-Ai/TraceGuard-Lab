$ErrorActionPreference = "Stop"
$Trust = "C:/Vignpro/TraceGuard-Lab-Competition/infra/iam/tenant-trust-policy.json"
$Invoke = "C:/Vignpro/TraceGuard-Lab-Competition/infra/iam/tenant-invoke-policy.json"
$Roles = @("TraceGuardTenantA", "TraceGuardTenantB")
foreach ($RoleName in $Roles) {
    $all = aws iam list-roles --query "Roles[].RoleName" --output json | ConvertFrom-Json
    if ($all -contains $RoleName) {
        aws iam update-assume-role-policy --role-name $RoleName --policy-document "file://$Trust"
    } else {
        aws iam create-role --role-name $RoleName --assume-role-policy-document "file://$Trust" --description "TraceGuard synthetic tenant caller for isolated policy tests" --tags Key=project,Value=TraceGuard Key=purpose,Value=conformance-test --output json | Out-Null
    }
    aws iam put-role-policy --role-name $RoleName --policy-name TraceGuardGatewayInvoke --policy-document "file://$Invoke"
    if ($LASTEXITCODE -ne 0) { throw "Failed to configure $RoleName" }
    Write-Output "Configured $RoleName"
}
Write-Output "=== ASSUME ROLE SMOKE TEST ==="
foreach ($RoleName in $Roles) {
    $Arn = "arn:aws:iam::913039435981:role/$RoleName"
    $Session = "TraceGuard" + $RoleName.Substring("TraceGuardTenant".Length)
    $result = aws sts assume-role --role-arn $Arn --role-session-name $Session --duration-seconds 900 --query 'AssumedRoleUser.Arn' --output text
    if ($LASTEXITCODE -ne 0) { throw "AssumeRole failed for $RoleName" }
    Write-Output "$RoleName => $result"
}
