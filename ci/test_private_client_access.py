"""Verify opt-in forwarding without emitting rendered credentials."""
import json
import re
import subprocess
import unittest

from check_client_policy import POLICY, validate
from images import ROOT, clean_environment


ORIGIN = 'https://cloud.example.org:8443'
PIN = '11qYAYKxCrfVS_7TyWQHOg7hcvPapiMlrwIaaPcHURo'
SIGNED = {
    'APPFLOWY_BASE_URL': ORIGIN, 'APPFLOWY_OFFICIAL_CLIENT_ORIGIN': ORIGIN,
    POLICY + 'KEY_FILE': '/etc/appflowy/policy/policy.der', POLICY + 'KEY_ID': 'release.v1',
    POLICY + 'REVISION': '9007199254740991',
    'APPFLOWY_WEB_POLICY_KEYS': json.dumps({ORIGIN: {'release.v1': PIN}}),
}
ISSUER = {'APPFLOWY_CLIENT_ENROLLMENT_IMAGE': 'example/issuer:test',
          'APPFLOWY_CLIENT_ENROLLMENT_DIR': '/etc/appflowy/client-enrollment'}


class PrivateClientAccessTests(unittest.TestCase):
    def render(self, activate_all_profiles=True, **settings):
        profiles = ['--profile', '*'] if activate_all_profiles else []
        return subprocess.run(
            ['docker', 'compose', '--env-file', 'deploy.env', *profiles,
             'config', '--format', 'json'],
            cwd=ROOT, env={**clean_environment(), **settings},
            capture_output=True, text=True, timeout=60)

    def config(self, **settings):
        result = self.render(**settings)
        self.assertEqual(result.returncode, 0, 'Compose rendering failed')
        return json.loads(result.stdout)

    def policy(self, **overrides):
        prefix = 'APPFLOWY_OFFICIAL_CLIENT_'
        services = self.config(**{prefix + key: value for key, value in overrides.items()})['services']
        self.assertNotIn('client_enrollment', services)
        policy = {
            name: {key[len(prefix):]: value for key, value in service.get('environment', {}).items()
                   if key.startswith(prefix)}
            for name, service in services.items()
        }
        cloud = policy.pop('appflowy_cloud')
        self.assertEqual(policy.pop('appflowy_mcp'), {'MODE': overrides.get('MODE', 'off')})
        self.assertFalse(any(policy.values()))
        return cloud

    def test_default_does_not_provision_security_state(self):
        self.assertEqual(self.policy(), {'MODE': 'off'})

    def test_signed_policy_tracks_mode_and_installed_issuer(self):
        for mode, issuer, native in (('off', {}, 'false'), ('off', ISSUER, 'false'),
                                     ('protect', {}, 'false'), ('protect', ISSUER, 'true'),
                                     ('enforce', ISSUER, 'true')):
            with self.subTest(mode=mode, issuer=bool(issuer)):
                services = self.config(APPFLOWY_OFFICIAL_CLIENT_MODE=mode,
                                       **SIGNED, **issuer)['services']
                validate(services)
                cloud = services['appflowy_cloud']
                env = cloud['environment']
                self.assertEqual(env[POLICY + 'NATIVE_SIGNING'], native)
                self.assertEqual(env[POLICY + 'WEB_SESSION'], 'false')
                self.assertEqual(env[POLICY + 'REVISION'], SIGNED[POLICY + 'REVISION'])
                self.assertEqual(env[POLICY + 'KEY_FILE'], '/run/secrets/client-policy.der')
                key, = [m for m in cloud['volumes'] if m['target'] == env[POLICY + 'KEY_FILE']]
                self.assertEqual(key['source'], SIGNED[POLICY + 'KEY_FILE'])
                self.assertFalse(key['bind'].get('create_host_path', False))
                for name, service in services.items():
                    if name != 'appflowy_cloud':
                        self.assertNotIn(POLICY, str(service))
                    if name != 'appflowy_web':
                        self.assertNotIn(PIN, str(service))
                self.assertEqual(services['appflowy_web']['environment']['APPFLOWY_WEB_POLICY_KEYS'],
                                 SIGNED['APPFLOWY_WEB_POLICY_KEYS'])

    def test_incomplete_signed_policy_cannot_render(self):
        for field in (POLICY + 'KEY_ID', POLICY + 'REVISION', 'APPFLOWY_OFFICIAL_CLIENT_ORIGIN'):
            self.assertNotEqual(self.render(**{**SIGNED, field: ''}).returncode, 0)
        self.assertNotEqual(self.render(**SIGNED, APPFLOWY_OFFICIAL_CLIENT_MODE='enforce').returncode, 0)

    def test_preflight_rejects_invalid_policy_and_mismatched_pins(self):
        for field, value in ((POLICY + 'REVISION', '9007199254740992'), (POLICY + 'REVISION', '0'),
                             (POLICY + 'KEY_ID', 'invalid id'), ('APPFLOWY_BASE_URL', ORIGIN + '/'),
                             ('APPFLOWY_WEB_POLICY_KEYS', json.dumps({ORIGIN: {'release.v1': PIN + '='}})),
                             ('APPFLOWY_WEB_POLICY_KEYS', json.dumps({ORIGIN: {'other': PIN}})),
                             (POLICY + 'KEY_FILE', '/etc/appflowy/client-enrollment/policy.der')):
            with self.subTest(field=field), self.assertRaises((KeyError, ValueError)):
                validate(self.config(**{**SIGNED, **ISSUER, field: value})['services'])

    def test_preflight_matches_web_pin_count_and_rejected_identities(self):
        services = self.config(**SIGNED)['services']
        web = services['appflowy_web']['environment']
        accepted = {f'release.v{i}': PIN for i in range(8)}
        web['APPFLOWY_WEB_POLICY_KEYS'] = json.dumps({ORIGIN: accepted})
        validate(services)
        for bad in ('A' * 43, 'AQ' + 'A' * 41, '9CuBHPRFWVKp_QlOKHBDN08P2IyJv2NqDTs_BFve1r4'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                web['APPFLOWY_WEB_POLICY_KEYS'] = json.dumps({ORIGIN: {'release.v1': PIN, 'old': bad}})
                validate(services)
        web['APPFLOWY_WEB_POLICY_KEYS'] = json.dumps({ORIGIN: {**accepted, 'ninth': PIN}})
        with self.assertRaises(ValueError):
            validate(services)

    def test_signing_without_web_pins(self):
        settings = {k: v for k, v in SIGNED.items() if k != 'APPFLOWY_WEB_POLICY_KEYS'}
        services = self.config(**settings)['services']
        validate(services)
        self.assertIsNone(services['appflowy_web']['environment'].get('APPFLOWY_WEB_POLICY_KEYS'))

    def test_cloud_alone_gets_store_and_optional_registry(self):
        settings = dict(MODE='protect', ORIGIN='https://team.example',
                        REDIS_URL='rediss://isolated.example:6379', READS_PER_SECOND='8')
        self.assertEqual(self.policy(**settings), settings)
        settings.update(MODE='enforce', KEYS='[{"client":"issuer","jwk":{"x":"fixture"},"expires_at":2000000000}]')
        self.assertEqual(self.policy(**settings), settings)

    def test_generated_swarm_client_settings_match_base_compose(self):
        prefix = 'APPFLOWY_OFFICIAL_CLIENT_'
        protect = {'MODE': 'protect', 'ORIGIN': ORIGIN, 'REDIS_URL': 'rediss://example.invalid:6379',
                   'READS_PER_SECOND': '8'}
        for settings in ({}, protect, {**protect, 'MODE': 'enforce', 'KEYS': '[{"client":"issuer"}]'}):
            with self.subTest(mode=settings.get('MODE', 'off')):
                env = {**clean_environment(), **{prefix + k: v for k, v in settings.items()},
                       'APPFLOWY_CORS_ALLOWED_ORIGINS': ORIGIN}
                rendered = []
                for file in ('docker-compose.yml', 'docker-swarm/docker-stack.yml'):
                    result = subprocess.run(
                        ['docker', 'compose', '--env-file', 'deploy.env', '-f', file,
                         'config', '--format', 'json'], cwd=ROOT, env=env,
                        capture_output=True, text=True, timeout=60)
                    self.assertEqual(result.returncode, 0, 'Cannot render ' + file)
                    services = json.loads(result.stdout)['services']
                    # Bare names with no inherited value are absent or null in Compose JSON.
                    rendered.append({
                        name: {k: v for k, v in services[name]['environment'].items()
                               if k.startswith(prefix) and v is not None}
                        for name in ('appflowy_cloud', 'appflowy_mcp')
                    })
                self.assertEqual(*rendered)

    def test_invalid_modes_reach_both_service_startup_checks(self):
        for invalid in ('', 'observe', 'enforced'):
            with self.subTest(mode=invalid):
                self.assertEqual(self.policy(MODE=invalid), {'MODE': invalid})

    def test_enrollment_image_requires_a_private_directory(self):
        result = self.render(APPFLOWY_CLIENT_ENROLLMENT_IMAGE='registry.example/enrollment:test')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('APPFLOWY_CLIENT_ENROLLMENT_DIR', result.stderr)

    def test_private_issuer_isolated_with_and_without_backup(self):
        image = 'registry.example/enrollment:test'
        directory = '/etc/appflowy/client-enrollment'
        for backup in ('', 'backup'):
            with self.subTest(backup=backup):
                config = self.config(activate_all_profiles=False,
                                     APPFLOWY_CLIENT_ENROLLMENT_IMAGE=image,
                                     APPFLOWY_CLIENT_ENROLLMENT_DIR=directory,
                                     APPFLOWY_BACKUP_PROFILE=backup, APPFLOWY_OUTBOUND_OFF='true')
                services = config['services']
                self.assertEqual('appflowy_backup' in services, bool(backup))
                self.assertTrue(config['networks']['enrollment']['internal'])
                self.assertEqual({name for name, service in services.items()
                                  if 'enrollment' in service['networks']},
                                 {'nginx', 'client_enrollment'})
                issuer = services['client_enrollment']
                self.assertEqual(issuer['image'], image)
                self.assertEqual(set(issuer['networks']), {'enrollment'})
                self.assertFalse(issuer.get('ports'))
                self.assertTrue(issuer['read_only'])
                self.assertEqual(issuer['environment'], {
                    'APPFLOWY_ENROLLMENT_CONFIG_FILE': '/run/secrets/config.json',
                    'APPFLOWY_ENROLLMENT_REDIS_URL_FILE': '/run/secrets/redis.url',
                })
                mount, = issuer['volumes']
                self.assertEqual(mount['source'], directory)
                self.assertEqual(mount['target'], '/run/secrets')
                self.assertTrue(mount['read_only'])
                self.assertFalse(mount['bind'].get('create_host_path', False))
                for name, service in services.items():
                    if name != 'client_enrollment':
                        self.assertNotIn(directory, json.dumps(service))
                routes, = [m for m in services['nginx']['volumes']
                           if m['target'] == '/etc/nginx/appflowy-enrollment']
                self.assertTrue(routes['read_only'])

    def test_only_canonical_https_enrollment_posts_are_forwarded(self):
        nginx = (ROOT / 'docker/nginx/nginx.conf').read_text()
        folder = ROOT / 'docker/nginx/client-enrollment'
        limits = (folder / 'http-limits.conf').read_text()
        routes = (folder / 'server-routes.conf').read_text()
        self.assertIn('include /etc/nginx/appflowy-enrollment/http-*.conf;', nginx)
        self.assertLess(nginx.index('include /etc/nginx/appflowy-enrollment/server-*.conf;'),
                        nginx.index(r'location ~* ^/\.well-known/appflowy-client'))
        pattern, = re.findall(r'^location ~ (\S+) \{', routes, re.M)
        prefix = '/.well-known/appflowy-client/v1/'
        for action in ('challenge', 'enroll'):
            self.assertRegex(prefix + action, pattern)
        for action in ('enroll/', 'challenge?token=x', 'health', 'ENROLL', '../user'):
            self.assertNotRegex(prefix + action, pattern)
        self.assertIn('limit_req_zone $binary_remote_addr zone=appflowy_enrollment_per_ip:', limits)
        for directive in ('if ($request_method != POST)', 'if ($scheme != https)',
                          'if ($request_uri !~', 'client_max_body_size 80k;',
                          'limit_req zone=appflowy_enrollment_per_ip', 'limit_req_status 429;',
                          'proxy_pass_request_headers off;', 'proxy_next_upstream off;',
                          'http://client_enrollment:8100', 'access_log off;'):
            self.assertIn(directive, routes)
        self.assertEqual(dict(re.findall(r'proxy_set_header (\S+) (\S+);', routes)), {
            'Host': '$http_host', 'Authorization': '$http_authorization',
            'Content-Type': '$http_content_type', 'Connection': '""',
        })
