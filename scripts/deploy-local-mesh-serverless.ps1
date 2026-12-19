<#
    Chapter 6 on LOCAL k3d — exercises 5.2, 5.3, 5.6, 5.7 in one run.

    Istio ambient will NOT run on GKE Autopilot, and Knative is written for k3d
    in the course, so these four belong on a local k3d cluster. This script does
    the lot, then tells you exactly what to screenshot.

    Needs on your PC: docker, k3d, kubectl, istioctl, and the kn CLI (for 5.7).
    Run from the repo root:
        powershell -ExecutionPolicy Bypass -File scripts\deploy-local-mesh-serverless.ps1

    It is best-effort: each step soft-fails and the script keeps going, so a
    missing tool or a slow pull does not abort the rest. Re-run it after fixing
    whatever a yellow line flags.
#>
param([string]$ClusterName='dwk')
$ErrorActionPreference='Continue'
$root = Split-Path -Parent $PSScriptRoot
function Step($m){ Write-Host "==> $m" -ForegroundColor Cyan }
function Soft($f,$a){ & $f @a; if ($LASTEXITCODE -ne 0){ Write-Host "   (step reported a problem, continuing)" -ForegroundColor Yellow } }

Step "Ensuring a k3d cluster called $ClusterName exists"
k3d cluster list $ClusterName 2>$null 1>$null
if ($LASTEXITCODE -ne 0) {
    Soft 'k3d' @('cluster','create',$ClusterName,'-p','8081:80@loadbalancer','--agents','2')
} else {
    Write-Host "   cluster $ClusterName already present" -ForegroundColor DarkGray
}
kubectl config use-context "k3d-$ClusterName" 2>$null 1>$null
Soft 'kubectl' @('create','namespace','exercises','--dry-run=client','-o','yaml')
kubectl apply -f - 2>$null <<'NS'
apiVersion: v1
kind: Namespace
metadata: { name: exercises }
NS

# ---------- 5.2 / 5.3 : Istio ambient + Kiali ----------
Step "Installing Istio (ambient) [5.2]"
if (Get-Command istioctl -ErrorAction SilentlyContinue) {
    Soft 'istioctl' @('install','--set','profile=ambient','--skip-confirmation')
    Soft 'kubectl' @('label','namespace','exercises','istio.io/dataplane-mode=ambient','--overwrite')
    Step "Installing Kiali + Prometheus addons"
    $addons = 'https://raw.githubusercontent.com/istio/istio/release-1.24/samples/addons'
    Soft 'kubectl' @('apply','-f',"$addons/prometheus.yaml")
    Soft 'kubectl' @('apply','-f',"$addons/kiali.yaml")
} else {
    Write-Host "   istioctl not found - install from https://istio.io/latest/docs/setup/getting-started/" -ForegroundColor Yellow
}

Step "Building the greeter image and importing it into k3d [5.3]"
Soft 'docker' @('build','-t','greeter:local',(Join-Path $root 'greeter'))
Soft 'k3d' @('image','import','greeter:local','-c',$ClusterName)

Step "Deploying the greeter (v1/v2 + 75/25 split)"
# use the local image tag
(Get-Content (Join-Path $root 'greeter\manifests\greeter.yaml')) `
    -replace 'image:\s*\S*greeter\S*','image: greeter:local' |
    kubectl apply -n exercises -f - 2>$null
if ($LASTEXITCODE -ne 0){ Write-Host "   (greeter apply reported a problem)" -ForegroundColor Yellow }

Step "Deploying the hello + canary demo"
Soft 'kubectl' @('apply','-f',(Join-Path $root 'istio\hello.yaml'))
Soft 'kubectl' @('apply','-f',(Join-Path $root 'istio\hello-canary.yaml'))

# ---------- 5.6 / 5.7 : Knative ----------
Step "Installing Knative Serving + Kourier [5.6]"
$kn = 'https://github.com/knative/serving/releases/download/knative-v1.16.0'
Soft 'kubectl' @('apply','-f',"$kn/serving-crds.yaml")
Soft 'kubectl' @('apply','-f',"$kn/serving-core.yaml")
Soft 'kubectl' @('apply','-f','https://github.com/knative/net-kourier/releases/download/knative-v1.16.0/kourier.yaml')
Soft 'kubectl' @('patch','configmap/config-network','--namespace','knative-serving','--type','merge','--patch','{"data":{"ingress-class":"kourier.ingress.networking.knative.dev"}}')
# sslip.io magic DNS so URLs resolve
Soft 'kubectl' @('apply','-f',"$kn/serving-default-domain.yaml")

Step "Deploying the Ping-pong Knative Service [5.7]"
Soft 'kubectl' @('apply','-f',(Join-Path $root 'gke\exercises\5.7-serverless\pingpong-ksvc.yaml'))

Step "Status"
kubectl get pods -n exercises 2>$null
kubectl get ksvc -A 2>$null

Write-Host ""
Write-Host "SCREENSHOTS TO TAKE:" -ForegroundColor Green
Write-Host "  5.2/5.3  ->  istioctl dashboard kiali   (generate traffic, capture the graph showing the greeter 75/25 split)" -ForegroundColor Green
Write-Host "  5.6      ->  kubectl get ksvc -A         (show the Knative Service Ready=True, and the scaled-to-zero / scale-up)" -ForegroundColor Green
Write-Host "  5.7      ->  curl the ksvc URL from 'kubectl get ksvc', capture the pong response + the pod scaling up from zero" -ForegroundColor Green
Write-Host ""
Write-Host "Save each image under docs/ (e.g. docs/5.2-kiali.png) and commit it, then submit the /tree/<n> link." -ForegroundColor Green
