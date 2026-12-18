import unittest

import resources


class ChildManifestTest(unittest.TestCase):
    def setUp(self):
        self.children = resources.children('example', 'default', 'https://example.com/')
        self.kinds = {c['kind']: c for c in self.children}

    def test_creates_a_service_and_a_deployment(self):
        self.assertEqual(set(self.kinds), {'Service', 'Deployment'})

    def test_names_are_derived_from_the_site(self):
        for child in self.children:
            self.assertEqual(child['metadata']['name'], 'dummysite-example')
            self.assertEqual(child['metadata']['namespace'], 'default')

    def test_children_are_labelled_as_managed(self):
        for child in self.children:
            self.assertEqual(child['metadata']['labels']['app.kubernetes.io/managed-by'],
                             resources.MANAGED_BY)
            self.assertEqual(child['metadata']['labels']['dummysite'], 'example')

    def test_init_container_fetches_the_requested_url(self):
        init = self.kinds['Deployment']['spec']['template']['spec']['initContainers'][0]
        env = {e['name']: e['value'] for e in init['env']}
        self.assertEqual(env['WEBSITE_URL'], 'https://example.com/')
        self.assertIn('curl', ' '.join(init['args']))

    def test_url_is_passed_through_the_environment_not_interpolated_into_the_command(self):
        # Guards against shell injection via website_url: the value must only
        # appear as an env var, never spliced into the command string.
        evil = 'https://example.com/"; rm -rf /; echo "'
        deploy = resources.deployment_manifest('x', 'default', evil)
        init = deploy['spec']['template']['spec']['initContainers'][0]
        self.assertNotIn('rm -rf', ' '.join(init['args']))
        self.assertEqual(init['env'][0]['value'], evil)

    def test_service_targets_nginx_port(self):
        self.assertEqual(self.kinds['Service']['spec']['ports'][0]['targetPort'], 80)

    def test_selector_matches_the_deployment_pod_labels(self):
        svc_selector = self.kinds['Service']['spec']['selector']
        pod_labels = self.kinds['Deployment']['spec']['template']['metadata']['labels']
        for key, value in svc_selector.items():
            self.assertEqual(pod_labels[key], value)


class EventHandlingTest(unittest.TestCase):
    def test_extract_site_reads_identity_and_spec(self):
        site = resources.extract_site({
            'metadata': {'name': 'doomsday', 'namespace': 'web'},
            'spec': {'website_url': 'https://example.com/'},
        })
        self.assertEqual(site, {'name': 'doomsday', 'namespace': 'web',
                                'website_url': 'https://example.com/'})

    def test_extract_site_defaults_namespace(self):
        site = resources.extract_site({'metadata': {'name': 'x'}, 'spec': {'website_url': 'u'}})
        self.assertEqual(site['namespace'], 'default')

    def test_decide_action(self):
        self.assertEqual(resources.decide_action('ADDED'), 'create')
        self.assertEqual(resources.decide_action('DELETED'), 'cleanup')
        for other in ('MODIFIED', 'BOOKMARK', 'ERROR', ''):
            self.assertEqual(resources.decide_action(other), 'ignore')


if __name__ == '__main__':
    unittest.main()
