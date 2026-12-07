"""One APPFLOWY_S3_CREATE_BUCKET setting reaches every service that may create the bucket.

A service that does not receive it creates the bucket at startup, which a key without
s3:CreateBucket refuses: Worker then stops and Search no longer rebuilds its keyword index.
"""
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
BUCKET_SERVICES = ('appflowy_cloud', 'appflowy_worker', 'appflowy_search', 'appflowy_mcp')


def environment_keys(service):
    environment = service.get('environment') or {}
    if isinstance(environment, dict):
        return set(environment)
    return {entry.split('=', 1)[0] for entry in environment}


class BucketCreationSwitchTests(unittest.TestCase):
    def test_compose_and_swarm_pass_the_setting_to_every_bucket_service(self):
        for name in ('docker-compose.yml', 'docker-swarm/docker-stack.yml'):
            services = yaml.safe_load((ROOT / name).read_text())['services']
            for service in BUCKET_SERVICES:
                with self.subTest(file=name, service=service):
                    self.assertIn('APPFLOWY_S3_CREATE_BUCKET', environment_keys(services[service]))

    def test_helm_passes_the_setting_to_every_bucket_service(self):
        result = subprocess.run(
            ['helm', 'template', 'bucket-switch', str(ROOT / 'helm/appflowy-cloud'),
             '-f', str(ROOT / 'ci/helm-values.yaml'), '--set', 'global.s3.createBucket=false'],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        values = {container['name']: {entry['name']: entry.get('value')
                                      for entry in container.get('env', [])}
                  for item in yaml.safe_load_all(result.stdout)
                  if item and item['kind'] == 'Deployment'
                  for container in item['spec']['template']['spec']['containers']}
        for service in BUCKET_SERVICES:
            with self.subTest(service=service):
                container = values[service.replace('_', '-')]
                self.assertEqual(container.get('APPFLOWY_S3_CREATE_BUCKET'), 'false')


if __name__ == '__main__':
    unittest.main()
