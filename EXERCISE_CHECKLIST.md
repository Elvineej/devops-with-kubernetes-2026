# DevOps with Kubernetes 2026 — Exercise Checklist

Target: 55 assessed exercises. Grade 5 threshold: 50.

## Status definitions
- Identified: official requirements retrieved.
- Implemented: source files verified.
- Tested: acceptance checks executed successfully.
- Submitted: actual course submission verified.
- Accepted: official course acceptance verified.

## Preliminary exercise
- [ ] 0.1 — Before the begin. Student reading confirmation required.
  Source: https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes-2026/chapter-1

## Chapter 2 — First deploy
Source: https://courses.mooc.fi/org/uh-cs/courses/devops-with-kubernetes-2026/chapter-2/first-deploy

- [ ] 1.1 — Getting started. Generate one random identifier per process startup, retain it in memory, log it every five seconds with timestamps, deploy to Kubernetes and verify using kubectl logs. Submit corresponding GitHub release.
- [ ] 1.2 — The project, step 1. Deploy a web server with configurable PORT and the required startup message. Submit corresponding GitHub release.
- [ ] 1.3 — Declarative approach. Move the Log output deployment into a declarative manifest, restart and verify logs. Submit corresponding GitHub release.
- [ ] 1.4 — The project, step 2. Create the course project's deployment.yaml. Submit corresponding GitHub release.

## Exercise 1.1 verification
- Python implementation: created and verified.
- Dockerfile: created and verified.
- Automated local test: PASSED (1 test, 11.099 seconds).
- Docker image build: PASSED after retry using redirected process output. Image inspection confirmed sha256:541b57800eed5b3d57a1b734672523bc96500c9ed5b70e60ad69c64e1457862a.
- Docker image import: verified on all three Kubernetes nodes using crictl images, despite the command runner timeout.
- Kubernetes deployment: PASSED. Rollout successful, 1/1 replicas available, zero restarts.
- Timestamped logs: PASSED. Five consecutive entries retained the same UUID with approximately five-second intervals.
- Local technical acceptance: passed. Official submission and student understanding remain pending.
- GitHub release and course submission: pending.
- Independent student understanding: pending.
## Exercise 1.2 verification
- Source files corrected and verified after bridge substitution failure.
- Python compilation: PASSED.
- Automated HTTP test: PASSED (1 test, 0.507 seconds).
- Docker image build: PASSED.
- k3d image import: PASSED across the existing cluster.
- Kubernetes runtime verification: PASSED. Deployment rolled out successfully; startup message confirmed port 3000; pod 1/1 Running with zero restarts.
- GitHub release, student understanding and official submission: pending.



## Exercise 1.3 verification
- Server-side manifest validation: PASSED.
- Declarative application and deployment restart: PASSED.
- Kubernetes rollout: PASSED.
- Replacement pod logs: PASSED. Five timestamped entries with consistent UUID and approximately five-second intervals.
- Local commit: 72ccca1.
- Official submission and student understanding: pending.

## Exercise 1.4 verification
- Declarative deployment manifest: created.
- Server-side validation: PASSED.
- Kubernetes rollout and startup logs: PASSED.
- Automated application test: PASSED.
- Local technical acceptance: passed.
- Git commit: cc0ec57.
- Official submission: pending.


## Exercises 1.5 and 1.6 verification
- Exercise 1.5: HTTP and Edge browser verification through port forwarding passed.
- Exercise 1.6: NodePort manifest, server validation, EndpointSlice, internal HTTP and Windows host HTTP passed.
- Exercise 1.6 browser verification and commit confirmation pending.
- Official submission pending.


## Inventory verification
35 assessed exercise identifiers have been retrieved: 1.1–1.13, 2.1–2.10 and 3.1–3.12. The preliminary exercise 0.1 has also been identified. Full acceptance criteria and the remaining 20 assessed exercises still require extraction and verification.

## Outstanding blockers
GitHub authentication is unavailable. Arena backends are unavailable. Neither blocks local implementation and testing.

## Exercises 1.10 to 1.13 implementation (2026-12-18)

### 1.10 Even more services
- Log output split into two containers inside one pod.
- `log-output/writer`: generates one identifier at startup and appends `<timestamp>: <identifier>` to the shared file every five seconds.
- `log-output/reader`: reads the shared file and serves the latest line on `GET /`.
- Containers share an `emptyDir` volume mounted at `/shared`; the reader mounts it read-only.
- Unit tests: 4 writer tests and 7 reader tests PASSED locally.
- Cluster runtime verification: PENDING (needs `scripts/verify.ps1` on the Windows host).

### 1.11 Persisting data
- `manifests/persistentvolume.yaml` and `manifests/persistentvolumeclaim.yaml` hold the cluster-level volumes, kept separate from the applications.
- `shared-pv` / `shared-claim` bind the local path `/tmp/kube` on `k3d-k3s-default-agent-0`.
- Ping-pong writes the request total to `/data/pings.txt` on the claim and restores it at startup.
- Log output reader reads the same file and answers `<timestamp>: <identifier>.` followed by `Ping / Pongs: <n>`.
- Unit tests: 6 ping-pong tests PASSED locally, including persistence across a restart.
- Cluster runtime verification: PENDING.

### 1.12 The project, step 6
- Todo application serves `/image`, caching a Lorem Picsum image on the `todo-image-claim` persistent volume.
- The cached image is reused for ten minutes, then refreshed; a failed download falls back to the stale copy.
- Unit tests: 6 cache tests PASSED locally, including reuse from a separate process.
- Cluster runtime verification: PENDING.

### 1.13 The project, step 7
- Todo page serves an input field limited to 140 characters, a send button and a list of existing todos.
- Unit tests: 5 page and server tests PASSED locally.
- Cluster runtime verification: PENDING.

### Repository requirements
- `README.md` added with the application directories and the exercise table required by the course.
- GitHub remote, releases and official submissions: still PENDING (GitHub CLI is unauthenticated).

## Exercises 2.1 to 2.10 implementation (2026-12-18)

All six applications pass their automated tests locally: 72 tests in total
(writer 4, reader 11, ping-pong 10, todo-app 23, todo-backend 19, todo-cron 5).
Cluster runtime verification for every item below is PENDING until
`scripts/verify.ps1` is run on the Windows host.

- 2.1 Connecting pods — the reader reads the pong total from `GET /pings` over HTTP; the shared volume between Log output and Ping-pong has been removed.
- 2.2 The project, step 8 — new `todo-backend` service with `GET /todos` and `POST /todos`; the todo app renders the list server side and posts the form to the backend.
- 2.3 Keep them separated — namespace `exercises` holds Log output, Ping-pong and the Ping-pong database.
- 2.4 The project, step 9 — namespace `project` holds the todo app, the todo backend, the todo database and the CronJob.
- 2.5 Documentation and ConfigMaps — `log-output-config` defines `information.txt` as a mounted file and `MESSAGE` as an environment variable; both are printed above the status line.
- 2.6 The project, step 10 — every project setting comes from `todo-app-config` or the deployment; a test asserts that no service host is hard coded.
- 2.7 Stateful applications — `ping-pong-postgres` StatefulSet with one replica stores the counter in the `pings` table.
- 2.8 The project, step 11 — `todo-postgres` StatefulSet with one replica stores the todos; the backend reads its credentials from a Secret.
- 2.9 The project, step 12 — `todo-reminder` CronJob runs hourly, follows the `Special:Random` redirect and posts `Read <URL>`.
- 2.10 The project, step 13 — the backend logs every request, every created todo and every rejection, and enforces the 140 character limit in the database schema as well. `scripts/install-monitoring.ps1` installs Prometheus, Loki and Grafana.

## Exercises 3.1 to 3.12 scaffolding (2026-12-18)

NOT deployed or verified — the GKE chapter needs a billable Google Cloud
project, so these are version-controlled artifacts to finish once a cluster
exists. See GKE_DEPLOYMENT.md.

- 3.1 Pingpong GKE — LoadBalancer service (gke/exercises/loadbalancer).
- 3.2 Back to Ingress — GKE Ingress + BackendConfig health checks; ping-pong now answers at / as well as /pingpong (gke/exercises/ingress).
- 3.3 To the Gateway — Gateway + HTTPRoute (gke/exercises/gateway).
- 3.4 Rewritten routing — URLRewrite filter maps external /pingpong to internal /.
- 3.5 Kustomize + deploy — gke/project base and overlays/project.
- 3.6 Automatic deployment — .github/workflows/deploy.yaml; todo-app uses Recreate because its PVC is ReadWriteOnce.
- 3.7 Branch environments — deploy workflow uses overlays/branch, one namespace per branch, main stays in project.
- 3.8 Delete branch deletes environment — .github/workflows/cleanup.yaml on branch deletion.
- 3.9 DBaaS vs DIY — written comparison in README.md. COMPLETE (no cluster needed).
- 3.10 Database backup to Cloud Storage — pg_dump CronJob uploading to a GCS bucket (overlays/project/backup-cronjob.yaml).
- 3.11 Resource requests and limits — set on every container under gke/.
- 3.12 GKE monitoring — docs/3.12-gke-logs.md; screenshot to be captured after deploy.
