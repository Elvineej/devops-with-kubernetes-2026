# Exercise 5.3 — Log app, the Service Mesh Edition (greeter)

A `greeter` service that answers `GET /` with a greeting, deployed in two
versions with a 75/25 Istio traffic split, so the Log output app can show a
greeting that varies by which greeter version served the request.

## Pieces

- `main.py` / `Dockerfile` — the greeter (greeting from the `GREETING` env var; v1 = "hello", v2 = "hey there").
- `manifests/greeter.yaml` — two versioned deployments, `greeter-svc`, `greeter-svc-1`, `greeter-svc-2`, and an `HTTPRoute` whose `parentRef` is `greeter-svc`, splitting 75% → v1 and 25% → v2.

## Log output integration (one change in the reader)

The reader already fetches the pong count over HTTP; add the greeter the same
way. Set `GREETER_URL=http://greeter-svc` on the reader and have it `GET` that
URL and prepend the greeting to the status line, e.g.:

    hello 2026-12-19T…Z: <uuid>. Ping / Pongs: 3

(Keep it best-effort like the pong fetch — a greeter outage shouldn't break the
page.) The reader is now wired: it reads `GREETER_URL` and prepends the greeting to
the status line, best-effort (14 reader tests pass). Set `GREETER_URL=http://greeter-svc`
on the reader deployment to enable it.

## Run (needs Istio ambient on the cluster)

    docker build -t europe-north1-docker.pkg.dev/<project>/dwk/greeter:gke greeter
    docker push  europe-north1-docker.pkg.dev/<project>/dwk/greeter:gke
    kubectl label namespace exercises istio.io/dataplane-mode=ambient --overwrite
    kubectl apply -f greeter/manifests/greeter.yaml

Generate traffic to the Log output app and confirm in **Kiali** that greeter
traffic splits ~75/25 between v1 and v2 (that Kiali graph is the submission).

## Tests

    python -m unittest discover -s greeter
