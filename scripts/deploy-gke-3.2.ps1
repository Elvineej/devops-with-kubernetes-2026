<#
    Exercise 3.2 — Log output + Ping-pong on GKE behind an Ingress.
    Assumes the cluster from 3.1 exists and you are logged in (gcloud auth login).
        powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-3.2.ps1
#>
param(
    [string]$Project = 'sublime-amp-279916',
    [string]$Region  = 'europe-north1',
    [string]$Cluster = 'dwk',
    [string]$Repo    = 'dwk'
)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$reg  = "$Region-docker.pkg.dev/$Project/$Repo"
$env:USE_GKE_GCLOUD_AUTH_PLUGIN = 'True'

function Step($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Run($f,$a) { & $f @a; if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $f $($a -join ' ')" -ForegroundColor Red; exit 1 } }

Run 'gcloud' @('config','set','project',$Project)
Run 'gcloud' @('container','clusters','get-credentials',$Cluster,'--location',$Region)

$images = @(
    @{ Tag = "$reg/ping-pong:gke";         Ctx = 'ping-pong'        },
    @{ Tag = "$reg/log-output-writer:gke"; Ctx = 'log-output/writer'},
    @{ Tag = "$reg/log-output-reader:gke"; Ctx = 'log-output/reader'}
)
foreach ($i in $images) {
    Step "Building and pushing $($i.Tag)"
    Run 'docker' @('build','-t',$i.Tag,(Join-Path $root $i.Ctx))
    Run 'docker' @('push',$i.Tag)
}

Step 'Applying manifests'
$m = Join-Path $root 'gke\exercises\3.2\ingress-all.yaml'
((Get-Content $m -Raw) -replace 'PING_PONG_IMAGE',"$reg/ping-pong:gke" `
  -replace 'LOG_WRITER_IMAGE',"$reg/log-output-writer:gke" `
  -replace 'LOG_READER_IMAGE',"$reg/log-output-reader:gke") | kubectl apply -f -

Step 'Waiting for database and apps'
Run 'kubectl' @('rollout','status','statefulset/ping-pong-postgres','-n','exercises','--timeout=300s')
Run 'kubectl' @('rollout','status','deployment/ping-pong','-n','exercises','--timeout=300s')
Run 'kubectl' @('rollout','status','deployment/log-output','-n','exercises','--timeout=300s')

Step 'Waiting for the Ingress IP and health checks (GKE Ingress can take 3-7 minutes)'
$ip = ''
for ($i=0; $i -lt 90; $i++) {
    $ip = (kubectl get ingress exercises-ingress -n exercises -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>$null)
    if ($ip) { break }
    Start-Sleep -Seconds 10
}
if (-not $ip) { Write-Host 'No Ingress IP yet. Check: kubectl get ingress -n exercises' -ForegroundColor Red; exit 1 }
Write-Host ""; Write-Host "Ingress IP: $ip" -ForegroundColor Green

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
    if (-not $ok) { Write-Host "    $path not healthy yet (GKE Ingress backends can take a few more minutes). Retry: curl http://$ip$path" -ForegroundColor Yellow }
}
Write-Host ""
Write-Host "Ingress is at http://$ip  (/ = Log output, /pingpong = Ping-pong)" -ForegroundColor Green
