# Chapter 5 — GitOps and friends (4.x)

This chapter covers 4.1–4.10. Argo CD is installed on the GKE cluster;
the Log output and main project Applications have synced and become healthy.
Other exercises in this chapter still need their own runtime verification.

| Exercise | What it asks | Here |
| --- | --- | --- |
| 4.3 Prometheus | One hands-on PromQL query | Query below; submitted as a screenshot |
| 4.4 Your canary | Argo Rollouts canary + CPU AnalysisTemplate for Ping-pong | [`chapter5/canary/`](chapter5/canary) |
| 4.6 Broadcaster | NATS → external Generic webhook, one POST with six replicas verified | [`todo-broadcaster/`](todo-broadcaster) + `todo-backend/events.py` |
| 4.7 Baby steps to GitOps | Log output via ArgoCD, synced and healthy on GKE | [`argocd/log-output-application.yaml`](argocd/log-output-application.yaml) |
| 4.8 Project GitOps (main) | Project via ArgoCD; CI commits image tags to Git | [`argocd/project-application.yaml`](argocd/project-application.yaml) |
| 4.9 Staging + production | Staging follows main; tag workflow deploys production; both verified on GKE | [`argocd/`](argocd) + `gke/project/overlays/{staging,production}` |
| 4.10 Separate repositories | Active Argo CD project configuration is in a [second repository](https://github.com/Elvineej/devops-with-kubernetes-2026-config); CI updates it | [application workflows](.github/workflows) |

## 4.3 — Prometheus query

Number of pods created by StatefulSets in the `prometheus` namespace (expects
3 for the course setup):

    count(kube_pod_info{namespace="prometheus", created_by_kind="StatefulSet"})

Start Prometheus with Helm, `kubectl port-forward svc/prom-prometheus-server -n monitoring 9090:80`,
open http://localhost:9090, run the query, and capture the result as the
screenshot the exercise asks for.

## 4.4 — canary

Install Argo Rollouts, then apply `chapter5/canary/analysistemplate.yaml` and
`chapter5/canary/rollout.yaml` (the Rollout replaces the ping-pong
Deployment). The analysis reverts the update if the namespace CPU usage rate
sum exceeds the threshold within 5 minutes; set the threshold too low and the
update is correctly prevented.
