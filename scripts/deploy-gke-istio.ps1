<#  Exercises 5.2 / 5.3 — Istio ambient service mesh + Kiali.
    NOTE: Istio ambient (its CNI/ztunnel) may not run on GKE Autopilot. If the
    install fails on Autopilot, run these exercises on a Standard GKE cluster or
    a local k3d cluster. These exercises are submitted as Kiali SCREENSHOTS.
    Requires istioctl (https://istio.io/latest/docs/ambient/getting-started/).
    powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-istio.ps1 #>
param([string]$Project='sublime-amp-279916',[string]$Region='europe-north1',[string]$Cluster='dwk')
$ErrorActionPreference='Continue'; $root=Split-Path -Parent $PSScriptRoot
$env:USE_GKE_GCLOUD_AUTH_PLUGIN='True'
function Step($m){Write-Host "==> $m" -ForegroundColor Cyan}
gcloud config set project $Project | Out-Null
gcloud container clusters get-credentials $Cluster --location $Region 2>$null

if (-not (Get-Command istioctl -ErrorAction SilentlyContinue)) {
  Write-Host "istioctl not found. Install it first: https://istio.io/latest/docs/ambient/getting-started/" -ForegroundColor Red
  Write-Host "Then re-run this script." -ForegroundColor Red
  exit 1
}

Step 'Installing Istio in ambient mode'
istioctl install --set profile=ambient --skip-confirmation

Step 'Enabling ambient on the default namespace and deploying the hello app (5.3)'
kubectl label namespace default istio.io/dataplane-mode=ambient --overwrite
kubectl apply -f (Join-Path $root 'istio\hello.yaml')
kubectl rollout status deployment/hello-dep -n default --timeout=180s

Write-Host ""
Write-Host "5.2: follow the Istio sample-app walkthrough and capture the Kiali graph." -ForegroundColor Green
Write-Host "5.3: apply istio\hello-canary.yaml, generate traffic, and capture the 75/25 split in Kiali:" -ForegroundColor Green
Write-Host "   kubectl apply -f istio\hello-canary.yaml" -ForegroundColor Green
Write-Host "Install Prometheus + Kiali per the course material, then: istioctl dashboard kiali" -ForegroundColor Green
