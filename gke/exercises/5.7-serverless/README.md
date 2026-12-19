# Exercise 5.7 — Ping-pong on serverless (Knative) — UNTESTED scaffold

Make the Ping-pong service run on Knative. These manifests are a starting
point; Knative + sslip.io routing is fiddly, so expect to adjust on the cluster.

## Steps

1. Install Knative Serving (exercise 5.6). The course does this on a fresh
   k3d cluster created without Traefik:
   ```
   k3d cluster create --port 8082:30080@agent:0 -p 8081:80@loadbalancer --agents 2 \
     --k3s-arg "--disable=traefik@server:0" --image rancher/k3s:v1.34.1-k3s1
   ```
   Then follow the Knative install guide (network layer: Kourier; DNS: Magic
   DNS / sslip.io). If pods CrashLoop, read the crashing pod's logs for the fix.

2. Replace the ping-pong Deployment with the Knative Service:
   ```
   kubectl delete deployment ping-pong -n exercises --ignore-not-found
   kubectl apply -f gke/exercises/5.7-serverless/pingpong-ksvc.yaml
   kubectl get ksvc -n exercises        # note the URL
   ```

3. Point the Log output reader at the Knative service using the **fully
   qualified** DNS name (avoids host-routing issues):
   ```
   PING_PONG_URL = http://pingpong.exercises.svc.cluster.local/pings
   ```

4. To reach /pingpong from the browser, set the hostname in the URL-rewrite
   rule (sslip.io IP varies per cluster — get yours from `kubectl get ksvc`):
   ```yaml
   rules:
     - matches:
         - path: { type: PathPrefix, value: /pingpong }
       filters:
         - type: URLRewrite
           urlRewrite:
             hostname: pingpong.exercises.<cluster-ip>.sslip.io
             path: { type: ReplacePrefixMatch, replacePrefixMatch: / }
   ```

The submission is proof Ping-pong serves via Knative (e.g. `kubectl get ksvc`
plus a working request).
