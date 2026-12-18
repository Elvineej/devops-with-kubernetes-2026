"""Pure helpers for the DummySite controller.

Kept free of any Kubernetes I/O so the templating and the event-to-action
decision can be unit tested without a cluster.
"""

GROUP = 'dwk.io'
VERSION = 'v1'
PLURAL = 'dummysites'
# Label that marks every child object this controller owns.
MANAGED_BY = 'dummysite-controller'


def child_name(site_name):
    return f'dummysite-{site_name}'


def common_labels(site_name):
    return {
        'app': child_name(site_name),
        'app.kubernetes.io/managed-by': MANAGED_BY,
        'dummysite': site_name,
    }


def deployment_manifest(site_name, namespace, website_url):
    """An nginx deployment whose init container downloads the page once."""
    labels = common_labels(site_name)
    return {
        'apiVersion': 'apps/v1',
        'kind': 'Deployment',
        'metadata': {'name': child_name(site_name), 'namespace': namespace, 'labels': labels},
        'spec': {
            'replicas': 1,
            'selector': {'matchLabels': {'app': labels['app']}},
            'template': {
                'metadata': {'labels': labels},
                'spec': {
                    'volumes': [{'name': 'html', 'emptyDir': {}}],
                    'initContainers': [{
                        'name': 'fetch',
                        'image': 'curlimages/curl:8.11.1',
                        'command': ['sh', '-c'],
                        # -L follows redirects, -o writes index.html; a failure
                        # still leaves a readable placeholder so nginx starts.
                        'args': [
                            'curl -fsSL "$WEBSITE_URL" -o /html/index.html '
                            '|| echo "<h1>Could not fetch $WEBSITE_URL</h1>" > /html/index.html'
                        ],
                        'env': [{'name': 'WEBSITE_URL', 'value': website_url}],
                        'volumeMounts': [{'name': 'html', 'mountPath': '/html'}],
                    }],
                    'containers': [{
                        'name': 'nginx',
                        'image': 'nginx:1.27-alpine',
                        'ports': [{'containerPort': 80}],
                        'volumeMounts': [{'name': 'html', 'mountPath': '/usr/share/nginx/html'}],
                    }],
                },
            },
        },
    }


def service_manifest(site_name, namespace):
    labels = common_labels(site_name)
    return {
        'apiVersion': 'v1',
        'kind': 'Service',
        'metadata': {'name': child_name(site_name), 'namespace': namespace, 'labels': labels},
        'spec': {
            'selector': {'app': labels['app']},
            'ports': [{'port': 80, 'targetPort': 80, 'protocol': 'TCP'}],
        },
    }


def children(site_name, namespace, website_url):
    return [
        service_manifest(site_name, namespace),
        deployment_manifest(site_name, namespace, website_url),
    ]


def extract_site(event_object):
    """Pull the identity and spec out of a raw DummySite API object."""
    metadata = event_object.get('metadata', {})
    spec = event_object.get('spec', {})
    return {
        'name': metadata.get('name'),
        'namespace': metadata.get('namespace', 'default'),
        'website_url': spec.get('website_url'),
    }


def decide_action(event_type):
    """Map a watch event type to what the controller should do."""
    if event_type == 'ADDED':
        return 'create'
    if event_type == 'DELETED':
        return 'cleanup'
    # MODIFIED/BOOKMARK/errors: the desired children already match the spec
    # (website_url is immutable in our schema), so nothing to do.
    return 'ignore'
