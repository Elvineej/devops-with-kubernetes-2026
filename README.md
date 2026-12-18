# DevOps with Kubernetes 2026 — exercise submissions

University of Helsinki, course [DevOps with Kubernetes 2026](https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes-2026).
Student: Elvin Elakkattu Joseph.

## Applications

| Directory | Description |
| --- | --- |
| [`log-output/`](log-output) | "Log output" application. Split into a [`writer/`](log-output/writer) container that appends a timestamped random identifier to a shared file every five seconds and a [`reader/`](log-output/reader) container that serves the latest line over HTTP. |
| [`ping-pong/`](ping-pong) | "Ping-pong" application. Answers `GET /pingpong` with `pong <n>` and persists the request total into a shared persistent volume. |
| [`todo-app/`](todo-app) | The course project. Serves the todo page with an input field, a send button and a todo list, plus a random image cached on a persistent volume for ten minutes. |
| [`manifests/`](manifests) | Cluster-level `PersistentVolume` and `PersistentVolumeClaim` definitions, kept apart from the applications because volumes are maintained by cluster administrators. |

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
```
