$ErrorActionPreference = "Stop"
$Region = "ap-south-1"
$TableName = "TraceGuardInvoices"
$RoleName = "TraceGuardLambdaExecutionRole"
$FunctionName = "traceguard-refund-tools"
$Root = Split-Path -Parent $PSScriptRoot
$LambdaDir = Join-Path $Root "infra\lambda"
$TrustFile = Join-Path $LambdaDir "lambda-trust-policy.json"
$PolicyFile = Join-Path $LambdaDir "lambda-dynamodb-policy.json"
$ZipFile = Join-Path $LambdaDir "function.zip"
$SeedA = "C:/Vignpro/TraceGuard-Lab-Competition/infra/lambda/seed-invoice-a.json"
$SeedB = "C:/Vignpro/TraceGuard-Lab-Competition/infra/lambda/seed-invoice-b.json"

Write-Output "Checking DynamoDB table..."
$tables = aws dynamodb list-tables --region $Region --query "TableNames" --output json | ConvertFrom-Json
if ($tables -notcontains $TableName) {
    aws dynamodb create-table --table-name $TableName --attribute-definitions AttributeName=invoiceId,AttributeType=S --key-schema AttributeName=invoiceId,KeyType=HASH --billing-mode PAY_PER_REQUEST --tags Key=project,Value=TraceGuard Key=environment,Value=hackathon --region $Region --output json | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "DynamoDB table creation failed." }
    aws dynamodb wait table-exists --table-name $TableName --region $Region
}
Write-Output "DynamoDB table ready."

Write-Output "Checking Lambda execution role..."
$roles = aws iam list-roles --query "Roles[].RoleName" --output json | ConvertFrom-Json
if ($roles -notcontains $RoleName) {
    aws iam create-role --role-name $RoleName --assume-role-policy-document "file://$TrustFile" --description "Least-privilege execution role for TraceGuard synthetic refund tools" --output json | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Lambda execution role creation failed." }
}
aws iam attach-role-policy --role-name $RoleName --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam put-role-policy --role-name $RoleName --policy-name TraceGuardDynamoAccess --policy-document "file://$PolicyFile"
if ($LASTEXITCODE -ne 0) { throw "Lambda execution role policy setup failed." }
Start-Sleep -Seconds 12
$RoleArn = aws iam get-role --role-name $RoleName --query 'Role.Arn' --output text

Write-Output "Packaging Lambda..."
if (Test-Path $ZipFile) { Remove-Item $ZipFile -Force }
Compress-Archive -Path (Join-Path $LambdaDir "handler.py") -DestinationPath $ZipFile -Force

Write-Output "Creating or updating Lambda..."
$functions = aws lambda list-functions --region $Region --query "Functions[].FunctionName" --output json | ConvertFrom-Json
if ($functions -contains $FunctionName) {
    aws lambda update-function-code --function-name $FunctionName --zip-file "fileb://$ZipFile" --region $Region --output json | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Lambda code update failed." }
    aws lambda wait function-updated --function-name $FunctionName --region $Region
    aws lambda update-function-configuration --function-name $FunctionName --runtime python3.13 --handler handler.lambda_handler --role $RoleArn --timeout 15 --memory-size 128 --environment "Variables={TABLE_NAME=$TableName}" --region $Region --output json | Out-Null
} else {
    aws lambda create-function --function-name $FunctionName --runtime python3.13 --handler handler.lambda_handler --role $RoleArn --zip-file "fileb://$ZipFile" --timeout 15 --memory-size 128 --environment "Variables={TABLE_NAME=$TableName}" --tags project=TraceGuard,environment=hackathon --region $Region --output json | Out-Null
}
if ($LASTEXITCODE -ne 0) { throw "Lambda create/update failed." }
aws lambda wait function-active --function-name $FunctionName --region $Region
$FunctionArn = aws lambda get-function --function-name $FunctionName --region $Region --query 'Configuration.FunctionArn' --output text
Write-Output "LAMBDA_ARN=$FunctionArn"

Write-Output "Seeding synthetic invoices..."
aws dynamodb put-item --table-name $TableName --region $Region --item "file://$SeedA"
if ($LASTEXITCODE -ne 0) { throw "Failed to seed tenant-a invoice." }
aws dynamodb put-item --table-name $TableName --region $Region --item "file://$SeedB"
if ($LASTEXITCODE -ne 0) { throw "Failed to seed tenant-b invoice." }
Write-Output "Synthetic data seeded."
aws dynamodb scan --table-name $TableName --region $Region --output table
