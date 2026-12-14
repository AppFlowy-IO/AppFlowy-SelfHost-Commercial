"""Check database mount selection without starting services or reading an operator's .env."""
import json
import subprocess
import unittest

from images import ROOT, clean_environment


class DatabaseStorageTests(unittest.TestCase):
    def render(self, *overrides, **settings):
        return subprocess.run(
            ['docker', 'compose', '--env-file', 'deploy.env', '-p', 'database-storage',
             '-f', 'docker-compose.yml', *[arg for name in overrides for arg in ('-f', name)],
             'config', '--format', 'json'],
            cwd=ROOT, env={**clean_environment(), **settings},
            capture_output=True, text=True, timeout=60,
        )

    def services(self, *overrides, **settings):
        result = self.render(*overrides, **settings)
        # Never include the resolved configuration in failure output.
        self.assertEqual(result.returncode, 0, 'Compose rendering failed')
        return json.loads(result.stdout)['services']

    def test_existing_installations_keep_their_mounts(self):
        services = self.services()
        postgres, = services['postgres']['volumes']
        self.assertEqual(postgres['type'], 'volume')
        self.assertEqual(postgres['source'], 'postgres_data')
        self.assertEqual(postgres['target'], '/var/lib/postgresql/data')
        self.assertFalse(services['redis'].get('volumes'))

    def test_overlay_requires_a_storage_root(self):
        for settings in ({}, {'APPFLOWY_DATABASE_STORAGE_ROOT': ''}):
            with self.subTest(settings=settings):
                result = self.render('docker-compose.database-storage.yml', **settings)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('APPFLOWY_DATABASE_STORAGE_ROOT', result.stderr)

    def test_overlay_replaces_only_the_database_mounts(self):
        root = '/srv/encrypted/project-a'
        for backup in (False, True):
            with self.subTest(backup=backup):
                files = ['docker-compose.backup.yml'] if backup else []
                settings = {'APPFLOWY_BACKUP_PROFILE': 'backup'} if backup else {}
                default = self.services(*files, **settings)
                services = self.services(*files, 'docker-compose.database-storage.yml',
                                         APPFLOWY_DATABASE_STORAGE_ROOT=root, **settings)
                self.assertEqual('appflowy_backup' in services, backup)
                for name, target in [('postgres', '/var/lib/postgresql/data'), ('redis', '/data')]:
                    mount, = services[name].pop('volumes')
                    self.assertEqual(mount['type'], 'bind')
                    self.assertEqual(mount['source'], f'{root}/{name}')
                    self.assertEqual(mount['target'], target)
                    # Compose omits false booleans from normalized JSON.
                    self.assertFalse(mount['bind'].get('create_host_path', False))
                    default[name].pop('volumes', None)
                self.assertTrue(services == default, 'Unexpected change outside database mounts')
