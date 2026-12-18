# Exercise 4.6 — broadcaster

A separate service that forwards todo status messages to an external chat
service. The todo backend publishes an event to NATS whenever a todo is
created or updated; the broadcaster subscribes and forwards each event.

## No duplicates when scaled

The broadcaster subscribes with a NATS **queue group** (`NATS_QUEUE_GROUP`),
so each published message is delivered to exactly one replica. It can be
scaled to 6 replicas (as the exercise asks) without any message being sent
twice. A dropped message (e.g. a replica restarting) is acceptable; a
duplicate is not, which the queue group prevents.

## External service

`GENERIC_WEBHOOK_URL` receives a POST of `{"user": "bot", "message": "..."}`.
Point it at a Discord/Slack/Telegram webhook, or any endpoint of that shape.

## Backend integration

The backend publishes with the dependency-free `todo-backend/events.py`
helper (raw NATS protocol over a socket, best-effort) on create and update.
Set `NATS_URL` on the backend to enable it; if unset, publishing is a no-op
and todos still save normally.

## Install NATS

    helm repo add nats https://nats-io.github.io/k8s/helm/charts/
    helm repo update
    helm upgrade --install my-nats nats/nats --namespace nats --create-namespace

## Run

    docker build -t todo-broadcaster:4.6 todo-broadcaster
    # import into k3d or push to your registry
    kubectl apply -f todo-broadcaster/manifests/
    kubectl scale deployment/todo-broadcaster -n project --replicas=6   # the 6-replica test

## Tests

    python -m unittest discover -s todo-broadcaster

Covers event parsing, the generic payload shape, and the forward path with a
fake sender. The live NATS subscription needs a broker and is not unit tested.
