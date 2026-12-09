"""Render the S3 keys and MinIO for keys and for an AWS IAM role, without starting services
(Swarm: docker-swarm/tests/test_generate.py)."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from images import ROOT, clean_environment

STORAGE_SERVICES = ('appflowy_cloud', 'appflowy_worker', 'appflowy_search', 'appflowy_mcp', 'ai',
                    'appflowy_backup')
KEYS = ('APPFLOWY_S3_ACCESS_KEY', 'APPFLOWY_S3_SECRET_KEY')


class S3IamRoleTests(unittest.TestCase):
    def services(self, **values):
        """The rendered services, Backup included, from deploy.env with `values` in place of its lines."""
        lines = []
        for line in (ROOT / 'deploy.env').read_text().splitlines():
            match = re.match(r'^([A-Z][A-Z0-9_]*)=', line)
            lines.append(f'{match[1]}={values[match[1]]}' if match and match[1] in values else line)
        with tempfile.TemporaryDirectory(prefix='s3-iam-role-') as directory:
            env_file = Path(directory) / '.env'
            env_file.write_text('\n'.join(lines) + '\n')
            env_file.chmod(0o600)
            result = subprocess.run(
                ['docker', 'compose', '--env-file', str(env_file), '-p', 'appflowy-s3-iam-role',
                 '-f', str(ROOT / 'docker-compose.yml'), '-f', str(ROOT / 'docker-compose.backup.yml'),
                 '--profile', 'backup', 'config', '--format', 'json'],
                capture_output=True, text=True, env=clean_environment(), timeout=60, cwd=ROOT)
        # Rendered manifests can contain credentials. Keep both streams private on failure.
        self.assertEqual(result.returncode, 0, 'docker compose rendering failed')
        return json.loads(result.stdout)['services']

    def test_keys_reach_every_storage_service_and_start_minio_with_them(self):
        services = self.services()
        for name in STORAGE_SERVICES:
            with self.subTest(service=name):
                environment = services[name]['environment']
                self.assertEqual([environment[key] for key in KEYS], ['minioadmin', 'minioadmin'])
        self.assertEqual(services['minio']['deploy']['replicas'], 1)
        minio = services['minio']['environment']
        self.assertEqual([minio['MINIO_ROOT_USER'], minio['MINIO_ROOT_PASSWORD']],
                         ['minioadmin', 'minioadmin'])

    def test_empty_keys_select_the_iam_role_and_keep_minio_stopped(self):
        # The IAM role steps in deploy.env: both keys empty, AWS S3 instead of MinIO.
        services = self.services(AWS_ACCESS_KEY='', AWS_SECRET='', APPFLOWY_S3_USE_MINIO='false')
        for name in STORAGE_SERVICES:
            with self.subTest(service=name):
                environment = services[name]['environment']
                # Both keys empty select the AWS credential chain, which finds the role.
                self.assertEqual([environment[key] for key in KEYS], ['', ''])
                self.assertEqual(environment['APPFLOWY_S3_USE_MINIO' if name != 'ai' else 'AI_USE_MINIO'],
                                 'false')
        for name, service in services.items():
            with self.subTest(service=name):
                # The chain reads AWS_* variables before the role, so none may reach a container.
                self.assertEqual([key for key in service.get('environment') or {}
                                  if key.startswith('AWS_')], [])
        # Without keys MinIO would start with its well-known default login.
        self.assertEqual(services['minio']['deploy']['replicas'], 0)

    def test_one_key_alone_keeps_minio_stopped(self):
        # The services refuse to start with one key, and MinIO would fill in the other with its default.
        for values in ({'AWS_ACCESS_KEY': ''}, {'AWS_SECRET': ''}):
            with self.subTest(**values):
                self.assertEqual(self.services(**values)['minio']['deploy']['replicas'], 0)


if __name__ == '__main__':
    unittest.main()
