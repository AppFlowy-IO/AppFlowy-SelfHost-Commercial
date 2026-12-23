"""Only the edge, Admin and AI can forward client IPs on the private Cloud network."""
import json
import subprocess
import unittest

from images import ROOT, clean_environment


class IpAccessConfigurationTests(unittest.TestCase):
    def render(self, *files, **values):
        arguments = ['docker', 'compose', '--env-file', 'deploy.env', '-p', 'ip-access-test',
                     '-f', 'docker-compose.yml']
        for file in files:
            arguments.extend(['-f', file])
        result = subprocess.run(
            [*arguments, 'config', '--format', 'json'], cwd=ROOT, capture_output=True,
            env={**clean_environment(), 'APPFLOWY_IP_ACCESS_PROXY_SUBNET': '10.222.44.0/28', **values},
            timeout=60)
        self.assertEqual(result.returncode, 0, 'Compose rendering failed')
        return json.loads(result.stdout)

    def test_signup_hook_can_be_configured_on_gotrue_only(self):
        enabled = 'GOTRUE_HOOK_BEFORE_USER_CREATED_ENABLED'
        uri = 'GOTRUE_HOOK_BEFORE_USER_CREATED_URI'
        base = self.render()['services']['gotrue']['environment']
        self.assertEqual(base[enabled], 'false')
        self.assertEqual(base[uri], 'pg-functions:///public/check_signup_whitelist')
        override = {enabled: 'true', uri: 'pg-functions:///public/test_signup'}
        for name, service in self.render(**override)['services'].items():
            env = service.get('environment', {})
            for key, value in override.items():
                self.assertEqual(env.get(key), value if name == 'gotrue' else None, name)

    def test_legacy_images_do_not_use_the_precheck_or_accept_forwarded_addresses(self):
        config = self.render()
        self.assertNotIn('ip_access', config['networks'])
        services = config['services']
        self.assertNotIn('APPFLOWY_ADMIN_TRUST_PROXY_IP', services['admin_frontend']['environment'])
        self.assertNotIn('APPFLOWY_IP_ACCESS_TRUSTED_PROXY_CIDRS',
                         services['appflowy_cloud']['environment'])

    def test_proxy_subnet_matches_cloud_trust_and_has_no_other_members(self):
        config = self.render('docker-compose.ip-access.yml')
        network = config['networks']['ip_access']
        self.assertTrue(network['internal'])
        subnet = network['ipam']['config'][0]['subnet']
        self.assertEqual(subnet, '10.222.44.0/28')
        services = config['services']
        members = {name for name, service in services.items()
                   if 'ip_access' in service.get('networks', {})}
        self.assertEqual(members, {'nginx', 'admin_frontend', 'ai', 'appflowy_cloud'})
        self.assertEqual(services['ai']['environment']['APPFLOWY_CLOUD_SERVICE_URL'],
                         'http://ip-access-cloud:8000')
        for name in ('admin_frontend', 'ai', 'appflowy_cloud', 'appflowy_mcp', 'gotrue'):
            self.assertFalse(services[name].get('ports'), name)
            self.assertIn('default', services[name]['networks'])
        cloud = services['appflowy_cloud']
        self.assertIn('ip-access-cloud', cloud['networks']['ip_access']['aliases'])
        self.assertEqual(cloud['environment']['APPFLOWY_IP_ACCESS_TRUSTED_PROXY_CIDRS'], subnet)
        admin = services['admin_frontend']['environment']
        self.assertEqual(admin['APPFLOWY_ADMIN_TRUST_PROXY_IP'], 'true')
        self.assertEqual(admin['ADMIN_FRONTEND_APPFLOWY_CLOUD_URL'], 'http://ip-access-cloud:8000')
        mounts = [v for v in services['nginx']['volumes']
                  if v['target'].startswith('/etc/nginx/ip-access/')]
        self.assertEqual(len(mounts), 2)
        for mount in mounts:
            self.assertTrue(mount['read_only'])
            self.assertFalse(mount['bind'].get('create_host_path', False))
