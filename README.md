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
| 1.1 Getting started | [`log-output/`](log-output) | _pending_ |
| 1.2 The project, step 1 | [`todo-app/`](todo-app) | _pending_ |
| 1.3 Declarative approach | [`log-output/manifests/`](log-output/manifests) | _pending_ |
| 1.4 The project, step 2 | [`todo-app/manifests/`](todo-app/manifests) | _pending_ |
| 1.5 Project, step 3 | [`todo-app/`](todo-app) | _pending_ |
| 1.6 The project, step 4 | [`todo-app/manifests/`](todo-app/manifests) | _pending_ |
| 1.7 External access | [`log-output/manifests/`](log-output/manifests) | _pending_ |
| 1.8 The project, step 5 | [`todo-app/manifests/`](todo-app/manifests) | _pending_ |
| 1.9 Project, step 5 / Ping-pong | [`ping-pong/`](ping-pong) | _pending_ |
| 1.10 Even more services | [`log-output/`](log-output) | _pending_ |
| 1.11 Persisting data | [`manifests/`](manifests) | _pending_ |
| 1.12 The project, step 6 | [`todo-app/`](todo-app) | _pending_ |
| 1.13 The project, step 7 | [`todo-app/`](todo-app) | _pending_ |
| 2.1 Connecting pods | [`log-output/reader/`](log-output/reader) | _pending_ |
| 2.2 The project, step 8 | [`todo-backend/`](todo-backend) | _pending_ |
| 2.3 Keep them separated | [`manifests/`](manifests) | _pending_ |
| 2.4 The project, step 9 | [`manifests/`](manifests) | _pending_ |
| 2.5 Documentation and ConfigMaps | [`log-output/manifests/`](log-output/manifests) | _pending_ |
| 2.6 The project, step 10 | [`todo-app/manifests/`](todo-app/manifests) | _pending_ |
| 2.7 Stateful applications | [`ping-pong/manifests/`](ping-pong/manifests) | _pending_ |
| 2.8 The project, step 11 | [`todo-backend/manifests/`](todo-backend/manifests) | _pending_ |
| 2.9 The project, step 12 | [`todo-cron/`](todo-cron) | _pending_ |
| 2.10 The project, step 13 | [`todo-backend/`](todo-backend) | _pending_ |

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
