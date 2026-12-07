"""Only Cloud creates the S3 bucket; Worker, Search and MCP never try.

CreateBucket needs s3:CreateBucket even when the bucket exists. With a key that lacks it, a
service that tries stops at startup (Worker, MCP) or runs without page storage and never
rebuilds its keyword index (Search). APPFLOWY_S3_CREATE_BUCKET therefore reaches only Cloud.
"""
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
CLOUD = 'appflowy_cloud'
BUCKET_USERS = ('appflowy_worker', 'appflowy_search', 'appflowy_mcp')


def environment(service):
    entries = service.get('environment') or {}
    if isinstance(entries, dict):
        return {key: str(value) for key, value in entries.items()}
    return {key: value for key, _, value in (entry.partition('=') for entry in entries)}


class BucketCreationTests(unittest.TestCase):
    def test_compose_and_swarm_let_only_cloud_create_the_bucket(self):
        for name in ('docker-compose.yml', 'docker-swarm/docker-stack.yml'):
            services = yaml.safe_load((ROOT / name).read_text())['services']
            with self.subTest(file=name, service=CLOUD):
                self.assertEqual(environment(services[CLOUD]).get('APPFLOWY_S3_CREATE_BUCKET'),
                                 '${APPFLOWY_S3_CREATE_BUCKET}')
            for service in BUCKET_USERS:
                with self.subTest(file=name, service=service):
                    self.assertEqual(
                        environment(services[service]).get('APPFLOWY_S3_CREATE_BUCKET'), 'false')

    def test_helm_lets_only_cloud_create_the_bucket(self):
        result = subprocess.run(
            ['helm', 'template', 'bucket-switch', str(ROOT / 'helm/appflowy-cloud'),
             '-f', str(ROOT / 'ci/helm-values.yaml'), '--set', 'global.s3.createBucket=true'],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        values = {container['name']: {entry['name']: entry.get('value')
                                      for entry in container.get('env', [])}
                  for item in yaml.safe_load_all(result.stdout)
                  if item and item['kind'] == 'Deployment'
                  for container in item['spec']['template']['spec']['containers']}
        expected = {CLOUD: 'true', **{service: 'false' for service in BUCKET_USERS}}
        for service, value in expected.items():
            with self.subTest(service=service):
                container = values[service.replace('_', '-')]
                self.assertEqual(container.get('APPFLOWY_S3_CREATE_BUCKET'), value)


if __name__ == '__main__':
    unittest.main()
