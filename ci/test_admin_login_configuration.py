"""The Admin container needs an internal Cloud address even when the browser uses localhost."""
import json
import subprocess
import unittest

from images import ROOT, clean_environment


class AdminLoginConfigurationTests(unittest.TestCase):
    def test_compose_and_swarm_separate_server_and_browser_addresses(self):
        for manifest in ('docker-compose.yml', 'docker-swarm/docker-stack.yml'):
            for override in (None, 'https://cloud.internal.example'):
                with self.subTest(manifest=manifest, override=override):
                    env = clean_environment()
                    if override:
                        env['ADMIN_FRONTEND_APPFLOWY_CLOUD_URL'] = override
                    output = subprocess.check_output(
                        ['docker', 'compose', '--env-file', 'deploy.env', '-f', manifest,
                         'config', '--format', 'json'], cwd=ROOT, env=env,
                    )
                    admin = json.loads(output)['services']['admin_frontend']['environment']
                    self.assertEqual(admin['APPFLOWY_BASE_URL'], 'http://localhost')
                    self.assertEqual(admin.get('ADMIN_FRONTEND_APPFLOWY_CLOUD_URL'),
                                     override or 'http://appflowy_cloud:8000')
