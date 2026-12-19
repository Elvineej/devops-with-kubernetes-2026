# Exercise 5.4 — Wikipedia with init and sidecar

Apply [`deployment.yaml`](deployment.yaml) to the `exercises` namespace. The
init container downloads the Kubernetes Wikipedia page into a shared
`emptyDir`. The nginx container mounts that directory as its public www root.
The sidecar sleeps for a random 300–900 seconds, then downloads a random
Wikipedia page and atomically replaces `/random.html` in the same volume.

On 2026-12-19 this was deployed to the `dwk` GKE cluster. The init container
exited successfully after downloading 606586 bytes. Both app containers became
Ready. A manual invocation of the sidecar's download command saved 103679
bytes, and nginx returned HTTP 200 for both `/` and `/random.html`.

The normal 5–15 minute sidecar schedule remains active in the running pod. The
manual invocation verified its download and shared-volume behavior without
waiting for a random timer.
