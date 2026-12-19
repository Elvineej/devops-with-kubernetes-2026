<#  Exercises 4.7 / 4.8 / 4.9 — GitOps with ArgoCD.
    PREREQUISITE: the GitHub repo must be readable by ArgoCD. Easiest: make the
    repo public (GitHub > repo Settings > change visibility). The course also
    requires the repo be accessible to user mluukkai.
    powershell -ExecutionPolicy Bypass -File scripts\deploy-gke-argocd.ps1 #>
param([string]$Project='sublime-amp-279916',[string]$Region='europe-north1',[string]$Cluster='dwk')
$ErrorActionPreference='Continue'; $root=Split-Path -Parent $PSScriptRoot
$env:USE_GKE_GCLOUD_AUTH_PLUGIN='True'
function Step($m){Write-Host "==> $m" -ForegroundColor Cyan}
gcloud config set project $Project | Out-Null
gcloud container clusters get-credentials $Cluster --location $Region 2>$null

Step 'Installing ArgoCD'
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
Step 'Waiting for the ArgoCD server'
kubectl rollout status deployment/argocd-server -n argocd --timeout=300s

Step 'Applying the ArgoCD Application definitions (4.7 log-output, 4.8 project, 4.9 staging/production)'
kubectl apply -f (Join-Path $root 'argocd')

Step 'Applications'
kubectl get applications -n argocd
Write-Host ""
Write-Host "ArgoCD admin password:" -ForegroundColor Green
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' 2>$null | ForEach-Object { [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($_)) }
Write-Host ""
Write-Host "If an Application shows 'Unknown/ComparisonError' about repo access, the repo is private - make it public and the sync will proceed." -ForegroundColor Yellow
Write-Host "Open the ArgoCD UI with: kubectl port-forward svc/argocd-server -n argocd 8080:443  (then https://localhost:8080, user admin)" -ForegroundColor Green
