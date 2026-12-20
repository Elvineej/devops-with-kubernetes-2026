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
    Soft 'k3d' @('cluster','create',$ClusterName,'--agents','2','--wait')
} else {
    Write-Host "   cluster $ClusterName already present" -ForegroundColor DarkGray
}
kubectl config use-context "k3d-$ClusterName" 2>$null 1>$null
kubectl get namespace exercises 2>$null 1>$null
if ($LASTEXITCODE -ne 0) { Soft 'kubectl' @('create','namespace','exercises') }

# ---------- 5.2 / 5.3 : Istio (sidecar / demo profile — reliable on k3d) ----------
Step "Installing Istio (demo profile, sidecar mode) [5.2]"
if (Get-Command istioctl -ErrorAction SilentlyContinue) {
    Soft 'istioctl' @('install','--set','profile=demo','--skip-confirmation')
    Soft 'kubectl' @('label','namespace','exercises','istio-injection=enabled','--overwrite')
    Step "Installing Kiali + Prometheus addons"
    $addons = 'https://raw.githubusercontent.com/istio/istio/release-1.24/samples/addons'
    Soft 'kubectl' @('apply','-f',"$addons/prometheus.yaml")
    Soft 'kubectl' @('apply','-f',"$addons/kiali.yaml")
} else {
    Write-Host "   istioctl not found - install from https://istio.io/latest/docs/setup/getting-started/" -ForegroundColor Yellow
}

Step "Building the greeter image and importing it into k3d [5.3]"
Soft 'docker' @('build','-t','greeter:local',(Join-Path $root 'greeter'))
Soft 'docker' @('tag','greeter:local','dev.local/greeter:local')
Soft 'k3d' @('image','import','greeter:local','-c',$ClusterName)
Soft 'k3d' @('image','import','dev.local/greeter:local','-c',$ClusterName)

Step "Deploying the greeter (v1/v2)"
(Get-Content (Join-Path $root 'greeter\manifests\greeter.yaml')) `
    -replace 'image:\s*\S*greeter\S*','image: greeter:local' |
    kubectl apply -n exercises -f - 2>$null
if ($LASTEXITCODE -ne 0){ Write-Host "   (greeter apply reported a problem)" -ForegroundColor Yellow }
# the HTTPRoute in that file is ambient-only; remove it so it doesn't confuse Kiali
Soft 'kubectl' @('delete','httproute','greeter','-n','exercises','--ignore-not-found')

Step "Injecting sidecars into the greeter (restart after labelling the namespace)"
Soft 'kubectl' @('rollout','restart','deployment/greeter-dep-v1','deployment/greeter-dep-v2','-n','exercises')

Step "Applying the Istio 75/25 split + ingress + traffic generator [5.3]"
Soft 'kubectl' @('apply','-f',(Join-Path $root 'istio\greeter-istio.yaml'))

# ---------- 5.6 / 5.7 : Knative ----------
Step "Installing Knative Serving + Kourier [5.6]"
$kn = 'https://github.com/knative/serving/releases/download/knative-v1.16.0'
Soft 'kubectl' @('apply','-f',"$kn/serving-crds.yaml")
Start-Sleep -Seconds 5
Soft 'kubectl' @('apply','-f',"$kn/serving-core.yaml")
Soft 'kubectl' @('apply','-f','https://github.com/knative/net-kourier/releases/download/knative-v1.16.0/kourier.yaml')
# patch via a file so PowerShell quoting can't mangle the JSON
$patchFile = Join-Path $env:TEMP 'kn-net-patch.json'
Set-Content -Path $patchFile -Value '{"data":{"ingress-class":"kourier.ingress.networking.knative.dev"}}' -NoNewline -Encoding ascii
Soft 'kubectl' @('patch','configmap/config-network','--namespace','knative-serving','--type','merge','--patch-file',$patchFile)
Soft 'kubectl' @('apply','-f',"$kn/serving-default-domain.yaml")

Step "Waiting for the Knative control plane to be ready (webhook etc.)"
Soft 'kubectl' @('wait','--for=condition=Available','deployment','--all','-n','knative-serving','--timeout=240s')

Step "Deploying the greeter as a Knative Service [5.6/5.7]"
Soft 'kubectl' @('apply','-f',(Join-Path $root 'knative\greeter-ksvc.yaml'))

Step "Status"
kubectl get pods -n exercises 2>$null
kubectl get ksvc -A 2>$null

Write-Host ""
Write-Host "SCREENSHOTS TO TAKE:" -ForegroundColor Green
Write-Host "  5.2  ->  istioctl dashboard kiali   (Graph view, namespace 'exercises' - the traffic generator keeps it live)" -ForegroundColor Green
Write-Host "  5.3  ->  same Kiali graph, showing the greeter 75/25 split between v1 and v2" -ForegroundColor Green
Write-Host "  5.6  ->  kubectl get ksvc -n exercises   (greeter Ready=True + URL; watch pods scale to zero then cold-start)" -ForegroundColor Green
Write-Host "  5.7  ->  curl the ksvc URL and capture the response + the pod scaling up from zero" -ForegroundColor Green
Write-Host ""
Write-Host "Reach the Knative URL locally with:  kubectl port-forward -n kourier-system svc/kourier 8080:80" -ForegroundColor Green
Write-Host "then curl -H 'Host: <ksvc-host>' http://localhost:8080  (get <ksvc-host> from 'kubectl get ksvc')" -ForegroundColor Green
Write-Host ""
Write-Host "Save each image under docs/ (e.g. docs/5.2-kiali.png) and commit it, then submit the /tree/<n> link." -ForegroundColor Green
