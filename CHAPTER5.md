# Chapter 5 — GitOps and friends (4.x)

Chapter 5 was split with another agent, which implemented 4.1, 4.2 and 4.5.
This records the pieces added here (4.3, 4.4, 4.6–4.9). Everything in this
chapter needs a running cluster with Argo Rollouts / ArgoCD / NATS /
Prometheus, so only the code and manifests are here — none of it is verified.

| Exercise | What it asks | Here |
| --- | --- | --- |
| 4.3 Prometheus | One hands-on PromQL query | Query below; submitted as a screenshot |
| 4.4 Your canary | Argo Rollouts canary + CPU AnalysisTemplate for Ping-pong | [`chapter5/canary/`](chapter5/canary) |
| 4.6 Broadcaster | NATS → external chat service, no duplicates when scaled | [`todo-broadcaster/`](todo-broadcaster) + `todo-backend/events.py` |
| 4.7 Baby steps to GitOps | Log output via ArgoCD | [`argocd/log-output-application.yaml`](argocd/log-output-application.yaml) |
| 4.8 Project GitOps (main) | Project via ArgoCD | [`argocd/project-application.yaml`](argocd/project-application.yaml) |
| 4.9 Staging + production | Commit → staging, tag → production | [`argocd/`](argocd) + `gke/project/overlays/{staging,production}` |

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
