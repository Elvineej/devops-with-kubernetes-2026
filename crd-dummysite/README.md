# Exercise 5.1 — DIY CRD & Controller (DummySite)

A `DummySite` custom resource and a controller that, for each `DummySite`,
creates an nginx Deployment and a Service serving a copy of the requested
website.

## How it works

- `DummySite` (group `dwk.io`, version `v1`) has one field, `website_url`.
- The controller ([`controller/`](controller)) watches the DummySite API over
  REST using its in-cluster service account (no client library needed).
- On an `ADDED` event it creates a `Service` and a `Deployment`
  (`dummysite-<name>`). The deployment's init container `curl`s `website_url`
  into a shared volume as `index.html`, which nginx then serves.
- On a `DELETED` event it removes those children (matched by the
  `dummysite=<name>` label).

The URL is passed to the init container as an environment variable, never
spliced into the shell command, so a crafted `website_url` cannot inject
shell commands (there is a unit test for this).

## Files

- `manifests/resourcedefinition.yaml` — the `DummySite` CRD.
- `manifests/serviceaccount.yaml`, `clusterrole.yaml`, `clusterrolebinding.yaml` — RBAC so the controller may watch DummySites and manage Deployments/Services cluster-wide.
- `manifests/deployment.yaml` — the controller (replace `DUMMYSITE_CONTROLLER_IMAGE`).
- `manifests/example-dummysite.yaml` — a sample resource for `https://example.com/`.
- `controller/` — `resources.py` (pure templating + event logic, unit tested), `main.py` (the watch loop), `Dockerfile`.

## Build and run

    docker build -t dummysite-controller:5.1 crd-dummysite/controller
    # import into the cluster (k3d) or push to your registry, then set the
    # image in manifests/deployment.yaml
    kubectl apply -f crd-dummysite/manifests/resourcedefinition.yaml
    kubectl apply -f crd-dummysite/manifests/serviceaccount.yaml
    kubectl apply -f crd-dummysite/manifests/clusterrole.yaml
    kubectl apply -f crd-dummysite/manifests/clusterrolebinding.yaml
    kubectl apply -f crd-dummysite/manifests/deployment.yaml
    kubectl apply -f crd-dummysite/manifests/example-dummysite.yaml

Then the required workflow from the exercise succeeds (role, account and
binding; deployment; DummySite). Check it:

    kubectl get dummysite
    kubectl get deploy,svc -l app.kubernetes.io/managed-by=dummysite-controller
    kubectl port-forward svc/dummysite-example 8088:80
    curl http://localhost:8088/     # a copy of example.com

Deleting the DummySite removes the deployment and service:

    kubectl delete dummysite example

## Tests

    python -m unittest discover -s crd-dummysite/controller

The tests cover the child-manifest templating, the label/selector wiring, the
shell-injection guard, and the event-to-action decision. On 2026-12-19 the live
watch loop was also verified on `k3d-k3s-default`: it created an nginx
Deployment and Service for `example`, served the Example Domain page, and
deleted both children when the DummySite was deleted. The live test caught a
missing `deletecollection` RBAC permission, which is now included.
