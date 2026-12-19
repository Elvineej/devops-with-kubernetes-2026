<#
    Exercises 5.2 + 5.3 in one run — Istio ambient mesh + the greeter.
    Builds and deploys the greeter, the hello/canary demo, and wires the
    Log output reader to show the greeting. Grab the Kiali graphs for the
    submissions.

    IMPORTANT: Istio ambient (istio-cni + ztunnel) often will NOT install on a
    GKE *Autopilot* cluster because it needs privileged node components. If the
    Istio step fails, do the mesh exercises on a Standard GKE cluster or your
    local k3d (the course material is written for k3d). The greeter build/deploy
    below works regardless.

    Needs: istioctl installed, and the exercises namespace (log-output +
    ping-pong) already deployed (exercise 3.2).
        powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-mesh.ps1
#>
param(
    [string]$Project='sublime-amp-279916',
    [string]$Region='europe-north1',
    [string]$Cluster='dwk',
    [string]$Repo='dwk'
)
$ErrorActionPreference='Continue'
$root = Split-Path -Parent $PSScriptRoot
$reg  = "$Region-docker.pkg.dev/$Project/$Repo"
$env:USE_GKE_GCLOUD_AUTH_PLUGIN='True'
function Step($m){ Write-Host "==> $m" -ForegroundColor Cyan }
function Soft($f,$a){ & $f @a; if ($LASTEXITCODE -ne 0){ Write-Host "   (step reported a problem, continuing)" -ForegroundColor Yellow } }

gcloud config set project $Project | Out-Null
gcloud container clusters get-credentials $Cluster --location $Region 2>$null
Soft 'gcloud' @('auth','configure-docker',"$Region-docker.pkg.dev",'--quiet')

Step 'Building and pushing the greeter image'
Soft 'docker' @('build','-t',"$reg/greeter:gke",(Join-Path $root 'greeter'))
Soft 'docker' @('push',"$reg/greeter:gke")

Step 'Installing Istio (ambient profile)'
if (Get-Command istioctl -ErrorAction SilentlyContinue) {
    istioctl install --set profile=ambient --skip-confirmation
    if ($LASTEXITCODE -ne 0) {
        Write-Host "   Istio install failed - likely GKE Autopilot. Do 5.2/5.3 on a Standard cluster or k3d." -ForegroundColor Yellow
    } else {
        kubectl label namespace exercises istio.io/dataplane-mode=ambient --overwrite
        kubectl label namespace default   istio.io/dataplane-mode=ambient --overwrite
    }
} else {
    Write-Host "   istioctl not found - install it: https://istio.io/latest/docs/ambient/getting-started/" -ForegroundColor Yellow
}

Step 'Deploying the greeter (v1/v2 + 75/25 split) [exercise 5.3]'
Soft 'kubectl' @('apply','-f',(Join-Path $root 'greeter\manifests\greeter.yaml'))

Step 'Wiring the Log output reader to show the greeting'
Soft 'kubectl' @('set','env','deployment/log-output','GREETER_URL=http://greeter-svc','-c','reader','-n','exercises')

Step 'Deploying the hello app + canary demo [exercise 5.2/5.3 reference]'
Soft 'kubectl' @('apply','-f',(Join-Path $root 'istio\hello.yaml'))
Soft 'kubectl' @('apply','-f',(Join-Path $root 'istio\hello-canary.yaml'))

Step 'Status'
kubectl get pods -n exercises -l app=greeter 2>$null
kubectl get httproute -n exercises 2>$null
Write-Host ""
Write-Host "For the screenshots: install Kiali + Prometheus per the course, then:" -ForegroundColor Green
Write-Host "   istioctl dashboard kiali" -ForegroundColor Green
Write-Host "Generate traffic to the Log output app and the hello app, and capture the Kiali graphs" -ForegroundColor Green
Write-Host "showing the greeter 75/25 split (5.3) and the hello mesh (5.2)." -ForegroundColor Green
