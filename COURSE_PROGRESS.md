# DevOps with Kubernetes 2026 — Course Progress

## Verified environment
- Docker Engine: operational.
- k3d: 5.9.0.
- Kubernetes: three Ready nodes.
- Kubernetes API readiness: passed.
- Nginx deployment rollout: passed.
- HTTP smoke test: HTTP 200.
- Helm: installed.
- GitHub CLI: installed at C:\Program Files\GitHub CLI\gh.exe.

## Official course requirements
- Edition: DevOps with Kubernetes 2026.
- Deadline: 31 January 2027.
- Credits: 5 ECTS.
- Total assessed exercises: 55.
- Target: all 55 exercises.
- Highest grade threshold: 50 exercises.
- Chapter 1 preliminary exercise requires separate tracking.
- Chapter 4 requires cloud infrastructure; do not activate billable resources without explicit authorization.
- Course-specific LLM guidance retrieved from official Chapter 1. Configuration assistance, explanations and debugging are permitted; the student remains responsible for understanding and correctness.

## Coursework
- Implemented and locally tested assessed exercises: 9/55 (Exercises 1.1–1.9). NodePort networking verified internally and through Windows host HTTP access. Exercise 1.5 passed HTTP and Microsoft Edge browser verification through Kubernetes port forwarding. Exercise 1.4 passed server-side manifest validation, rollout verification, startup log verification and automated Python testing. Git commit and official submission tracked separately.
- Exercise 1.1: successful Docker build, automated test, Kubernetes rollout and timestamped log verification.
- Exercise 1.1 committed locally as 4383182.
- Exercise 1.2: Python compilation, automated HTTP test, Docker build, k3d image import and Kubernetes rollout passed. Startup logs confirmed Server started in port 3000. Pod Running, 1/1 ready, zero restarts.
- Exercise 1.2 committed locally as e61f620.
- Exercise 1.3: manifest validation, application, restart, rollout and replacement pod logs passed. Pod 1/1 Running with zero restarts; five consecutive timestamped entries confirmed.
- Independent student understanding and official submission remain pending.
- Submitted exercises: none verified.
- Officially accepted exercises: none verified.
- Complete exercise inventory: pending.
- Course-specific AI guidance located: LLMs may assist with configurations, debugging and conceptual explanations. Students remain responsible for understanding and correctness. Full guidance must be retained in COURSE_REQUIREMENTS.md.

## Blockers
- Arena backend unavailable.
- Tavily quota exhausted.
- Native Ubuntu Docker integration unavailable; Windows Docker operational.
- GitHub authentication pending.
- Approximately 1.2 GB available physical memory at last measurement.

## Next action
Extract official course material using UTF-8 encoding, identify exercise requirements and AI restrictions, construct the complete exercise checklist and proceed with permitted learning activities. Do not recreate the working Kubernetes cluster.
## Update 2026-12-18 — exercises 1.10 to 1.13 implemented
- Implemented and unit-tested exercises 1.10, 1.11, 1.12 and 1.13; 28 automated tests pass.
- Log output now runs as writer and reader containers sharing an emptyDir volume.
- Ping-pong and log output share a local PersistentVolume for the request count.
- Todo application caches a Lorem Picsum image on its own PersistentVolume and serves the todo input, send button and list.
- README.md added to satisfy the course repository requirement.
- Docker and kubectl were not reachable from this session, so no image build, image import, deployment or HTTP verification was performed for these four exercises.
- `scripts/verify.ps1` performs the full build, import, apply and HTTP verification in one run on the Windows host.
- Implemented and locally unit-tested assessed exercises: 13/55. Runtime-verified in the cluster: 9/55 (1.1-1.9).
- GitHub authentication, releases and official submissions remain pending.

## Update 2026-12-18 — local cluster verification

- All six application unit test suites passed. The deployment verification built and imported all six images and rolled out both databases and all four application deployments.
- The todo image claim in `project` was initially blocked by an older volume bound to `default`. A separate project volume was created; the new claim is bound and the app serves and caches images.
- The older course deployments in `default` were removed after their replacements in `exercises` and `project` were healthy. The old volume claims were retained.
- HTTP checks passed for the reader, sequential Ping-pong responses, todo creation and rejection, image caching, request logs, and database persistence after restarts.
- The first reminder Job failed because Wikipedia returned HTTP 403. An identifying User-Agent and redirect URL normalization fixed it; a subsequent Job completed and created a Wikipedia todo (HTTP 201).
- Exercise 4.1 readiness endpoints and probes were added. Unit tests cover dependency failure responses, server-side manifest validation passed, and both deployments rolled out. The course's full database-removal scenario has not been run.
- The full verification script's first run reported two failures: the old `default` deployments and the reminder Job. Both were fixed and verified with focused checks; a complete second run has not been performed.
- GKE exercises remain local scaffolding because no Google Cloud project is available. GitHub releases and course submissions remain pending because GitHub authentication is unavailable.

## Update 2026-12-18 — GitHub repository

- Public repository created: https://github.com/Elvineej/devops-with-kubernetes-2026.
- Local `main` pushed to GitHub. Releases for exercises 1.1–1.9 were published and linked from the README.
- Remaining exercise releases and all course submissions are pending. GKE scaffolding remains local and undeployed.

## Update 2026-12-18 — exercises 4.1 and 4.2

- Exercise 4.1 outage test passed in k3d: with Ping-pong PostgreSQL scaled to zero, Ping-pong was 0/1 ready and Log output was 1/2 ready. Both returned to full readiness after PostgreSQL was restored, with no application restarts.
- Exercise 4.2 added backend database readiness, frontend dependency readiness, a break button, and a liveness probe. Unit tests passed. In k3d, pressing the button caused two failed liveness probes, one container restart, and recovery to ready.
- These local checks do not constitute official course submission or acceptance.

## Update 2026-12-18 — exercise 4.5

- Added stable todo IDs and a Done state in the todo backend, with a database migration for existing rows.
- `PUT /todos/<id>` marks a todo Done; the front end renders its state and provides a Done button.
- Unit tests passed. In k3d, the PostgreSQL-backed API changed a new todo from `done: false` to `done: true`; the page rendered the completed item, and the Done button updated a second todo.
- Official submission and acceptance remain pending.

## Update 2026-12-18 — exercises 2.1 to 2.10 implemented
- Implemented exercises 2.1 through 2.10; 72 automated tests pass locally across six applications.
- New services: `todo-backend` (todos in Postgres, request logging, 140 character limit) and `todo-cron` (hourly Wikipedia reminder CronJob).
- Log output and Ping-pong now talk over HTTP instead of a shared volume, and both counters live in Postgres StatefulSets.
- Workloads moved into the `exercises` and `project` namespaces.
- Implemented and locally unit-tested assessed exercises: 23/55. Runtime-verified in the cluster: 9/55 (1.1-1.9).
- Exercises 3.1 to 3.12 require Google Kubernetes Engine and were not started: billable infrastructure needs explicit authorization.
- Chapter 5 and 6 material has not been retrieved, so the remaining 20 exercises are not yet identified.
- GitHub authentication, releases and official submissions remain pending.

## Update 2026-12-18 — chapter 3 (GKE) scaffolding written
- Wrote all chapter 3 artifacts: Kustomize base and overlays, LoadBalancer/Ingress/Gateway manifests with URL rewrite, backup CronJob, resource limits, and GitHub Actions deploy and cleanup workflows.
- Exercise 3.9 (DBaaS vs DIY) is written in full in the README and needs no cluster.
- Ping-pong now also answers at / (needed for the GKE Ingress and the Gateway rewrite); 72 local tests still pass (ping-pong now 11).
- Nothing in chapter 3 is deployed or verified: GKE needs a billable Google Cloud project, which requires the student's explicit authorization and account.
- Chapters 5 and 6 material could not be retrieved this session (web fetch usage limit); the final ~20 assessed exercises remain unidentified.
- Assessed exercises: 13 runtime-verified locally need re-verification after the chapter 2 refactor; 23 implemented and locally tested (1.1-1.13, 2.1-2.10); 1 written (3.9); 11 scaffolded only (3.1-3.8, 3.10-3.12).
- GitHub authentication, releases and official submissions remain pending — still the main blocker before the 31 January deadline.

## Update 2026-12-18 — chapter 6 (5.x) exercises
- Division of labour: another agent is handling chapter 5 (4.x); this agent took chapter 6 (5.x) to avoid collisions.
- Exercise 5.1 (DIY CRD & Controller) implemented: a DummySite CRD plus a dependency-free Python controller that watches the API and creates an nginx Deployment + Service copying the requested website. 10 unit tests pass (templating, label/selector wiring, shell-injection guard, event-to-action logic). Live watch loop needs a cluster.
- Exercises 5.2/5.3 (Istio ambient service mesh): manifests (hello app, Gateway, canary split) and a run guide added under istio/ and CHAPTER6.md. These are install-and-observe tasks, submitted as Kiali screenshots — not verifiable here.
- The Kubernetes-internals page of chapter 6 is conceptual (no build exercise).
- Chapter 6 material read via the built-in browser (course site is an SPA; plain fetch returns only the shell).
- GitHub submission still pending; user is handling gh authentication.

## Update 2026-12-18 — chapter 5 gaps completed (other agent stopped)
- The other agent stopped after 4.1, 4.2, 4.5; took over the rest of chapter 5.
- 4.6 broadcaster: new standalone service (NATS queue group → external chat webhook, no duplicates when scaled to 6); backend now publishes todo events to NATS via a dependency-free events.py helper (best-effort, never blocks a save). Unit tests pass (broadcaster 8, backend 28 including events).
- 4.4 canary: Argo Rollouts Rollout + CPU-based AnalysisTemplate for Ping-pong under chapter5/canary/.
- 4.3 Prometheus: query recorded in CHAPTER5.md (cluster-only, screenshot submission).
- 4.7/4.8/4.9 GitOps: ArgoCD Application manifests under argocd/ plus staging and production overlays under gke/project/overlays/.
- All chapter 5 items need a live cluster (Argo Rollouts/ArgoCD/NATS/Prometheus) and are not verified here; 4.1/4.2/4.5 are the other agent's.
- Full local test sweep green across all 8 services.
- Course coverage now: chapters 1-2 implemented+tested; 3 scaffolded; 4.x (chapter 5) implemented/scaffolded; 5.1 implemented, 5.2-5.3 scaffolded (chapter 6). Remaining: GKE deployment + all GitHub submissions, both blocked on the user.

## Update 2026-12-19 — exercise 3.1 verified on GKE
- Google Cloud project sublime-amp-279916, Autopilot cluster "dwk" in europe-north1.
- Ping-pong built, pushed to Artifact Registry, deployed with a LoadBalancer; http://<LB-IP>/pingpong returned HTTP 200 "pong 0".
- 3.1 moved from scaffolded to verified; release tag points at the deploy commit.
- GKE pipeline (billing, cluster, registry, build/push, apply, LoadBalancer) proven end to end and reusable for the remaining GKE exercises.
- Cluster left running (costs credits) pending decision to continue or tear down.

## Update 2026-12-19 — GKE Gateway and project

- Exercises 3.3 and 3.4 were verified on the existing GKE cluster. The Gateway was initially blocked by Ingress-only BackendConfig annotations; removing those let the Gateway become Programmed with an external address. Its HealthCheckPolicies reported success. HTTP `/` returned Log output and `/pingpong` returned Ping-pong. The 3.4 HTTPRoute included a reconciled URLRewrite filter, and `/pingpong` returned HTTP 200 through the Gateway.
- Built and pushed `todo-app`, `todo-backend`, and `todo-cron` images tagged `3.5` to Artifact Registry. Deployed them, PostgreSQL, and the reminder CronJob into namespace `project` through Kustomize. All three Pods became Ready; the app successfully called the backend over the ClusterIP Service. An external Ingress address and end-to-end HTTP check are still pending, so 3.5 is not yet fully verified.
- The database password was generated into a cluster Secret and was not committed. The deployment script filters the placeholder Secret out of the Kustomize output.
- Additional course exercises 4.10 and 5.4–5.8 were identified in the published 2026 exercise list and still need work. The earlier 55-exercise count was incomplete.
- Exercise 3.5 external verification completed after the Ingress received address `34.54.59.48`: `GET /` returned HTTP 200; posting a new todo returned HTTP 303, and the todo appeared on the page. The three application/database Pods were Ready. The deployment script was added, but its full repeat run was interrupted during a slow GKE credential refresh; the equivalent build, render, apply, and HTTP steps were completed manually.

## Update 2026-12-19 — GitHub Actions and GKE backup

- Exercise 3.6: GitHub Actions run `50429444270` succeeded on main using keyless Google authentication. It built and pushed the three project images, applied Kustomize, and completed the app and backend rollouts.
- Exercise 3.7: pushing branch `exercise-3-7-test` created its own GKE namespace and completed deployment in run `50429724885`.
- Exercise 3.8: deleting that branch triggered run `50429974513`; it completed and the test namespace disappeared. The main `project` namespace and its Pods remained healthy.
- Exercise 3.10: the daily backup CronJob uses a Kubernetes ServiceAccount linked to a Google service account by GKE Workload Identity. Manual Job `todo-backup-manual-2` completed and wrote a compressed dump to the regional Cloud Storage bucket. A downloaded copy decompressed to 2,125 bytes of SQL. The first manual Job failed while IAM permissions propagated and because object read permission was needed; the bucket now grants both object creator and viewer to the backup identity.
- Exercise 3.11: all project application and database containers have resource requests and limits. In GKE, the ready Pods used about 1m CPU / 17Mi for the app, 1m / 24Mi for the backend, and 27m / 57Mi for PostgreSQL, below their live limits of 100m / 64Mi, 100m / 64Mi, and 250m / 256Mi respectively. GKE Autopilot adjusted the lower requests upward on the application Pods.

## Update 2026-12-19 — exercise 3.12 Cloud Logging

- A new todo was created through the live GKE Ingress. Cloud Logging returned the matching `todo-backend` event at 10:51:47 UTC in namespace `project`. The genuine Logs Explorer screenshot is in `docs/3.12-gke-logs.jpg`.
- GitHub Actions run `50431037461` succeeded after the 3.10 and 3.11 changes were pushed.

## Update 2026-12-19 — GitOps on GKE

- Installed Argo CD on GKE using server-side apply and deployed the Log output Application from the public repository. The replacement pod rolled out with both containers Ready; Argo CD reported `Synced` and `Healthy` (exercise 4.7).
- Deployed the project Application from the same repository. Its first sync exposed placeholder registry image names; committed real Artifact Registry references and corrected resource requests to match GKE Autopilot. Argo CD then reported `Synced` and `Healthy`, and the todo Ingress returned HTTP 200.
- GitHub Actions now builds project images and commits the immutable image tag to the repository on main. The workflow run for commit `aa637dd` succeeded and its GitOps image commit was observed on main (exercise 4.8). Branch environments retain the direct deployment path.
- Exercises 4.9 and 4.10 still require separate staging/production environments and a separate configuration repository.

## Update 2026-12-19 — staging and production preparation

- NATS was installed on GKE with Helm. The staging project Argo CD Application synced and became healthy in namespace `project-staging`, with its own PostgreSQL Secret and PVCs. Its Ingress returned HTTP 200. Staging excludes the backup CronJob and sets the broadcaster webhook URL to empty.
- The staging broadcaster was temporarily scaled to six Ready replicas. A single todo creation through the backend produced exactly one matching broadcaster log line across all six Pods, confirming queue-group delivery without duplicates. It was returned to two replicas afterward.
- A production overlay now renders with the broadcaster and backup CronJob, and a separate Cloud Run Generic webhook receiver was deployed. Both generated Cloud Run URLs currently return a Google frontend 404 before any request reaches the container despite the service reporting Ready and public; production forwarding remains unverified.
- The production Argo CD Application requires an explicit Git tag; wildcard `targetRevision: "*"` could not resolve the application path. A tag-triggered GitHub Actions workflow now advances the Application's revision. A temporary Generic webhook capture URL was prepared for an end-to-end test while the Cloud Run routing issue remains.

## Update 2026-12-19 — production GitOps and broadcaster verified

- The `4.9-rc4` tag triggered GitHub Actions run `50481531563`, which advanced the production Argo CD Application to that exact tag. Argo CD reported `Synced` and `Healthy`; the production Ingress returned HTTP 200. Staging remained in its separate namespace and synced from main.
- A manual production backup Job completed and uploaded a compressed SQL dump to Cloud Storage. Staging has no backup CronJob.
- With six Ready broadcaster replicas in production, a test todo produced one matching broadcaster log and exactly one POST at the external Generic webhook capture service. The payload was `{"user":"bot","message":"A todo was created: six-prod-replicas-ack-verified"}`. Replicas were returned to two and Argo CD self-heal re-enabled.
- The external webhook capture URL is temporary (one hour). The separate Cloud Run receiver remains Ready but its public `run.app` URL returns a frontend 404, so a lasting production destination still needs to replace the test URL.

## Update 2026-12-19 — exercise 4.10 repository split

- Created public GitHub repository `Elvineej/devops-with-kubernetes-2026-config` and moved active project Kustomize manifests there. Argo CD's project, staging, and production Applications were switched to that repository and all reported `Synced` after migration.
- A dedicated write deploy key for the config repository is stored as the code repository's `CONFIG_DEPLOY_KEY` Actions secret. GitHub Actions run `50482222888` successfully built images and committed the main/staging image versions to the config repository. A first run exposed an accidentally passphrase-protected key; it was replaced and the failed run rerun successfully.
- The configuration base was corrected to keep image tags in each overlay independently. A render check showed project and staging on `d5fb0c2` while production remained on `eca3bc4`; the production live Deployment then switched to `eca3bc4`. The tag workflow still needs an end-to-end test against the new repository.

## Update 2026-12-19 — exercise 4.10 verified

- GitHub Actions run `50482644237` built images from the code repository and committed only project/staging image tags to the configuration repository. The production overlay retained its earlier tag, proving isolation between main commits and production.
- Pushing test tag `4.10-rc1` triggered run `50515229229`, which built the tagged code image and committed the production tag to the configuration repository. Argo CD synced that revision; production app and backend Deployments rolled out, and all three project Applications reported `Synced` and `Healthy`.
- The production Pod responded HTTP 200 internally. Its external GKE Ingress briefly returned HTTP 502 while the new backend health check propagated; external HTTP verification is being repeated before the final release.

## Update 2026-12-19 — final 4.10 and monitoring/canary verification

- The `4.10` tag triggered successful GitHub Actions run `50515704499`. Its production image references were committed to the separate config repository at `93104f7`; Argo CD reported `Synced` and `Healthy` for all project environments. The production Ingress returned HTTP 200. Release `4.10` was published.
- Installed Prometheus in namespace `monitoring`; a live query counted one pod created by a StatefulSet in that namespace. The course example uses a namespace named `prometheus` and expects three. The query pattern is the same; screenshot is in `docs/4.3-prometheus-query.png`.
- Installed Argo Rollouts and replaced Ping-pong with a Rollout. A deliberately low CPU threshold caused AnalysisRun `ping-pong-dbcbf954-2-1` to fail with value `0.023482968162122673`, aborting the update. The normal threshold was restored, and the stable Rollout is healthy with two available replicas. See `docs/4.4-canary-verification.md`.

## Update 2026-12-19 — chapter 6 live checks

- Exercise 5.1 was deployed to the local `k3d-k3s-default` cluster. The DummySite controller created the expected nginx Deployment and Service, which served the Example Domain page. Deletion initially failed with HTTP 403 due to missing `deletecollection` RBAC. After adding that permission, deleting the DummySite removed both child resources.
- Exercise 5.4 was deployed to GKE. Its init container downloaded the Kubernetes Wikipedia page, and both nginx and the random-page sidecar became Ready. A manual invocation of the sidecar download wrote a random page to the shared volume; nginx returned HTTP 200 for both pages. The recurring randomized sleep remains configured.

## Update 2026-12-19 (evening) — chapter 6 remaining exercises identified + offline ones built
- Full chapter 6 enumerated: 5.1 (CRD, done), 5.2 (Istio getting started), 5.3 (greeter service-mesh), 5.4 (Wikipedia init+sidecar, done), 5.5 (Rancher vs OpenShift), 5.6 (Knative serverless), 5.7 (Ping-pong serverless), 5.8 (CNCF landscape), 5.9 (the end / submit repo). With 0.1 preliminary, course total is 55.
- Built offline (no cluster): 5.5 written comparison (docs/5.5-platform-comparison.md), 5.8 landscape tool list (docs/5.8-cncf-landscape.md), and the greeter service for 5.3 (greeter/ with code, tests, Istio 75/25 split manifests). 3 greeter tests pass.
- Still need the cluster + screenshots (user): 5.2, 5.3 Kiali, 5.6, 5.7 serverless. 5.9 is just the repo URL, submitted last.
