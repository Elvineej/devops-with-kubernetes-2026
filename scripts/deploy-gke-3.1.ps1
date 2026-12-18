<#
    Exercise 3.1 — deploy Ping-pong to GKE with a LoadBalancer.

    Prerequisite (run once, interactively, first):
        gcloud auth login

    Then:
        powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-3.1.ps1
#>
param(
    [string]$Project = 'sublime-amp-279916',
    [string]$Region  = 'europe-north1',
    [string]$Cluster = 'dwk',
    [string]$Repo     = 'dwk'
)

$ErrorActionPreference = 'Continue'
$root  = Split-Path -Parent $PSScriptRoot
$image = "$Region-docker.pkg.dev/$Project/$Repo/ping-pong:gke"

function Step($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Run($file, $arguments) {
    & $file @arguments
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $file $($arguments -join ' ')" -ForegroundColor Red; exit 1 }
}

Step "Using project $Project in $Region"
Run 'gcloud' @('config','set','project',$Project)

Step 'Enabling APIs (fails here if billing is not linked to the project)'
Run 'gcloud' @('services','enable','container.googleapis.com','artifactregistry.googleapis.com')

Step 'Ensuring the gke auth plugin is present'
gcloud components install gke-gcloud-auth-plugin --quiet 2>$null
$env:USE_GKE_GCLOUD_AUTH_PLUGIN = 'True'

Step 'Creating the Artifact Registry repository (ok if it already exists)'
gcloud artifacts repositories create $Repo --repository-format=docker --location=$Region --description="DWK images" 2>$null

Step 'Creating the Autopilot cluster (this takes several minutes)'
gcloud container clusters describe $Cluster --location=$Region 2>$null 1>$null
if ($LASTEXITCODE -ne 0) {
    Run 'gcloud' @('container','clusters','create-auto',$Cluster,'--location',$Region)
} else {
    Write-Host '    cluster already exists' -ForegroundColor DarkGray
}

Step 'Fetching cluster credentials'
Run 'gcloud' @('container','clusters','get-credentials',$Cluster,'--location',$Region)

Step 'Configuring Docker auth for Artifact Registry'
Run 'gcloud' @('auth','configure-docker',"$Region-docker.pkg.dev",'--quiet')

Step "Building and pushing $image"
Run 'docker' @('build','-t',$image,(Join-Path $root 'ping-pong'))
Run 'docker' @('push',$image)

Step 'Applying the Ping-pong manifests'
$manifest = Join-Path $root 'gke\exercises\3.1\ping-pong-gke.yaml'
(Get-Content $manifest -Raw) -replace 'PING_PONG_IMAGE', $image | kubectl apply -f -

Step 'Waiting for the database and app to roll out'
Run 'kubectl' @('rollout','status','statefulset/ping-pong-postgres','-n','exercises','--timeout=300s')
Run 'kubectl' @('rollout','status','deployment/ping-pong','-n','exercises','--timeout=300s')

Step 'Waiting for the LoadBalancer external IP (can take a couple of minutes)'
$ip = ''
for ($i = 0; $i -lt 60; $i++) {
    $ip = (kubectl get svc ping-pong-lb -n exercises -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>$null)
    if ($ip) { break }
    Start-Sleep -Seconds 5
}
if (-not $ip) { Write-Host 'No external IP yet. Check: kubectl get svc ping-pong-lb -n exercises' -ForegroundColor Red; exit 1 }

Write-Host ''
Write-Host "LoadBalancer IP: $ip" -ForegroundColor Green
Step "Testing http://$ip/pingpong"
try {
    $r = Invoke-WebRequest "http://$ip/pingpong" -UseBasicParsing -TimeoutSec 20
    Write-Host "    HTTP $($r.StatusCode): $($r.Content)" -ForegroundColor Green
    Write-Host ''
    Write-Host "SUCCESS. Ping-pong is live on GKE at http://$ip/pingpong" -ForegroundColor Green
} catch {
    Write-Host "    Request failed: $($_.Exception.Message)" -ForegroundColor Yellow
    Write-Host "    The IP may need another minute. Retry: curl http://$ip/pingpong"
}
Write-Host ''
Write-Host "When you are done with GKE for now, delete the cluster to stop spending credits:" -ForegroundColor Yellow
Write-Host "    gcloud container clusters delete $Cluster --location=$Region --quiet"
