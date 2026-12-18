<#
    Installs Prometheus, Loki and Grafana into the cluster for exercise 2.10.

    Run separately from scripts\verify.ps1: the stack needs roughly 2 GB of
    memory, so check Docker Desktop's memory allocation before starting it.

    Usage:  powershell -ExecutionPolicy Bypass -File scripts\install-monitoring.ps1
#>

$ErrorActionPreference = 'Continue'

Write-Host '==> Adding the Helm repositories' -ForegroundColor Cyan
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

Write-Host '==> Installing kube-prometheus-stack into prometheus' -ForegroundColor Cyan
helm upgrade --install prometheus prometheus-community/kube-prometheus-stack `
    --namespace prometheus --create-namespace --wait --timeout 15m

Write-Host '==> Installing Loki and Promtail into loki-stack' -ForegroundColor Cyan
helm upgrade --install loki grafana/loki-stack `
    --namespace loki-stack --create-namespace `
    --set promtail.enabled=true --set loki.enabled=true --wait --timeout 15m

Write-Host ''
Write-Host 'Grafana is reachable with:' -ForegroundColor Green
Write-Host '  kubectl port-forward -n prometheus service/prometheus-grafana 3000:80'
Write-Host 'The default user is admin and the password comes from:' -ForegroundColor Green
Write-Host '  kubectl get secret -n prometheus prometheus-grafana -o jsonpath="{.data.admin-password}"'
Write-Host ''
Write-Host 'Add Loki as a data source at http://loki.loki-stack:3100 and query the'
Write-Host 'rejected todos with:' -ForegroundColor Green
Write-Host '  {namespace="project", app="todo-backend"} |= "WARNING"'
