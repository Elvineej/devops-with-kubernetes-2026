<#  Exercise 3.4 — add the /pingpong -> / rewrite to the Gateway route.
    Run after 3.3.  powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-3.4.ps1 #>
param([string]$Project='sublime-amp-279916',[string]$Region='europe-north1',[string]$Cluster='dwk')
$ErrorActionPreference='Continue'; $root=Split-Path -Parent $PSScriptRoot
$env:USE_GKE_GCLOUD_AUTH_PLUGIN='True'
function Step($m){Write-Host "==> $m" -ForegroundColor Cyan}
gcloud config set project $Project | Out-Null
gcloud container clusters get-credentials $Cluster --location $Region 2>$null
Step 'Applying the rewritten route'
kubectl apply -f (Join-Path $root 'gke\exercises\3.3\httproute-rewrite.yaml')
$ip = (kubectl get gateway exercises-gateway -n exercises -o jsonpath='{.status.addresses[0].value}' 2>$null)
Write-Host "Gateway address: $ip" -ForegroundColor Green
Step 'Waiting for the rewrite to take effect, then testing /pingpong'
$ok=$false
for ($i=0;$i -lt 40;$i++){
  try { $r=Invoke-WebRequest "http://$ip/pingpong" -UseBasicParsing -TimeoutSec 10
        if ($r.StatusCode -eq 200 -and $r.Content -match '^pong') { Write-Host "    /pingpong -> HTTP 200: $($r.Content)" -ForegroundColor Green; $ok=$true; break } } catch {}
  Start-Sleep -Seconds 10 }
try { $h=Invoke-WebRequest "http://$ip/" -UseBasicParsing -TimeoutSec 10; Write-Host "    / -> HTTP 200: $(($h.Content -replace '\s+',' ').Trim())" -ForegroundColor Green } catch {}
if ($ok) { Write-Host "SUCCESS. /pingpong is rewritten to / and Ping-pong answers it." -ForegroundColor Green }
else { Write-Host "Rewrite applied; /pingpong not confirmed yet - give it a minute and: curl http://$ip/pingpong" -ForegroundColor Yellow }
