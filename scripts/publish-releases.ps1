<#
    Publishes the repository to GitHub and creates a release per exercise.

    Prerequisite: authenticate the GitHub CLI first, once:
        gh auth login

    Then:
        powershell -ExecutionPolicy Bypass -File scripts\publish-releases.ps1
    Add -IncludeUnverified to also tag the cluster-dependent exercises that
    have not been verified yet (GKE, Argo Rollouts, ArgoCD, Istio).
#>
param([switch]$IncludeUnverified)

$ErrorActionPreference = 'Continue'
$repo = 'Elvineej/devops-with-kubernetes-2026'

# Each exercise tag -> the commit whose tree represents that exercise.
$commit = [ordered]@{
    '1.1'='4383182'; '1.2'='e61f620'; '1.3'='72ccca1'; '1.4'='cc0ec57';
    '1.5'='308be34'; '1.6'='308be34'; '1.7'='085b802'; '1.8'='b3b619d'; '1.9'='9fbdc5a';
    '1.10'='8655231'; '1.11'='8655231'; '1.12'='49462fe'; '1.13'='49462fe';
    '2.1'='f913052'; '2.2'='f913052'; '2.3'='f913052'; '2.4'='f913052'; '2.5'='f913052';
    '2.6'='f913052'; '2.7'='f913052'; '2.8'='f913052'; '2.9'='f913052'; '2.10'='f913052';
    '3.9'='b471bc3'; '3.1'='f1db2e7'; '3.2'='832753d'; '3.10'='d644641'; '3.11'='d644641';
    '4.1'='089a91e'; '4.2'='089a91e'; '4.5'='005197f'; '4.6'='45a692c'; '5.1'='b9f246b';
    '5.5'='07b25aa'; '5.8'='07b25aa';
    '5.2'='a385af0'; '5.3'='a385af0'; '5.6'='a385af0'; '5.7'='a385af0';
    # --- unverified, cluster-dependent (only with -IncludeUnverified) ---
    '3.3'='b471bc3'; '3.4'='b471bc3'; '3.5'='b471bc3';
    '3.6'='b471bc3'; '3.7'='b471bc3'; '3.8'='b471bc3'; '3.12'='b471bc3';
    '4.3'='45a692c'; '4.4'='45a692c'; '4.7'='45a692c'; '4.8'='45a692c'; '4.9'='45a692c';
    '5.2'='b9f246b'; '5.3'='b9f246b'
}
$verified = @('1.1','1.2','1.3','1.4','1.5','1.6','1.7','1.8','1.9','1.10','1.11','1.12','1.13',
              '2.1','2.2','2.3','2.4','2.5','2.6','2.7','2.8','2.9','2.10',
              '3.1','3.2','3.10','3.11','3.9','4.1','4.2','4.5','4.6','5.1','5.5','5.8','5.2','5.3','5.6','5.7')
$unverified = @('3.3','3.4','3.5','3.6','3.7','3.8','3.10','3.11','3.12',
                '4.3','4.4','4.7','4.8','4.9')

Write-Host '==> Checking GitHub authentication' -ForegroundColor Cyan
gh auth status 2>$null 1>$null
if ($LASTEXITCODE -ne 0) { Write-Host 'GitHub CLI is not authenticated. Run: gh auth login' -ForegroundColor Red; exit 1 }
gh auth setup-git 2>$null

Write-Host '==> Ensuring the repository exists on GitHub' -ForegroundColor Cyan
gh repo view $repo 2>$null 1>$null
if ($LASTEXITCODE -ne 0) {
    gh repo create $repo --private --source=. --remote=origin --disable-wiki
}

Write-Host '==> Pushing main' -ForegroundColor Cyan
git push -u origin main
if ($LASTEXITCODE -ne 0) { Write-Host 'Push failed.' -ForegroundColor Red; exit 1 }

$targets = if ($IncludeUnverified) { $verified + $unverified } else { $verified }
foreach ($ex in $targets) {
    $tag = "$ex"
    $sha = $commit[$ex]
    $isUnverified = $unverified -contains $ex
    $note = if ($isUnverified) {
        "Exercise $ex. Scaffolded; needs a live cluster (GKE / Argo / ArgoCD / Istio) to verify."
    } else {
        "Exercise $ex. Implemented and tested locally."
    }
    # create/refresh the tag on the right commit and push it
    git tag -f $tag $sha 2>$null 1>$null
    git push -f origin $tag 2>$null 1>$null
    gh release view $tag 2>$null 1>$null
    if ($LASTEXITCODE -ne 0) {
        $out = gh release create $tag --title "Exercise $ex" --notes $note 2>&1
        if ($LASTEXITCODE -eq 0) { Write-Host "    released $tag ($sha)" -ForegroundColor Green }
        else { Write-Host "    could not release $tag -> $out" -ForegroundColor Red }
    } else {
        Write-Host "    $tag already released, skipping" -ForegroundColor DarkGray
    }
}

Write-Host ''
Write-Host "Done. Releases: https://github.com/$repo/releases" -ForegroundColor Green
if (-not $IncludeUnverified) {
    Write-Host 'Only locally-verified exercises were released. Re-run with -IncludeUnverified to tag the cluster-dependent ones.' -ForegroundColor Yellow
}
