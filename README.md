# DevOps with Kubernetes 2026 — exercise submissions

University of Helsinki, course [DevOps with Kubernetes 2026](https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes-2026).
Student: Elvin Elakkattu Joseph.

## Applications

| Directory | Description |
| --- | --- |
| [`log-output/`](log-output) | "Log output" application, namespace `exercises`. A [`writer/`](log-output/writer) container appends a timestamped random identifier to a shared file every five seconds; a [`reader/`](log-output/reader) container serves the latest line, the ConfigMap file and env variable, and the pong total it reads from Ping-pong over HTTP. |
| [`ping-pong/`](ping-pong) | "Ping-pong" application, namespace `exercises`. Answers `GET /pingpong` with `pong <n>`, exposes the total at `GET /pings`, and stores the counter in a Postgres StatefulSet. |
| [`todo-app/`](todo-app) | The course project front end, namespace `project`. Renders the todo page and form, and caches a random image on a persistent volume for ten minutes. |
| [`todo-backend/`](todo-backend) | The project's todo service, namespace `project`. `GET /todos` and `POST /todos` backed by a Postgres StatefulSet, with request logging and a 140 character limit. |
| [`todo-cron/`](todo-cron) | Hourly `CronJob` that adds a "Read &lt;URL&gt;" todo for a random Wikipedia article. |
| [`manifests/`](manifests) | Cluster-level `Namespace` and `PersistentVolume` definitions, kept apart from the applications because they are maintained by cluster administrators. |

Each application keeps its own `manifests/` directory with the `Deployment`,
`Service` and `Ingress` resources it owns.

## Exercises

| Exercise | Directory | Release |
| --- | --- | --- |
| 1.1 Getting started | [`log-output/`](log-output) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.1) |
| 1.2 The project, step 1 | [`todo-app/`](todo-app) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.2) |
| 1.3 Declarative approach | [`log-output/manifests/`](log-output/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.3) |
| 1.4 The project, step 2 | [`todo-app/manifests/`](todo-app/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.4) |
| 1.5 Project, step 3 | [`todo-app/`](todo-app) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.5) |
| 1.6 The project, step 4 | [`todo-app/manifests/`](todo-app/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.6) |
| 1.7 External access | [`log-output/manifests/`](log-output/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.7) |
| 1.8 The project, step 5 | [`todo-app/manifests/`](todo-app/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.8) |
| 1.9 Project, step 5 / Ping-pong | [`ping-pong/`](ping-pong) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.9) |
| 1.10 Even more services | [`log-output/`](log-output) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.10) |
| 1.11 Persisting data | [`manifests/`](manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.11) |
| 1.12 The project, step 6 | [`todo-app/`](todo-app) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.12) |
| 1.13 The project, step 7 | [`todo-app/`](todo-app) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/1.13) |
| 2.1 Connecting pods | [`log-output/reader/`](log-output/reader) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.1) |
| 2.2 The project, step 8 | [`todo-backend/`](todo-backend) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.2) |
| 2.3 Keep them separated | [`manifests/`](manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.3) |
| 2.4 The project, step 9 | [`manifests/`](manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.4) |
| 2.5 Documentation and ConfigMaps | [`log-output/manifests/`](log-output/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.5) |
| 2.6 The project, step 10 | [`todo-app/manifests/`](todo-app/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.6) |
| 2.7 Stateful applications | [`ping-pong/manifests/`](ping-pong/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.7) |
| 2.8 The project, step 11 | [`todo-backend/manifests/`](todo-backend/manifests) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.8) |
| 2.9 The project, step 12 | [`todo-cron/`](todo-cron) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.9) |
| 2.10 The project, step 13 | [`todo-backend/`](todo-backend) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/2.10) |
| 3.1 Pingpong GKE | [`gke/exercises/3.1/`](gke/exercises/3.1) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.1) |
| 3.2 Back to Ingress | [`gke/exercises/3.2/`](gke/exercises/3.2) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.2) |
| 3.3 To the Gateway | [`gke/exercises/3.3/`](gke/exercises/3.3) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.3) |
| 3.4 Rewritten routing | [`gke/exercises/3.3/`](gke/exercises/3.3) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.4) |
| 3.5 The project, step 14 | [`gke/project/`](gke/project) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.5) |
| 3.6 The project, step 15 | [`.github/workflows/deploy.yaml`](.github/workflows/deploy.yaml) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.6) |
| 3.7 The project, step 16 | [`gke/project/overlays/branch/`](gke/project/overlays/branch) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.7) |
| 3.8 The project, step 17 | [`.github/workflows/cleanup.yaml`](.github/workflows/cleanup.yaml) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.8) |
| 3.9 DBaaS vs DIY | [`README.md`](README.md) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.9) |
| 3.10 The project, step 18 | [`gke/project/overlays/project/backup-cronjob.yaml`](gke/project/overlays/project/backup-cronjob.yaml) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.10) |
| 3.11 The project, step 19 | [`gke/project/`](gke/project) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.11) |
| 3.12 The project, step 20 | [`docs/3.12-gke-logs.md`](docs/3.12-gke-logs.md) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/3.12) |
| 4.1 Readiness probe | [`ping-pong/`](ping-pong), [`log-output/`](log-output) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.1) |
| 4.2 The project, step 21 | [`todo-app/`](todo-app), [`todo-backend/`](todo-backend) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.2) |
| 4.3 Prometheus | [live query screenshot](docs/4.3-prometheus-query.png) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.3) |
| 4.4 Your canary | [live rollback verification](docs/4.4-canary-verification.md) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.4) |
| 4.5 The project, step 22 | [`todo-app/`](todo-app), [`todo-backend/`](todo-backend) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.5) |
| 4.6 Broadcaster | [`todo-broadcaster/`](todo-broadcaster) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.6) |
| 4.7 Baby steps to GitOps | [`argocd/log-output-application.yaml`](argocd/log-output-application.yaml) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.7) |
| 4.8 Project GitOps | [`argocd/project-application.yaml`](argocd/project-application.yaml) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.8) |
| 4.9 Staging and production | [`gke/project/overlays/`](gke/project/overlays) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.9) |
| 4.10 Separate code and configuration repositories | [configuration repository](https://github.com/Elvineej/devops-with-kubernetes-2026-config) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/4.10) |
| 5.1 DIY CRD & Controller | [`crd-dummysite/`](crd-dummysite) | [verified release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/5.1.1) |
| 5.4 Wikipedia with init and sidecar | [`chapter6/wikipedia/`](chapter6/wikipedia) | [release](https://github.com/Elvineej/devops-with-kubernetes-2026/tree/5.4) |

Release links are filled in once the GitHub remote is configured and a release
is published for each exercise.

## Running the applications

The cluster is a local [k3d](https://k3d.io) cluster (`k3s-default`) with one
server and two agents. From the repository root:

```powershell
./scripts/verify.ps1
```

The script builds every image, imports it into the cluster, applies the
manifests and runs HTTP checks against each application. Unit tests run
without a cluster:

```powershell
python -m unittest discover -s log-output/writer
python -m unittest discover -s log-output/reader
python -m unittest discover -s ping-pong
python -m unittest discover -s todo-app
python -m unittest discover -s todo-backend
python -m unittest discover -s todo-cron
```

Exercise 2.10 also expects the rejected todos to be visible in Grafana. The
monitoring stack is installed separately, because it needs roughly 2 GB of
memory:

```powershell
./scripts/install-monitoring.ps1
```

## Namespaces

| Namespace | Contents |
| --- | --- |
| `exercises` | Log output, Ping-pong and the Ping-pong database. |
| `project` | Todo app, todo backend, the todo database and the reminder CronJob. |

The Postgres passwords in the committed `Secret` manifests are local
development credentials for this course cluster and are not used anywhere
else.

## Exercise 3.9 — DBaaS vs. DIY database

This project runs PostgreSQL itself, as a `StatefulSet` with a
`PersistentVolumeClaim` (the DIY approach). The alternative is a managed
database service (DBaaS) such as Google Cloud SQL. The meaningful
differences:

### Setup

- **DIY**: a `StatefulSet`, a headless `Service`, a `Secret` and a volume
  claim — all version-controlled and applied with the rest of the manifests.
  No extra provisioning step and no cost beyond the node and disk already in
  the cluster. The work is in getting the configuration right.
- **DBaaS**: provisioned through the cloud console, `gcloud` or Terraform,
  then connected to (for Cloud SQL, usually via the Cloud SQL Auth Proxy or a
  private IP). More moving parts to wire up the first time, and it is billed
  as a separate always-on resource with its own instance and storage charges,
  typically well above the cost of a self-hosted pod.

### Maintenance

- **DIY**: every upgrade, security patch, failover and scaling decision is
  the team's responsibility. Bumping the Postgres image is a redeploy that has
  to be tested; a node failure can take the database down until the pod
  reschedules and the volume reattaches.
- **DBaaS**: minor-version patching, monitoring and high availability are
  handled by the provider. Upgrades and failover are configuration options
  rather than engineering work. The trade-off is less control over versions
  and tuning, and lock-in to the provider's way of doing things.

### Backups

- **DIY**: nothing exists until it is built. Exercise 3.10 will add a `CronJob`
  that runs `pg_dump` and uploads the dump to Cloud Storage.
  Restoring means fetching a dump and running `psql`/`pg_restore` by hand.
  Backups are only as reliable as that job and need to be tested.
- **DBaaS**: automated daily backups and point-in-time recovery are built in
  and restored from the console or an API call, usually with retention
  policies and cross-region options. Far less to get wrong.

### Summary

DIY is cheaper, fully under version control and provider-agnostic, at the
cost of owning every operational concern — patching, availability and
backups. DBaaS costs more and gives up some control, but removes most of the
operational burden and comes with tested backup and recovery. For a small
course project the DIY StatefulSet is appropriate; for production data where
downtime and data loss are expensive, the managed service usually earns its
price.

## Deploying to Google Kubernetes Engine (chapter 3)

The GKE exercises have been deployed to project `sublime-amp-279916`.
Deployment details and verification are in [`GKE_DEPLOYMENT.md`](GKE_DEPLOYMENT.md).
The [exercise 3.12 screenshot](docs/3.12-gke-logs.jpg) shows the todo creation
event in Cloud Logging.
