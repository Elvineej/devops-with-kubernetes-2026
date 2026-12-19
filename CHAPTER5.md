# Chapter 5 — GitOps and friends (4.x)

This chapter covers 4.1–4.10. Argo CD is installed on the GKE cluster;
the Log output and main project Applications have synced and become healthy.
Other exercises in this chapter still need their own runtime verification.

| Exercise | What it asks | Here |
| --- | --- | --- |
| 4.3 Prometheus | One hands-on PromQL query | Live query and [`docs/4.3-prometheus-query.png`](docs/4.3-prometheus-query.png) |
| 4.4 Your canary | Argo Rollouts canary + CPU AnalysisTemplate for Ping-pong | [live failure verification](docs/4.4-canary-verification.md) |
| 4.6 Broadcaster | NATS → external Generic webhook, one POST with six replicas verified | [`todo-broadcaster/`](todo-broadcaster) + `todo-backend/events.py` |
| 4.7 Baby steps to GitOps | Log output via ArgoCD, synced and healthy on GKE | [`argocd/log-output-application.yaml`](argocd/log-output-application.yaml) |
| 4.8 Project GitOps (main) | Project via ArgoCD; CI commits image tags to Git | [`argocd/project-application.yaml`](argocd/project-application.yaml) |
| 4.9 Staging + production | Staging follows main; tag workflow deploys production; both verified on GKE | [`argocd/`](argocd) + `gke/project/overlays/{staging,production}` |
| 4.10 Separate repositories | Active Argo CD project configuration is in a [second repository](https://github.com/Elvineej/devops-with-kubernetes-2026-config); CI updates it | [application workflows](.github/workflows) |

## 4.3 — Prometheus query

The course asks for the number of pods created by StatefulSets in the
`prometheus` namespace (3 in its example setup):

    count(kube_pod_info{namespace="prometheus", created_by_kind="StatefulSet"})

Our GKE cluster installs the chart in `monitoring`, so that exact query has no
result here. I ran the same query against the actual namespace and captured its
live value, 1, in [`docs/4.3-prometheus-query.png`](docs/4.3-prometheus-query.png).
The chart was installed with Helm and accessed through
`kubectl port-forward svc/prom-prometheus-server -n monitoring 9090:80`.

## 4.4 — canary

The Rollout replaces the Ping-pong Deployment. Its AnalysisTemplate queries the
namespace CPU usage rate and aborts an update above the configured threshold.
The [GKE verification](docs/4.4-canary-verification.md) shows an aborted update
with a deliberately low threshold and restoration of the stable version.
