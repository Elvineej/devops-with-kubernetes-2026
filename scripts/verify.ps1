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
$suites = @('log-output/writer', 'log-output/reader', 'ping-pong', 'todo-app', 'todo-backend', 'todo-cron')
foreach ($suite in $suites) {
    $result = Invoke-Native 'python' @('-m', 'unittest', 'discover', '-s', (Join-Path $root $suite))
    if ($result.ExitCode -eq 0) { Pass "$suite" } else { Fail "$suite unit tests:`n$($result.Output)" }
}

# ------------------------------------------------------------------- images
$images = @(
    @{ Tag = 'log-output-writer:1.10'; Context = 'log-output/writer' },
    @{ Tag = 'log-output-reader:2.5';  Context = 'log-output/reader' },
    @{ Tag = 'ping-pong:2.7';          Context = 'ping-pong'         },
    @{ Tag = 'todo-app:2.6';           Context = 'todo-app'          },
    @{ Tag = 'todo-backend:2.8';       Context = 'todo-backend'      },
    @{ Tag = 'todo-cron:2.9';          Context = 'todo-cron'         }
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
Step 'Preparing the persistent volume directory on the node'
Invoke-Checked 'docker' @('exec', $node, 'mkdir', '-p', '/tmp/kube-todo-image-project') | Out-Null
Invoke-Checked 'docker' @('exec', $node, 'chmod', '777', '/tmp/kube-todo-image-project') | Out-Null
Pass 'node directory ready'

# ---------------------------------------------------------------- manifests
Step 'Applying manifests'
foreach ($path in @('manifests', 'log-output/manifests', 'ping-pong/manifests',
                    'todo-backend/manifests', 'todo-app/manifests', 'todo-cron/manifests')) {
    Invoke-Checked 'kubectl' @('apply', '-f', (Join-Path $root $path)) | Out-Null
}
Pass 'manifests applied'

Step 'Waiting for the databases'
Invoke-Checked 'kubectl' @('rollout', 'status', 'statefulset/ping-pong-postgres', '-n', 'exercises', '--timeout=300s') | Out-Null
Pass 'ping-pong-postgres ready'
Invoke-Checked 'kubectl' @('rollout', 'status', 'statefulset/todo-postgres', '-n', 'project', '--timeout=300s') | Out-Null
Pass 'todo-postgres ready'

Step 'Waiting for rollouts'
$deployments = @(
    @{ Name = 'log-output';   Namespace = 'exercises' },
    @{ Name = 'ping-pong';    Namespace = 'exercises' },
    @{ Name = 'todo-backend'; Namespace = 'project'   },
    @{ Name = 'todo-app';     Namespace = 'project'   }
)
foreach ($deployment in $deployments) {
    Invoke-Checked 'kubectl' @('rollout', 'restart', "deployment/$($deployment.Name)", '-n', $deployment.Namespace) | Out-Null
}
foreach ($deployment in $deployments) {
    Invoke-Checked 'kubectl' @('rollout', 'status', "deployment/$($deployment.Name)", '-n', $deployment.Namespace, '--timeout=300s') | Out-Null
    Pass "$($deployment.Name) rolled out in $($deployment.Namespace)"
}

# ----------------------------------------------------------- HTTP utilities
function Use-PortForward($target, $namespace, $localPort, $remotePort, [scriptblock]$body) {
    $process = Start-Process -FilePath 'kubectl' -PassThru -WindowStyle Hidden `
        -ArgumentList @('port-forward', $target, '-n', $namespace, "${localPort}:${remotePort}")
    try {
        for ($attempt = 0; $attempt -lt 40; $attempt++) {
            Start-Sleep -Milliseconds 400
            try { Invoke-WebRequest "http://127.0.0.1:$localPort/healthz" -UseBasicParsing -TimeoutSec 2 | Out-Null; break }
            catch [System.Net.WebException] { if ($_.Exception.Response) { break } }
            catch { }
        }
        & $body
    } finally {
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -Force }
    }
}

function Get-Body($url) {
    try { return (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 15).Content }
    catch { return "REQUEST FAILED: $($_.Exception.Message)" }
}

function Get-Response($url, $timeout = 30) {
    try { return Invoke-WebRequest $url -UseBasicParsing -TimeoutSec $timeout }
    catch { return $null }
}

function Send-Form($url, $body, $timeout = 20) {
    try {
        return Invoke-WebRequest $url -UseBasicParsing -Method Post -Body $body -TimeoutSec $timeout
    } catch {
        $response = $_.Exception.Response
        if ($response) { return [pscustomobject]@{ StatusCode = [int]$response.StatusCode; Content = '' } }
        return $null
    }
}

function Get-CurrentPod($app, $namespace) {
    $hash = (Invoke-Checked 'kubectl' @('get', 'rs', '-l', "app=$app", '-n', $namespace,
        '-o', 'jsonpath={.items[?(@.spec.replicas>0)].metadata.labels.pod-template-hash}')).Trim()
    if (-not $hash) { throw "no active ReplicaSet for app=$app in $namespace" }
    return (Invoke-Checked 'kubectl' @('get', 'pods', '-l', "app=$app,pod-template-hash=$hash",
        '-n', $namespace, '--field-selector=status.phase=Running',
        '-o', 'jsonpath={.items[0].metadata.name}')).Trim()
}

# ------------------------------------------------------- exercises 2.3 / 2.4
Step 'Exercises 2.3 and 2.4 — namespaces'
foreach ($expectation in @(
    @{ Namespace = 'exercises'; Kinds = @('deployment/log-output', 'deployment/ping-pong', 'statefulset/ping-pong-postgres') },
    @{ Namespace = 'project';   Kinds = @('deployment/todo-app', 'deployment/todo-backend', 'statefulset/todo-postgres', 'cronjob/todo-reminder') })) {
    foreach ($kind in $expectation.Kinds) {
        $result = Invoke-Native 'kubectl' @('get', $kind, '-n', $expectation.Namespace, '-o', 'name')
        if ($result.ExitCode -eq 0) { Pass "$kind lives in $($expectation.Namespace)" }
        else { Fail "$kind is missing from $($expectation.Namespace)" }
    }
}
$defaultLeftovers = (Invoke-Checked 'kubectl' @('get', 'deployments,statefulsets', '-n', 'default', '-o', 'name')).Trim()
if (-not $defaultLeftovers) { Pass 'the default namespace holds no course workloads' }
else { Fail "course workloads remain in the default namespace:`n$defaultLeftovers" }

# ------------------------------------------------------- exercises 2.1 / 2.5
Step 'Exercise 1.10 — writer and reader share a file'
$logOutputPod = Get-CurrentPod 'log-output' 'exercises'
$writerLogs = Invoke-Checked 'kubectl' @('logs', $logOutputPod, '-n', 'exercises', '-c', 'writer', '--tail=3')
if ($writerLogs -match '\d{4}-\d{2}-\d{2}T[\d:.]+Z: [0-9a-f-]{36}') { Pass 'writer logs a timestamped identifier' }
else { Fail "writer logs unexpected:`n$writerLogs" }

Step 'Exercises 2.1 and 2.5 — HTTP between pods, ConfigMap file and env variable'
$before = 0
Use-PortForward 'service/log-output-svc' 'exercises' 18080 80 {
    $body = Get-Body 'http://127.0.0.1:18080/'
    $lines = $body -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }
    if ($lines.Count -ge 4 -and
        $lines[0] -eq 'file content: this text is from file' -and
        $lines[1] -eq 'env variable: MESSAGE=hello world' -and
        $lines[2] -match '^\d{4}-\d{2}-\d{2}T[\d:.]+Z: [0-9a-f-]{36}\.$' -and
        $lines[3] -match '^Ping / Pongs: \d+$') {
        Pass "reader output: $($lines -join ' | ')"
        $script:before = [int]($lines[3] -replace 'Ping / Pongs: ', '')
    } else {
        Fail "reader output unexpected:`n$body"
    }
}
Use-PortForward 'service/ping-pong-svc' 'exercises' 18081 80 {
    $responses = 1..3 | ForEach-Object { Get-Body 'http://127.0.0.1:18081/pingpong' }
    $numbers = $responses | ForEach-Object { [int]($_ -replace 'pong ', '') }
    if (($numbers[1] - $numbers[0]) -eq 1 -and ($numbers[2] - $numbers[1]) -eq 1) {
        Pass "ping-pong counted: $($responses -join ', ')"
    } else {
        Fail "ping-pong counter not sequential: $($responses -join ', ')"
    }
}
Use-PortForward 'service/log-output-svc' 'exercises' 18080 80 {
    $after = [int]((Get-Body 'http://127.0.0.1:18080/') -split 'Ping / Pongs: ')[-1].Trim()
    if (($after - $script:before) -eq 3) { Pass "log output read the count over HTTP ($script:before -> $after)" }
    else { Fail "count did not advance by three ($script:before -> $after)" }
}
$logOutputPod = Get-CurrentPod 'log-output' 'exercises'
$mounts = Invoke-Checked 'kubectl' @('get', 'pod', $logOutputPod, '-n', 'exercises', '-o', 'jsonpath={.spec.volumes[*].name}')
if ($mounts -notmatch 'shared-data') { Pass 'the volume between the two applications is gone' }
else { Fail "log-output still mounts a shared volume: $mounts" }

# ------------------------------------------------------------- exercise 2.7
Step 'Exercise 2.7 — the counter lives in Postgres'
$restartBefore = 0
Use-PortForward 'service/log-output-svc' 'exercises' 18080 80 {
    $script:restartBefore = [int]((Get-Body 'http://127.0.0.1:18080/') -split 'Ping / Pongs: ')[-1].Trim()
}
Invoke-Checked 'kubectl' @('rollout', 'restart', 'deployment/ping-pong', '-n', 'exercises') | Out-Null
Invoke-Checked 'kubectl' @('rollout', 'status', 'deployment/ping-pong', '-n', 'exercises', '--timeout=300s') | Out-Null
Use-PortForward 'service/ping-pong-svc' 'exercises' 18081 80 {
    $body = Get-Body 'http://127.0.0.1:18081/pingpong'
    $number = [int]($body -replace 'pong ', '')
    if ($number -eq $script:restartBefore) { Pass "counter restored from the database: $body" }
    else { Fail "counter not restored (expected pong $script:restartBefore, got $body)" }
}
$tableOwner = Invoke-Native 'kubectl' @('exec', 'ping-pong-postgres-0', '-n', 'exercises', '--',
    'psql', '-U', 'pingpong', '-d', 'pingpong', '-tAc', 'SELECT count FROM pings WHERE id = 1')
if ($tableOwner.ExitCode -eq 0 -and $tableOwner.Output.Trim() -match '^\d+$') {
    Pass "the pings table holds $($tableOwner.Output.Trim())"
} else {
    Fail "could not read the pings table:`n$($tableOwner.Output)"
}

# ------------------------------------------------- exercises 2.2 / 2.8 / 2.10
Step 'Exercises 2.2, 2.8 and 2.10 — the todo service'
$marker = "verification todo $(Get-Date -Format yyyyMMddHHmmss)"
Use-PortForward 'service/todo-app-svc' 'project' 18082 80 {
    $page = Get-Body 'http://127.0.0.1:18082/'
    foreach ($needle in @('maxlength="140"', '>Send</button>', 'src="/image"', 'method="post" action="/todos"')) {
        if ($page -match [regex]::Escape($needle)) { Pass "page contains $needle" } else { Fail "page is missing $needle" }
    }

    $created = Send-Form 'http://127.0.0.1:18082/todos' @{ todo = $script:marker }
    if ($null -ne $created -and $created.StatusCode -eq 200 -and $created.Content -match [regex]::Escape($script:marker)) {
        Pass 'the form created a todo and the page lists it'
    } else {
        Fail "creating a todo through the form failed (status $($created.StatusCode))"
    }

    $long = Send-Form 'http://127.0.0.1:18082/todos' @{ todo = ('x' * 141) }
    if ($null -ne $long -and $long.StatusCode -eq 400) { Pass 'a 141 character todo is rejected' }
    else { Fail "a too long todo was not rejected (status $($long.StatusCode))" }

    $first = Get-Response 'http://127.0.0.1:18082/image'
    if ($null -ne $first -and $first.StatusCode -eq 200 -and $first.RawContentLength -gt 1000) {
        Pass "image served ($($first.RawContentLength) bytes, source $($first.Headers['X-Image-Source']))"
    } else {
        Fail 'the image was not served'
    }
    $second = Get-Response 'http://127.0.0.1:18082/image'
    if ($null -ne $second -and $second.Headers['X-Image-Source'] -eq 'cache') { Pass 'the second image request came from the cache' }
    else { Fail "the second image request was not cached (source $($second.Headers['X-Image-Source']))" }
}

Step 'Exercise 2.10 — request logging'
$backendPod = Get-CurrentPod 'todo-backend' 'project'
$backendLogs = Invoke-Checked 'kubectl' @('logs', $backendPod, '-n', 'project', '--tail=200')
if ($backendLogs -match 'INFO POST /todos - created todo') { Pass 'the backend logs created todos' }
else { Fail 'the backend did not log a created todo' }
if ($backendLogs -match 'WARNING POST /todos - rejected a todo of 141 characters') { Pass 'the backend logs rejected todos' }
else { Fail 'the backend did not log the rejected todo' }

Step 'Exercise 2.8 — the todos survive a restart'
Invoke-Checked 'kubectl' @('rollout', 'restart', 'deployment/todo-backend', '-n', 'project') | Out-Null
Invoke-Checked 'kubectl' @('rollout', 'status', 'deployment/todo-backend', '-n', 'project', '--timeout=300s') | Out-Null
Use-PortForward 'service/todo-app-svc' 'project' 18082 80 {
    $page = Get-Body 'http://127.0.0.1:18082/'
    if ($page -match [regex]::Escape($script:marker)) { Pass 'the todo is still listed after the restart' }
    else { Fail 'the todo disappeared after the restart' }
}

# ------------------------------------------------------------- exercise 2.9
Step 'Exercise 2.9 — the reminder CronJob'
$schedule = (Invoke-Checked 'kubectl' @('get', 'cronjob/todo-reminder', '-n', 'project', '-o', 'jsonpath={.spec.schedule}')).Trim()
if ($schedule -eq '0 * * * *') { Pass 'the CronJob runs hourly' } else { Fail "unexpected schedule: $schedule" }
$jobName = "todo-reminder-verify-$(Get-Date -Format HHmmss)"
Invoke-Checked 'kubectl' @('create', 'job', $jobName, '--from=cronjob/todo-reminder', '-n', 'project') | Out-Null
$jobResult = Invoke-Native 'kubectl' @('wait', '--for=condition=complete', "job/$jobName", '-n', 'project', '--timeout=120s')
if ($jobResult.ExitCode -eq 0) {
    $jobLogs = Invoke-Checked 'kubectl' @('logs', "job/$jobName", '-n', 'project')
    if ($jobLogs -match 'Created todo "Read https://en\.wikipedia\.org/wiki/') { Pass "job output: $($jobLogs.Trim())" }
    else { Fail "the job did not create a Wikipedia todo:`n$jobLogs" }
    Use-PortForward 'service/todo-app-svc' 'project' 18082 80 {
        if ((Get-Body 'http://127.0.0.1:18082/') -match 'Read https://en\.wikipedia\.org/wiki/') {
            Pass 'the reminder todo is listed on the page'
        } else {
            Fail 'the reminder todo is not listed on the page'
        }
    }
} else {
    Fail "the reminder job did not complete:`n$($jobResult.Output)"
}
Invoke-Native 'kubectl' @('delete', 'job', $jobName, '-n', 'project') | Out-Null

# ------------------------------------------------------------------ summary
Write-Host ''
if ($failures.Count -eq 0) {
    Write-Host 'All checks passed.' -ForegroundColor Green
    exit 0
}
Write-Host "$($failures.Count) check(s) failed:" -ForegroundColor Red
$failures | ForEach-Object { Write-Host " - $_" -ForegroundColor Red }
exit 1
