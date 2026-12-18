<#
    Builds, deploys and verifies the DevOps with Kubernetes applications
    against the existing local k3d cluster (k3s-default).

    Usage:  powershell -ExecutionPolicy Bypass -File scripts\verify.ps1
#>

$ErrorActionPreference = 'Stop'
$cluster = 'k3s-default'
$node    = 'k3d-k3s-default-agent-0'
$root    = Split-Path -Parent $PSScriptRoot
$failures = New-Object System.Collections.Generic.List[string]

function Step($message) { Write-Host "==> $message" -ForegroundColor Cyan }
function Pass($message) { Write-Host "    PASS $message" -ForegroundColor Green }
function Fail($message) { Write-Host "    FAIL $message" -ForegroundColor Red; $failures.Add($message) }

# Native commands write progress to stderr, which PowerShell turns into a
# terminating error while $ErrorActionPreference is 'Stop'. Run them with the
# preference relaxed and judge them by their exit code instead.
function Invoke-Native($file, $arguments) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & $file @arguments 2>&1 | Out-String
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
    return [pscustomobject]@{ Output = $output; ExitCode = $code }
}

function Invoke-Checked($file, $arguments) {
    $result = Invoke-Native $file $arguments
    if ($result.ExitCode -ne 0) { throw "$file $($arguments -join ' ') failed:`n$($result.Output)" }
    return $result.Output
}

# ---------------------------------------------------------------- unit tests
Step 'Unit tests'
foreach ($suite in @('log-output/writer', 'log-output/reader', 'ping-pong', 'todo-app')) {
    $result = Invoke-Native 'python' @('-m', 'unittest', 'discover', '-s', (Join-Path $root $suite))
    if ($result.ExitCode -eq 0) { Pass "$suite" } else { Fail "$suite unit tests:`n$($result.Output)" }
}

# ------------------------------------------------------------------- images
$images = @(
    @{ Tag = 'log-output-writer:1.10'; Context = 'log-output/writer' },
    @{ Tag = 'log-output-reader:1.11'; Context = 'log-output/reader' },
    @{ Tag = 'ping-pong:1.11';         Context = 'ping-pong'         },
    @{ Tag = 'todo-app:1.13';          Context = 'todo-app'          }
)
foreach ($image in $images) {
    Step "Building $($image.Tag)"
    Invoke-Checked 'docker' @('build', '-t', $image.Tag, (Join-Path $root $image.Context)) | Out-Null
    Pass "built $($image.Tag)"
}

Step 'Importing images into the cluster'
Invoke-Checked 'k3d' (@('image', 'import', '-c', $cluster) + ($images | ForEach-Object { $_.Tag })) | Out-Null
Pass 'images imported'

# ------------------------------------------------------- persistent volumes
Step 'Preparing persistent volume directories on the node'
Invoke-Checked 'docker' @('exec', $node, 'mkdir', '-p', '/tmp/kube', '/tmp/kube-todo-image') | Out-Null
Invoke-Checked 'docker' @('exec', $node, 'chmod', '777', '/tmp/kube', '/tmp/kube-todo-image') | Out-Null
Pass 'node directories ready'

# ---------------------------------------------------------------- manifests
Step 'Applying manifests'
foreach ($path in @('manifests', 'log-output/manifests', 'ping-pong/manifests', 'todo-app/manifests')) {
    Invoke-Checked 'kubectl' @('apply', '-f', (Join-Path $root $path)) | Out-Null
}
Pass 'manifests applied'

Step 'Waiting for rollouts'
foreach ($deployment in @('log-output', 'ping-pong', 'todo-app')) {
    Invoke-Checked 'kubectl' @('rollout', 'restart', "deployment/$deployment") | Out-Null
}
foreach ($deployment in @('log-output', 'ping-pong', 'todo-app')) {
    Invoke-Checked 'kubectl' @('rollout', 'status', "deployment/$deployment", '--timeout=180s') | Out-Null
    Pass "$deployment rolled out"
}

# ----------------------------------------------------------- HTTP utilities
function Use-PortForward($target, $localPort, $remotePort, [scriptblock]$body) {
    $process = Start-Process -FilePath 'kubectl' -PassThru -WindowStyle Hidden `
        -ArgumentList @('port-forward', $target, "${localPort}:${remotePort}")
    try {
        for ($attempt = 0; $attempt -lt 30; $attempt++) {
            Start-Sleep -Milliseconds 400
            try { Invoke-WebRequest "http://127.0.0.1:$localPort/" -UseBasicParsing -TimeoutSec 2 | Out-Null; break }
            catch [System.Net.WebException] { if ($_.Exception.Response) { break } }
            catch { }
        }
        & $body
    } finally {
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
    }
}

function Get-Body($url) {
    try {
        return (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 10).Content
    } catch {
        return "REQUEST FAILED: $($_.Exception.Message)"
    }
}

function Get-Response($url, $timeout = 30) {
    try {
        return Invoke-WebRequest $url -UseBasicParsing -TimeoutSec $timeout
    } catch {
        return $null
    }
}

# ------------------------------------------------------- exercise 1.10/1.11
Step 'Exercise 1.10 — writer and reader share a file'
# A deployment's label selector also matches pods left over from superseded
# ReplicaSets, so address the pod belonging to the current template.
function Get-CurrentPod($app) {
    $hash = (Invoke-Checked 'kubectl' @('get', 'rs', '-l', "app=$app",
        '-o', 'jsonpath={.items[?(@.spec.replicas>0)].metadata.labels.pod-template-hash}')).Trim()
    if (-not $hash) { throw "no active ReplicaSet for app=$app" }
    return (Invoke-Checked 'kubectl' @('get', 'pods', '-l', "app=$app,pod-template-hash=$hash",
        '--field-selector=status.phase=Running',
        '-o', 'jsonpath={.items[0].metadata.name}')).Trim()
}

$logOutputPod = Get-CurrentPod 'log-output'
Pass "current log-output pod: $logOutputPod"
$writerLogs = Invoke-Checked 'kubectl' @('logs', $logOutputPod, '-c', 'writer', '--tail=3')
if ($writerLogs -match '\d{4}-\d{2}-\d{2}T[\d:.]+Z: [0-9a-f-]{36}') {
    Pass 'writer logs timestamped identifier'
} else {
    Fail "writer logs unexpected:`n$writerLogs"
}

Use-PortForward 'service/log-output-svc' 18080 80 {
    $body = Get-Body 'http://127.0.0.1:18080/'
    if ($body -match '(?s)^\d{4}-\d{2}-\d{2}T[\d:.]+Z: [0-9a-f-]{36}\.\s+Ping / Pongs: \d+') {
        Pass "reader serves: $($body -replace '\s+', ' ')"
    } else {
        Fail "reader response unexpected: $body"
    }
}

Step 'Exercise 1.11 — ping-pong persists the counter into the volume'
$before = 0
Use-PortForward 'service/log-output-svc' 18080 80 {
    $script:before = [int]((Get-Body 'http://127.0.0.1:18080/') -split 'Ping / Pongs: ')[-1].Trim()
}
Use-PortForward 'service/ping-pong-svc' 18081 80 {
    $responses = 1..3 | ForEach-Object { Get-Body 'http://127.0.0.1:18081/pingpong' }
    $numbers = $responses | ForEach-Object { [int]($_ -replace 'pong ', '') }
    if (($numbers[1] - $numbers[0]) -eq 1 -and ($numbers[2] - $numbers[1]) -eq 1) {
        Pass "ping-pong counted: $($responses -join ', ')"
    } else {
        Fail "ping-pong counter not sequential: $($responses -join ', ')"
    }
}
Use-PortForward 'service/log-output-svc' 18080 80 {
    $after = [int]((Get-Body 'http://127.0.0.1:18080/') -split 'Ping / Pongs: ')[-1].Trim()
    if (($after - $script:before) -eq 3) {
        Pass "log output sees the shared count ($script:before -> $after)"
    } else {
        Fail "shared count did not advance by three ($script:before -> $after)"
    }
}

Step 'Exercise 1.11 — the count survives a pod restart'
$restartBefore = 0
Use-PortForward 'service/log-output-svc' 18080 80 {
    $script:restartBefore = [int]((Get-Body 'http://127.0.0.1:18080/') -split 'Ping / Pongs: ')[-1].Trim()
}
Invoke-Checked 'kubectl' @('rollout', 'restart', 'deployment/ping-pong') | Out-Null
Invoke-Checked 'kubectl' @('rollout', 'status', 'deployment/ping-pong', '--timeout=180s') | Out-Null
Use-PortForward 'service/ping-pong-svc' 18081 80 {
    $body = Get-Body 'http://127.0.0.1:18081/pingpong'
    $number = [int]($body -replace 'pong ', '')
    if ($number -eq $script:restartBefore) {
        Pass "counter restored after restart: $body"
    } else {
        Fail "counter not restored (expected pong $script:restartBefore, got $body)"
    }
}

# ------------------------------------------------------- exercise 1.12/1.13
Step 'Exercise 1.12 and 1.13 — todo application'
Use-PortForward 'service/todo-app-svc' 18082 80 {
    $page = Get-Body 'http://127.0.0.1:18082/'
    foreach ($needle in @('maxlength="140"', '>Send</button>', 'src="/image"', '<li>')) {
        if ($page -match [regex]::Escape($needle)) { Pass "page contains $needle" } else { Fail "page is missing $needle" }
    }

    $first = Get-Response 'http://127.0.0.1:18082/image'
    if ($null -ne $first -and $first.StatusCode -eq 200 -and $first.RawContentLength -gt 1000) {
        Pass "image served ($($first.RawContentLength) bytes, source $($first.Headers['X-Image-Source']))"
    } else {
        Fail "image response unexpected (status $($first.StatusCode))"
    }
    $second = Get-Response 'http://127.0.0.1:18082/image'
    if ($null -ne $second -and $second.Headers['X-Image-Source'] -eq 'cache') {
        Pass 'second request served from the cache'
    } else {
        Fail "second request was not cached (source $($second.Headers['X-Image-Source']))"
    }
}

Step 'Exercise 1.12 — the cached image survives a pod restart'
Invoke-Checked 'kubectl' @('rollout', 'restart', 'deployment/todo-app') | Out-Null
Invoke-Checked 'kubectl' @('rollout', 'status', 'deployment/todo-app', '--timeout=180s') | Out-Null
Use-PortForward 'service/todo-app-svc' 18082 80 {
    $response = Get-Response 'http://127.0.0.1:18082/image'
    if ($null -ne $response -and $response.Headers['X-Image-Source'] -eq 'cache') {
        Pass 'image came from the persistent volume after the restart'
    } else {
        Fail "image was re-downloaded after the restart (source $($response.Headers['X-Image-Source']))"
    }
}

# ------------------------------------------------------------------ summary
Write-Host ''
if ($failures.Count -eq 0) {
    Write-Host 'All checks passed.' -ForegroundColor Green
    exit 0
}
Write-Host "$($failures.Count) check(s) failed:" -ForegroundColor Red
$failures | ForEach-Object { Write-Host " - $_" -ForegroundColor Red }
exit 1
