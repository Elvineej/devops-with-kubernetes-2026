<#  Exercise 4.4 — Argo Rollouts canary for Ping-pong with a CPU AnalysisTemplate.
    Needs the exercises namespace from 3.2 (ping-pong + its DB) already deployed.
    powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-4.4.ps1 #>
param([string]$Project='sublime-amp-279916',[string]$Region='europe-north1',[string]$Cluster='dwk')
$ErrorActionPreference='Continue'; $root=Split-Path -Parent $PSScriptRoot
$env:USE_GKE_GCLOUD_AUTH_PLUGIN='True'
function Step($m){Write-Host "==> $m" -ForegroundColor Cyan}
gcloud config set project $Project | Out-Null
gcloud container clusters get-credentials $Cluster --location $Region 2>$null

Step 'Installing Argo Rollouts'
kubectl create namespace argo-rollouts --dry-run=client -o yaml | kubectl apply -f -
kubectl apply --server-side --force-conflicts -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
Step 'Waiting for the Argo Rollouts controller'
kubectl rollout status deployment/argo-rollouts -n argo-rollouts --timeout=240s

Step 'Installing Prometheus (prometheus-community/prometheus as release "prom" in monitoring)'
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts 2>$null
helm repo update 2>$null
helm upgrade --install prom prometheus-community/prometheus --namespace monitoring --create-namespace --wait --timeout 15m --set prometheus-node-exporter.enabled=false --set prometheus-pushgateway.enabled=false --set server.persistentVolume.enabled=false

Step 'Replacing the ping-pong Deployment with a Rollout + AnalysisTemplate'
kubectl delete deployment ping-pong -n exercises --ignore-not-found
kubectl apply -f (Join-Path $root 'chapter5\canary\analysistemplate.yaml')
kubectl apply -f (Join-Path $root 'chapter5\canary\rollout.yaml')
kubectl wait --for=condition=Available rollout/ping-pong -n exercises --timeout=180s
Step 'Rollout status'
kubectl get rollout ping-pong -n exercises -o wide
kubectl get pods -n exercises -l app=ping-pong
Write-Host ""
Write-Host "Argo Rollouts canary is configured. To watch a canary roll, change the image tag and re-apply the rollout," -ForegroundColor Green
Write-Host "then: kubectl get rollout ping-pong -n exercises -w" -ForegroundColor Green
