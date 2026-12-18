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
