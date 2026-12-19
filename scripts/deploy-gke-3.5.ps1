# Exercise 3.5: deploy the todo project to the existing GKE cluster.
param(
    [string]$Project = 'sublime-amp-279916',
    [string]$Region = 'europe-north1',
    [string]$Cluster = 'dwk',
    [string]$Repository = 'dwk',
    [string]$Tag = '3.5',
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sdkBin = Join-Path $env:LOCALAPPDATA 'Google\Cloud SDK\google-cloud-sdk\bin'
if (Test-Path $sdkBin) { $env:PATH = "$sdkBin;$env:PATH" }
$env:USE_GKE_GCLOUD_AUTH_PLUGIN = 'True'

function Run([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed with exit code $LASTEXITCODE" }
}

Run 'gcloud' @('config', 'set', 'project', $Project)
Run 'gcloud' @('container', 'clusters', 'get-credentials', $Cluster, '--location', $Region)
$registry = "$Region-docker.pkg.dev/$Project/$Repository"

if (-not $SkipBuild) {
    Run 'gcloud' @('auth', 'configure-docker', "$Region-docker.pkg.dev", '--quiet')
    foreach ($app in @('todo-app', 'todo-backend', 'todo-cron')) {
        $image = "${registry}/${app}:$Tag"
        Run 'docker' @('build', '-t', $image, (Join-Path $root $app))
        Run 'docker' @('push', $image)
    }
}

kubectl create namespace project --dry-run=client -o yaml | kubectl apply -f -
if ($LASTEXITCODE -ne 0) { throw 'Could not create the project namespace' }
if (-not (kubectl get secret todo-postgres-secret -n project --ignore-not-found -o name)) {
    $bytes = New-Object byte[] 24
    [Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
    $password = [Convert]::ToBase64String($bytes)
    Run 'kubectl' @('create', 'secret', 'generic', 'todo-postgres-secret', '-n', 'project',
        '--from-literal=POSTGRES_DB=todos', '--from-literal=POSTGRES_USER=todos',
        "--from-literal=POSTGRES_PASSWORD=$password")
}

# The committed Secret is a placeholder. Preserve the live random password.
# The backup CronJob belongs to exercise 3.10 and is applied separately.
$yaml = kubectl kustomize (Join-Path $root 'gke\project\base') | Out-String
if ($LASTEXITCODE -ne 0) { throw 'Kustomize build failed' }
$documents = $yaml -split '(?m)^---\s*$' | Where-Object { $_ -notmatch '(?m)^kind:\s*Secret\s*$' }
$manifest = ($documents -join "`n---`n").Replace('PROJECT_ID', $Project).Replace(':latest', ":$Tag")
$manifest | kubectl apply -n project -f -
if ($LASTEXITCODE -ne 0) { throw 'Kubernetes apply failed' }

Run 'kubectl' @('rollout', 'status', 'statefulset/todo-postgres', '-n', 'project', '--timeout=300s')
Run 'kubectl' @('rollout', 'status', 'deployment/todo-backend', '-n', 'project', '--timeout=300s')
Run 'kubectl' @('rollout', 'status', 'deployment/todo-app', '-n', 'project', '--timeout=300s')
Run 'kubectl' @('get', 'ingress', 'project-ingress', '-n', 'project')
