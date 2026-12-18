"""DummySite controller.

Watches DummySite custom resources and, for each one, creates an nginx
Deployment and a Service that serve a copy of the requested website. When a
DummySite is deleted, its children are removed.

Talks to the Kubernetes API directly over REST using the in-cluster service
account, so the image needs no client library.
"""
import json
import os
import ssl
import time
import urllib.request
from urllib.error import HTTPError

import resources

SA = '/var/run/secrets/kubernetes.io/serviceaccount'
API = f"https://{os.environ.get('KUBERNETES_SERVICE_HOST', 'kubernetes.default.svc')}:" \
      f"{os.environ.get('KUBERNETES_SERVICE_PORT', '443')}"


def _token():
    with open(f'{SA}/token', encoding='utf-8') as handle:
        return handle.read().strip()


def _context():
    return ssl.create_default_context(cafile=f'{SA}/ca.crt')


def request(method, path, body=None):
    url = API + path
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Authorization', f'Bearer {_token()}')
    req.add_header('Accept', 'application/json')
    if data is not None:
        req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, context=_context(), timeout=30) as response:
        raw = response.read().decode('utf-8')
        return json.loads(raw) if raw else {}


def apply(manifest):
    """Create a child object, treating an existing one as success."""
    kind = manifest['kind']
    namespace = manifest['metadata']['namespace']
    if kind == 'Deployment':
        path = f'/apis/apps/v1/namespaces/{namespace}/deployments'
    elif kind == 'Service':
        path = f'/api/v1/namespaces/{namespace}/services'
    else:
        raise ValueError(f'unsupported kind {kind}')
    try:
        request('POST', path, manifest)
        print(f'created {kind}/{manifest["metadata"]["name"]} in {namespace}', flush=True)
    except HTTPError as error:
        if error.code == 409:
            print(f'{kind}/{manifest["metadata"]["name"]} already exists', flush=True)
        else:
            raise


def delete_children(site_name, namespace):
    selector = f'dummysite={site_name}'
    for path in (
        f'/apis/apps/v1/namespaces/{namespace}/deployments?labelSelector={selector}',
        f'/api/v1/namespaces/{namespace}/services?labelSelector={selector}',
    ):
        try:
            request('DELETE', path)
        except HTTPError as error:
            if error.code not in (404,):
                raise
    print(f'cleaned up children of dummysite/{site_name} in {namespace}', flush=True)


def handle(event):
    action = resources.decide_action(event.get('type'))
    site = resources.extract_site(event.get('object', {}))
    if not site['name']:
        return
    if action == 'create':
        if not site['website_url']:
            print(f'dummysite/{site["name"]} has no website_url, skipping', flush=True)
            return
        for manifest in resources.children(site['name'], site['namespace'], site['website_url']):
            apply(manifest)
    elif action == 'cleanup':
        delete_children(site['name'], site['namespace'])


def watch():
    path = f'/apis/{resources.GROUP}/{resources.VERSION}/{resources.PLURAL}?watch=true'
    url = API + path
    req = urllib.request.Request(url, method='GET')
    req.add_header('Authorization', f'Bearer {_token()}')
    req.add_header('Accept', 'application/json')
    with urllib.request.urlopen(req, context=_context(), timeout=600) as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            try:
                handle(event)
            except Exception as error:  # noqa: BLE001 - one bad event must not kill the loop
                print(f'error handling event: {error}', flush=True)


def main():
    print('DummySite controller started', flush=True)
    while True:
        try:
            watch()
        except Exception as error:  # noqa: BLE001 - reconnect on any watch failure
            print(f'watch stream ended ({error}), reconnecting in 5s', flush=True)
            time.sleep(5)


if __name__ == '__main__':
    main()
