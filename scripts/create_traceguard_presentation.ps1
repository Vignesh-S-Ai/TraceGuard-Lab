$ErrorActionPreference = "Stop"
$root = "C:\Vignpro\TraceGuard-Lab-Competition"
$outDir = Join-Path $root "deliverables"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$out = Join-Path $outDir "TraceGuard_AI_Final_Presentation.pptx"
$app = New-Object -ComObject PowerPoint.Application
$app.Visible = -1
$pres = $app.Presentations.Add()
$pres.PageSetup.SlideSize = 16
$navy = 0x17120B; $panel = 0x262019; $cyan = 0xD4A54A; $white = 0xF5F7FA; $muted = 0xB7C0CB; $green = 0x54B98B; $red = 0x4D5BE8
function T($s,$txt,$x,$y,$w,$h,$size=20,$bold=$false,$color=$script:white) {
 $t=$s.Shapes.AddTextbox(1,$x,$y,$w,$h); $t.TextFrame.WordWrap=-1; $t.TextFrame.MarginLeft=0.08; $t.TextFrame.MarginRight=0.08; $t.TextFrame.MarginTop=0.04; $t.TextFrame.MarginBottom=0.04
 $t.TextFrame.TextRange.Text=$txt; $t.TextFrame.TextRange.Font.Name="Aptos"; $t.TextFrame.TextRange.Font.Size=$size; $t.TextFrame.TextRange.Font.Bold=$bold; $t.TextFrame.TextRange.Font.Color.RGB=$color
}
function B($s,$x,$y,$w,$h) { $b=$s.Shapes.AddShape(5,$x,$y,$w,$h); $b.Fill.ForeColor.RGB=$script:panel; $b.Line.ForeColor.RGB=$script:cyan; $b.Line.Weight=1.25 }
function S($section,$title,$sub="") {
 $s=$script:pres.Slides.Add($script:pres.Slides.Count+1,12); $s.Background.Fill.ForeColor.RGB=$script:navy
 T $s "TRACEGUARD AI / $section" 0.55 0.28 12.2 0.3 10 $true $script:cyan
 T $s $title 0.55 0.78 12.2 0.62 27 $true $script:white
 if($sub){T $s $sub 0.58 1.43 12 0.48 12 $false $script:muted}
 T $s "TRACEGUARD LAB  |  AP-SOUTH-1  |  SYNTHETIC DATA ONLY" 0.55 7.12 12.2 0.18 8 $false $script:muted
 return $s
}
$s=S "FINAL PRESENTATION" "Evidence-first security for AI-agent workflows" "Temporal authorization | Tenant isolation | Independent resource verification"
T $s "GEMINI REASONS" 0.8 2.55 3.6 0.5 23 $true $cyan
T $s "STRANDS ORCHESTRATES" 4.85 2.55 3.7 0.5 20 $true $white
T $s "AGENTCORE GOVERNS" 9.05 2.55 3.5 0.5 20 $true $green
T $s "A conformance lab that checks what an agent was allowed to do, what actually executed, and what changed." 0.85 4.0 11.5 1.0 23 $false $white
T $s "Project demo | AWS Winter Hackathon | December 2026" 0.85 5.55 10 0.35 14 $false $muted

$s=S "PROBLEM" "A policy decision is not the whole security story" "Three separate questions must agree before we trust an agent workflow."
$xs=@(0.7,4.85,9.0); $heads=@("01  AUTHORIZATION","02  EXECUTION","03  RESOURCE EFFECT"); $bodies=@("Was this principal allowed to perform this action?","Did the tool actually run, or was the request blocked?","Did protected state change exactly as expected?")
for($i=0;$i -lt 3;$i++){B $s $xs[$i] 2.45 3.8 2.15; T $s $heads[$i] ($xs[$i]+0.2) 2.75 3.4 0.4 16 $true $cyan; T $s $bodies[$i] ($xs[$i]+0.2) 3.35 3.3 0.9 16 $false $white}
T $s "TraceGuard correlates evidence across all three layers. Missing logs alone are not proof of an exploit." 0.8 5.25 11.7 0.7 17 $true $muted

$s=S "SOLUTION" "Turn security expectations into repeatable tests" "A controlled harness, a three-state evaluator, and independent resource readback."
B $s 0.8 2.25 7.0 3.7; T $s (@("Synthetic tenants and invoice/refund fixtures","Unique test_id and operation_id for correlation","Gateway decision + Lambda execution evidence","Consistent DynamoDB before/after readback","PASS / FAIL / INCONCLUSIVE verdicts") -join [Environment]::NewLine) 1.15 2.65 6.3 2.9 18 $false $white
B $s 8.25 2.25 4.1 3.7; T $s (@("PASS  |  Expected decision and resource effect agree.","FAIL  |  A prohibited effect or invariant violation is demonstrated.","INCONCLUSIVE  |  Evidence is missing, ambiguous, or uncorrelated.") -join ([Environment]::NewLine+[Environment]::NewLine)) 8.55 2.55 3.5 3.1 14 $false $white

$s=S "ARCHITECTURE" "Gemini thinks. AgentCore governs. Lambda executes." "The model provider and the AWS authorization boundary have different jobs."
$names=@("GEMINI","STRANDS","AGENTCORE GATEWAY","AWS LAMBDA","DYNAMODB"); $roles=@("Reasoning","Orchestration","Authorization + tools","Tool execution","Protected state")
for($i=0;$i -lt 5;$i++){ $x=0.48+($i*2.55); B $s $x 2.65 2.35 1.65; T $s $names[$i] ($x+0.12) 2.95 2.1 0.42 12 $true $cyan; T $s $roles[$i] ($x+0.12) 3.55 2.1 0.45 12 $false $white}
T $s "AgentCore Gateway + Policy Engine remain the enforcement point. Gemini does not grant permissions." 0.8 5.1 11.6 0.65 18 $true $green

$s=S "SECURITY FLOW" "Approval must precede refund execution" "Temporal policy is checked against principal-bound session history."
$labels=@("ISSUE BEFORE APPROVAL","APPROVE OWN INVOICE","ISSUE AFTER APPROVAL","CROSS-TENANT SESSION REUSE"); $states=@("DENY","ALLOW","ALLOW","DENY")
for($i=0;$i -lt 4;$i++){ $y=2.2+($i*0.98); B $s 1.05 $y 10.9 0.78; T $s ([string]($i+1)) 1.3 ($y+0.12) 0.45 0.35 17 $true $cyan; T $s $labels[$i] 2.0 ($y+0.12) 6.8 0.35 16 $true $white; $c=$red;if($states[$i] -eq "ALLOW"){$c=$green}; T $s $states[$i] 9.55 ($y+0.12) 1.7 0.35 16 $true $c }

$s=S "EVIDENCE" "Independent state readback closes the loop" "Every operation is correlated across policy, execution, and the protected resource."
$heads=@("GATEWAY RESPONSE","LAMBDA EVENT","DYNAMODB READBACK"); $bodies=@("Authorization decision","Execution evidence when invoked","Before/after resource state")
for($i=0;$i -lt 3;$i++){ $x=0.75+($i*4.15); B $s $x 2.55 3.85 2.0; T $s $heads[$i] ($x+0.2) 2.9 3.45 0.4 15 $true $cyan; T $s $bodies[$i] ($x+0.2) 3.55 3.35 0.7 15 $false $white}
T $s "Evidence is joined using test_id + operation_id. Denials are supported by explicit Gateway responses, not merely by missing Lambda logs." 0.85 5.1 11.5 0.8 16 $false $muted

$s=S "RESULTS" "9 of 9 expected scenarios passed" "Latest controlled live temporal-conformance run | Synthetic fixtures | ap-south-1"
$nums=@("09","09","00","00"); $labs=@("SCENARIOS","PASS","FAIL","INCONCLUSIVE")
for($i=0;$i -lt 4;$i++){ $x=0.85+($i*3.0); B $s $x 2.45 2.75 1.75; T $s $nums[$i] ($x+0.15) 2.72 2.45 0.75 32 $true $green; T $s $labs[$i] ($x+0.15) 3.65 2.45 0.35 11 $true $white}
T $s "100% evidence completeness | 100% resource-effect agreement | Fixtures reset after test" 0.85 5.0 11.7 0.65 17 $true $cyan
T $s "One controlled run with a small fixed scenario set. Not a statistically generalizable benchmark or universal security guarantee." 0.85 5.8 11.6 0.55 12 $false $muted

$s=S "DASHBOARD" "A clear operator view of the investigation" "Architecture walkthrough + evidence scorecard + scenario-level outcomes."
B $s 0.75 2.25 7.2 3.6; T $s (@("LIVE LOCAL CONSOLE","http://127.0.0.1:8001/dashboard","","PUBLIC SNAPSHOT","https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard") -join [Environment]::NewLine) 1.05 2.7 6.55 2.7 17 $false $white
B $s 8.35 2.25 4.1 3.6; T $s (@("Operator focus","Pipeline stages","Verdict distribution","Scenario evidence","Clear deployment status") -join [Environment]::NewLine) 8.7 2.75 3.4 2.5 16 $false $white

$s=S "AWS DEPLOYMENT" "The security control plane is deployed" "Verified in Asia Pacific (Mumbai), ap-south-1."
B $s 0.8 2.2 7.2 4.0; T $s (@("AgentCore Gateway - READY","AgentCore Policy Engine - ACTIVE / ENFORCE","IAM synthetic tenant principals","Lambda refund tools","DynamoDB TraceGuardInvoices","CloudWatch logs and traces","Private encrypted S3 evidence bucket") -join [Environment]::NewLine) 1.15 2.55 6.5 3.2 16 $false $white
B $s 8.35 2.2 4.0 4.0; T $s (@("RUNTIME STATUS","","NOT DEPLOYED","","AWS currently reports an applied Total Agents quota of zero. Managed Runtime creation waits for AWS quota resolution.") -join [Environment]::NewLine) 8.7 2.55 3.3 3.2 16 $true $cyan

$s=S "DEMO" "A focused three-minute walkthrough" "Tell one coherent story: denied - approved - allowed - independently verified."
B $s 0.9 2.3 11.4 3.8; T $s (@("1. Problem and security gap","2. Architecture and trust boundaries","3. Dashboard: nine controlled scenarios","4. Show pre-approval denial and unchanged state","5. Show approved action and verified state transition","6. Show cross-tenant session isolation","7. State the Runtime quota limitation honestly") -join [Environment]::NewLine) 1.3 2.7 10.5 3.0 18 $false $white

$s=S "CLOSE" "Trustworthy agents need trustworthy evidence" "TraceGuard makes authorization expectations testable, observable, and independently verifiable."
T $s "GEMINI REASONS  |  STRANDS ORCHESTRATES  |  AGENTCORE GOVERNS  |  LAMBDA EXECUTES  |  DYNAMODB VERIFIES" 0.85 3.0 11.7 0.9 17 $true $cyan
T $s "Next milestone: deploy the prepared managed AgentCore Runtime after AWS quota approval." 0.9 4.55 11.5 0.6 18 $false $white

$pres.SaveAs($out)
$pdf = Join-Path $outDir "TraceGuard_AI_Final_Presentation.pdf"
$pres.SaveAs($pdf, 32)
$pres.Close()
$app.Quit()
Write-Output "PRESENTATION_CREATED=$out"



