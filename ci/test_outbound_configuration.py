"""Keep the application policy and deployment network in sync before first boot."""
import json
import subprocess
import unittest

from images import ROOT, clean_environment


class OutboundConfigurationTests(unittest.TestCase):
    def test_application_and_network_use_the_same_outbound_setting(self):
        for file in ('docker-compose.yml', 'docker-swarm/docker-stack.yml'):
            for setting in (None, '', 'false', 'true'):
                with self.subTest(file=file, setting=setting):
                    env = clean_environment()
                    if setting is not None:
                        # Empty simulates older env files that rely on the Compose fallback.
                        env['APPFLOWY_OUTBOUND_OFF'] = setting
                    outbound_off = setting == 'true'
                    result = subprocess.run(
                        ['docker', 'compose', '--env-file', 'deploy.env', '--profile', '*',
                         '-f', file, 'config', '--format', 'json'],
                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
                    self.assertEqual(result.returncode, 0, 'Compose rendering failed')
                    config = json.loads(result.stdout)
                    networks = config['networks']
                    self.assertEqual(networks['default'].get('internal', False), outbound_off)
                    services = config['services']
                    for name in ('appflowy_cloud', 'appflowy_worker', 'appflowy_search',
                                 'appflowy_mcp', 'ai'):
                        self.assertEqual(services[name]['environment']['APPFLOWY_OUTBOUND_OFF'],
                                         str(outbound_off).lower(), name)
                    self.assertIn('public_ingress', services['nginx']['networks'])
                    if outbound_off:
                        for name, service in services.items():
                            if name == 'nginx':
                                continue
                            self.assertIn('default', service['networks'], name)
                            for network in service['networks']:
                                self.assertTrue(networks[network].get('internal'), name)
