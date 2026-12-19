[CmdletBinding()]
param(
  [string]$Profile = "traceguard-ecs-deployer",
  [string]$Region = "ap-south-1",
  [string]$ProxySecurityGroupId = "sg-04b400de650a526cf",
  [switch]$SkipBuild
)
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
$Root = Split-Path -Parent $PSScriptRoot
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;$env:Path"
Set-Location $Root
$Account = aws sts get-caller-identity --profile $Profile --query Account --output text
if ($LASTEXITCODE -ne 0 -or -not $Account) { throw "AWS authentication failed for profile $Profile." }
$Repo = "traceguard-public"
$ImageTag = (Get-Date -Format "yyyyMMddHHmmss")
$EcrUri = "$Account.dkr.ecr.$Region.amazonaws.com/$Repo"
$ImageUri = "$($EcrUri):$ImageTag"
$VpcId = aws ec2 describe-vpcs --profile $Profile --region $Region --filters Name=isDefault,Values=true --query "Vpcs[0].VpcId" --output text
$Subnets = aws ec2 describe-subnets --profile $Profile --region $Region --filters Name=vpc-id,Values=$VpcId Name=default-for-az,Values=true --query "Subnets[].SubnetId" --output text
if (-not $VpcId -or $VpcId -eq "None" -or -not $Subnets) { throw "Default VPC/public subnets not found." }
$SubnetsCsv = ($Subnets -split "\s+") -join ","
if (-not $SkipBuild) {
  docker build --platform linux/amd64 -t $ImageUri .
  if ($LASTEXITCODE -ne 0) { throw "Docker build failed. Install/start Docker Desktop, then retry." }
  aws ecr get-login-password --profile $Profile --region $Region | docker login --username AWS --password-stdin "$Account.dkr.ecr.$Region.amazonaws.com"
  if ($LASTEXITCODE -ne 0) { throw "ECR Docker login failed." }
  docker push $ImageUri
  if ($LASTEXITCODE -ne 0) { throw "ECR push failed." }
}
aws cloudformation deploy --template-file infra/ecs/traceguard-ecs.yaml --stack-name traceguard-ecs-public --capabilities CAPABILITY_NAMED_IAM --parameter-overrides "ImageUri=$ImageUri" "VpcId=$VpcId" "SubnetIds=$SubnetsCsv" "ProxySecurityGroupId=$ProxySecurityGroupId" --profile $Profile --region $Region
if ($LASTEXITCODE -ne 0) { throw "CloudFormation deployment failed." }
aws ecs wait services-stable --cluster traceguard-public --services traceguard-public --profile $Profile --region $Region
if ($LASTEXITCODE -ne 0) { throw "ECS service did not become stable." }
Write-Host "TraceGuard dashboard: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard"
Write-Host "Origin TCP 8001 is restricted to the proxy Lambda security group."







