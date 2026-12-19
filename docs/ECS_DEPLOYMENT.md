# TraceGuard ECS/Fargate deployment

This replaces only the managed AgentCore Runtime hosting layer. The existing AgentCore Gateway and Policy Engine remain the authorization boundary. The public ECS deployment is a sanitized, read-only showcase.

## Architecture

Browser -> HTTPS API Gateway HTTP API -> VPC-attached Lambda proxy -> private ECS task ENI -> FastAPI/dashboard -> sanitized evaluation snapshot. API Gateway invokes the Lambda proxy. The proxy reaches the ECS task over its private VPC address. The ECS security group permits TCP 8001 only from the proxy Lambda security group. Direct public ingress to ECS TCP 8001 has been removed. CloudFront and ELB are not required for this origin-isolation path. No load balancer or NAT Gateway is deployed. The task role is scoped to the existing AgentCore Gateway ARN for a future authenticated agent integration.

## Prerequisites

- AWS CLI v2 authenticated with a least-privilege deployment profile (`traceguard-ecs-deployer` by default).
- Docker Desktop installed and running.
- Access to the default VPC and public subnets in `ap-south-1`.
- Permission to create ECR, ECS, IAM roles, security groups, CloudWatch log groups and CloudFormation stacks.
- Review expected AWS charges before deployment.

## Build and deploy

From the project root in PowerShell:

```powershell
.\scripts\deploy_ecs.ps1 -Profile traceguard-ecs-deployer -Region ap-south-1
```

The task listens on port 8001 on its ENI, but its security group permits that port only from the proxy Lambda security group. The task may still receive a public IPv4 address because the selected Fargate subnets use AssignPublicIp; this does not grant application-port access. The Lambda discovers the current RUNNING task ENI through the ECS API on every request, so task replacement does not require manual IP updates. The Lambda requires the ECS interface VPC endpoint for control-plane discovery.

The script builds an immutable image, pushes it to ECR, deploys CloudFormation, waits for ECS stability, then prints the stable API Gateway dashboard URL. The script configures the task security group to trust only the proxy Lambda security group. Docker CLI must be installed and started before redeploying.

## Public-mode security

- Only the sanitized evaluation snapshot is served by the public API.
- Raw local reports, AWS profiles, credentials and Gemini keys are not copied into the image.
- Public Agent chat is disabled. A shared ECS task identity must not impersonate Tenant A and Tenant B.
- Full live agent tests remain on the trusted operator workstation.

## Cost and cleanup

Fargate vCPU/memory runtime, ECR storage, CloudWatch Logs, public IPv4 usage, and the ECS interface VPC endpoint can incur charges. The interface endpoint is billed per provisioned endpoint-hour in each Availability Zone plus data processing; it is currently deployed in one subnet/AZ. The Cost Explorer query for Dec 1-19 currently reports $0 estimated usage, but billing data can lag and this is not a guarantee of zero charges. The demo omits an Application Load Balancer and NAT Gateway. It is not a high-availability production topology.

Delete the `traceguard-ecs-public` CloudFormation stack and the `traceguard-public` ECR repository/images when the demo is finished.

## Verification

```powershell
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/v1/live/latest
```

Open https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard from a separate network/device to verify teammate access. Direct ECS public-IP access on port 8001 must fail.


## Private origin proxy

- Lambda function: `traceguard-origin-proxy` (Python 3.12, VPC-attached).
- Lambda security group: sg-04b400de650a526cf.
- ECS task security group: sg-09438e541f84964ca.
- ECS ingress on TCP 8001 is restricted to the Lambda security group; public CIDR ingress has been removed.
- API Gateway routes invoke the Lambda proxy integration 
idnry0.
- The proxy discovers the active ECS task ENI using ECS ListTasks and DescribeTasks on each request. An ECS interface VPC endpoint provides private control-plane connectivity from the Lambda subnets. A last-known private-IP fallback is used only if discovery fails; if the task is replaced while the ECS endpoint is unavailable, restore endpoint connectivity and refresh the fallback environment variable.
- Verification performed: dashboard, health, public config and sanitized evaluation return HTTP 200 through HTTPS; agent chat and scenario execution return HTTP 403; direct task public-IP access times out.

## Proxy operations

- ECS API interface endpoint: vpce-0d3672d0637b47dce in ap-south-1 (private DNS enabled). This is a billable interface endpoint; review VPC endpoint hourly/data processing charges. The Lambda role permits ECS ListTasks and DescribeTasks for discovery.
- Proxy CloudWatch log retention: 14 days.
- CloudWatch alarms: TraceGuard-OriginProxy-Errors and TraceGuard-OriginProxy-Throttles (threshold: at least one event in a 5-minute period). Alarms have no SNS action configured, so they are visible in CloudWatch but do not send notifications.






