<#
    Exercise 3.3 — replace the Ingress with the Gateway API.
    Run exercise 3.2 first (the apps must already be deployed).
        powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-3.3.ps1
#>
param(
    [string]$Project = 'sublime-amp-279916',
    [string]$Region  = 'europe-north1',
    [string]$Cluster = 'dwk'
)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$env:USE_GKE_GCLOUD_AUTH_PLUGIN = 'True'
function Step($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Run($f,$a) { & $f @a; if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $f $($a -join ' ')" -ForegroundColor Red; exit 1 } }

Run 'gcloud' @('config','set','project',$Project)

Step 'Enabling the Gateway API on the cluster (idempotent; may take a few minutes the first time)'
gcloud container clusters update $Cluster --location=$Region --gateway-api=standard --quiet 2>$null

Run 'gcloud' @('container','clusters','get-credentials',$Cluster,'--location',$Region)

Step 'Removing the Ingress (replaced by the Gateway)'
kubectl delete ingress exercises-ingress -n exercises --ignore-not-found 2>$null

Step 'Removing Ingress-only BackendConfig annotations from the Services'
Run 'kubectl' @('annotate','service','ping-pong-svc','log-output-svc','-n','exercises','cloud.google.com/backend-config-')

Step 'Applying the Gateway, HTTPRoute and health-check policies'
Run 'kubectl' @('apply','-f',(Join-Path $root 'gke\exercises\3.3\gateway.yaml'))

Step 'Waiting for the Gateway to get an address (can take 3-7 minutes)'
$ip = ''
for ($i=0; $i -lt 90; $i++) {
    $ip = (kubectl get gateway exercises-gateway -n exercises -o jsonpath='{.status.addresses[0].value}' 2>$null)
    if ($ip) { break }
    Start-Sleep -Seconds 10
}
if (-not $ip) { Write-Host 'No Gateway address yet. Check: kubectl get gateway -n exercises' -ForegroundColor Red; exit 1 }
Write-Host ""; Write-Host "Gateway address: $ip" -ForegroundColor Green

Step 'Polling the endpoints until the backends are healthy'
foreach ($path in @('/','/pingpong')) {
    $ok = $false
    for ($i=0; $i -lt 60; $i++) {
        try {
            $r = Invoke-WebRequest "http://$ip$path" -UseBasicParsing -TimeoutSec 10
            if ($r.StatusCode -eq 200) { Write-Host "    $path -> HTTP 200: $(($r.Content -replace '\s+',' ').Trim())" -ForegroundColor Green; $ok=$true; break }
        } catch { }
        Start-Sleep -Seconds 10
    }
    if (-not $ok) { Write-Host "    $path not healthy yet; give it a few more minutes, then: curl http://$ip$path" -ForegroundColor Yellow }
}
Write-Host ""
Write-Host "Gateway is at http://$ip  (/ = Log output, /pingpong = Ping-pong)" -ForegroundColor Green
