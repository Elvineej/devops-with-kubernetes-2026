# Chapter 6 — Under the hood (5.x exercises)

Status of the chapter 6 exercises. 5.1 and 5.4 have been verified on running
clusters. The service mesh and serverless exercises still need live setup.

| Exercise | What it asks | Here |
| --- | --- | --- |
| 5.1 DIY CRD & Controller | A `DummySite` resource + controller that copies a website | **Live verified on k3d** — [`crd-dummysite/`](crd-dummysite) |
| 5.2 Getting started with Istio | Install Istio ambient, deploy the sample app, view it in Kiali | Guide below; cluster-only |
| 5.3 Istio for your own app | Deploy an app into the mesh, do a canary split, view in Kiali | [`istio/hello.yaml`](istio/hello.yaml), [`istio/hello-canary.yaml`](istio/hello-canary.yaml) |
| 5.4 Wikipedia with init and sidecar | Serve downloaded Wikipedia pages through nginx and a shared volume | **Live verified on GKE** — [`chapter6/wikipedia/`](chapter6/wikipedia) |

The "Kubernetes internals" page of chapter 6 is explanatory and has no
build exercise.

## Istio (5.2 / 5.3) — how to run

Istio ambient mode needs a cluster. On k3d, enable the Gateway API first
(see the chapter 3 GKE guide), then:

    # install the Istio CLI, then
    istioctl install --set profile=ambient --skip-confirmation
    kubectl label namespace default istio.io/dataplane-mode=ambient

Install Prometheus and Kiali as the course material describes (Kiali's
`prometheus.url` should point at your Prometheus service, e.g.
`http://prom-prometheus-server.monitoring:80`).

- **5.2**: follow the Istio "getting started" sample-app walkthrough, generate
  traffic, and capture the Kiali graph as the screenshot the exercise wants.
- **5.3**: `kubectl apply -f istio/hello.yaml`, generate traffic, then
  `kubectl apply -f istio/hello-canary.yaml` and watch the 75/25 split in
  Kiali.

None of the Istio steps are verified here — they need the cluster and the
mesh installed.
