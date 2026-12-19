# Deploying to Google Kubernetes Engine

These are the chapter 3 (GKE) exercises. Exercises 3.1–3.8 and 3.10–3.12
have been deployed and verified in project `sublime-amp-279916`, cluster
`dwk` in `europe-north1`. See `COURSE_PROGRESS.md` for the verification record.
The GKE cluster and its load balancers remain running and consume credits.

Exercise 4.10 moves the active project GitOps manifests to the separate
[configuration repository](https://github.com/Elvineej/devops-with-kubernetes-2026-config).
The manifests under `gke/project/` here remain as the chapter 3 exercise
record and for branch environments. Main and tag workflows write image
versions to the configuration repository, which Argo CD watches.

## Placeholders to replace

| Placeholder | Where | Meaning |
| --- | --- | --- |
| `PROJECT_ID` | `gke/**`, workflows | your Google Cloud project id |
| `CHANGE_ME` | `gke/**/secret`, `base/*secret*` | the Postgres password |
| `CHANGE_ME_BUCKET` | `gke/project/overlays/project/backup-cronjob.yaml` | `gs://...` backup bucket |
| `LOG_OUTPUT_WRITER_IMAGE` etc. | `gke/exercises/base/*` | Artifact Registry image refs |
| `europe-north1` / `dwk` | `gke/project/base/kustomization.yaml`, workflows | your AR location and repo |

## One-time Google Cloud setup

    gcloud auth login
    gcloud config set project PROJECT_ID
    gcloud services enable container.googleapis.com artifactregistry.googleapis.com
    gcloud artifacts repositories create dwk --repository-format=docker --location=europe-north1
    gcloud container clusters create-auto dwk --location=europe-north1
    gcloud container clusters get-credentials dwk --location=europe-north1

Enable the Gateway API (needed for 3.3 / 3.4):

    gcloud container clusters update dwk --location=europe-north1 --gateway-api=standard

## Build and push the images

    REG=europe-north1-docker.pkg.dev/PROJECT_ID/dwk
    gcloud auth configure-docker europe-north1-docker.pkg.dev
    for app in log-output/writer log-output/reader ping-pong todo-app todo-backend todo-cron; do
      name=$(basename "$app"); [ "$app" = "log-output/writer" ] && name=log-output-writer
      [ "$app" = "log-output/reader" ] && name=log-output-reader
      docker build -t "$REG/$name:gke" "$app" && docker push "$REG/$name:gke"
    done

## Exercises

- **3.1 Pingpong GKE** — apply `gke/exercises/base` then
  `gke/exercises/loadbalancer/ping-pong-loadbalancer.yaml`; hit the external
  IP at `/pingpong`.
- **3.2 Back to Ingress** — apply `gke/exercises/ingress/ingress.yaml`
  instead; Log output at `/`, Ping-pong at `/pingpong`.
- **3.3 To the Gateway** — replace the Ingress with
  `gke/exercises/gateway/` (Gateway + HTTPRoute).
- **3.4 Rewritten routing** — already in the HTTPRoute: the `URLRewrite`
  filter maps external `/pingpong` to internal `/`, and the app answers at
  `/`.
- **3.5 Kustomize + deploy** — `kubectl apply -k gke/project/overlays/project`
  (the main environment, namespace `project`).
- **3.6 Automatic deployment** — `.github/workflows/deploy.yaml`; note the
  todo-app uses the `Recreate` strategy because its PVC is `ReadWriteOnce`.
- **3.7 Branch environments** — the same workflow deploys non-main branches
  into a namespace named after the branch, via
  `gke/project/overlays/branch`.
- **3.8 Delete branch deletes environment** —
  `.github/workflows/cleanup.yaml` runs on branch deletion.
- **3.9 DBaaS vs DIY** — written up in `README.md`.
- **3.10 Database backup to Cloud Storage** — `backup-cronjob.yaml` in the
  project overlay runs daily using GKE Workload Identity. The manual test Job
  uploaded a gzip compressed SQL dump to the project backup bucket.
- **3.11 Resource requests and limits** — set on every container in `gke/`.
- **3.12 GKE monitoring** — see the verified Cloud Logging query and
  [screenshot](docs/3.12-gke-logs.jpg).

## Required GitHub repository secrets (for the workflows)

`GKE_PROJECT`, `GKE_WIF_PROVIDER`, `GKE_DEPLOY_SA`, `GKE_CLUSTER`,
`GKE_LOCATION`, and `TODO_POSTGRES_PASSWORD`. The workflow uses GitHub OIDC
and Workload Identity Federation; it does not store a Google service-account
key. The main environment's backup CronJob is applied separately after its
bucket and workload identity are configured.
