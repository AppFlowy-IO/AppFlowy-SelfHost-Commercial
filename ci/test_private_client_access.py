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
    'APPFLOWY_BASE_URL': ORIGIN,
    POLICY + 'KEY_FILE': '/etc/appflowy/policy/policy.der', POLICY + 'KEY_ID': 'release.v1',
    POLICY + 'REVISION': '9007199254740991',
    'APPFLOWY_WEB_POLICY_KEYS': json.dumps({ORIGIN: {'release.v1': PIN}}),
}
ISSUER = {'APPFLOWY_CLIENT_ENROLLMENT_DIR': '/etc/appflowy/client-enrollment',
          'APPFLOWY_OFFICIAL_CLIENT_KEYS': '[{"client":"issuer"}]'}
SESSION = {'APPFLOWY_WEB_SESSION_KEY_FILE': '/etc/appflowy/web/key.bin',
           'APPFLOWY_WEB_URL': 'https://web.example.org:8443'}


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
        services = self.config(APPFLOWY_BASE_URL=ORIGIN, **{prefix + key: value for key, value in overrides.items()})['services']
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
        self.assertEqual(self.policy(), {'MODE': 'off', 'ORIGIN': ORIGIN})

    def test_signed_policy_tracks_mode_and_installed_issuer(self):
        for mode in ('off', 'protect', 'enforce'):
            for options in ({}, ISSUER, SESSION, {**ISSUER, **SESSION}):
                native = 'APPFLOWY_CLIENT_ENROLLMENT_DIR' in options
                web = 'APPFLOWY_WEB_SESSION_KEY_FILE' in options
                if mode == 'enforce' and not native:
                    continue
                with self.subTest(mode=mode, native=native, web=web):
                    services = self.config(APPFLOWY_OFFICIAL_CLIENT_MODE=mode,
                                           **SIGNED, **options)['services']
                    validate(services)
                    cloud = services['appflowy_cloud']
                    env = cloud['environment']
                    self.assertEqual(env[POLICY + 'NATIVE_SIGNING'], str(mode != 'off' and native).lower())
                    self.assertEqual(env[POLICY + 'WEB_SESSION'], str(mode != 'off' and web).lower())
                    if mode == 'off':
                        self.assertFalse(any('session' in mount['target'] or 'enrollment' in mount['target']
                                             for name in ('nginx', 'appflowy_cloud')
                                             for mount in services[name]['volumes']))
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
        for field in (POLICY + 'KEY_ID', POLICY + 'REVISION'):
            self.assertNotEqual(self.render(**{**SIGNED, field: ''}).returncode, 0)
        self.assertNotEqual(self.render(**SIGNED, APPFLOWY_OFFICIAL_CLIENT_MODE='enforce').returncode, 0)

    def test_preflight_rejects_invalid_policy_and_mismatched_pins(self):
        for field, value in ((POLICY + 'REVISION', '9007199254740992'), (POLICY + 'REVISION', '0'),
                             (POLICY + 'KEY_ID', 'invalid id'), ('APPFLOWY_BASE_URL', ORIGIN + '/'),
                             ('APPFLOWY_WEB_POLICY_KEYS', json.dumps({ORIGIN: {'release.v1': PIN + '='}})),
                             ('APPFLOWY_WEB_POLICY_KEYS', json.dumps({ORIGIN: {'other': PIN}})),
                             (POLICY + 'KEY_FILE', '/etc/appflowy/client-enrollment/policy.der')):
            with self.subTest(field=field), self.assertRaises((KeyError, ValueError)):
                validate(self.config(**{**SIGNED, **ISSUER, 'APPFLOWY_OFFICIAL_CLIENT_MODE': 'protect', field: value})['services'])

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

    def test_protect_needs_only_mode_and_accepts_optional_issuer_registry(self):
        for settings in ({}, {'READS_PER_SECOND': '8', 'KEYS': '[{"client":"issuer"}]'}):
            self.assertEqual(self.policy(MODE='protect', **settings),
                             dict(MODE='protect', ORIGIN=ORIGIN, **settings))

    def test_redirect_policy_requires_explicit_operator_choice(self):
        key = 'APPFLOWY_GOTRUE_REDIRECT_ALLOW_LIST'
        custom = ORIGIN + '/auth/callback**,appflowy-flutter://login-callback,' + ORIGIN + '/console/sso-callback'
        for value in (None, '', custom):
            services = self.config(APPFLOWY_OFFICIAL_CLIENT_MODE='enforce', **ISSUER, **SESSION,
                                   **({key: value} if value is not None else {}))['services']
            self.assertEqual(services['gotrue']['environment']['GOTRUE_URI_ALLOW_LIST'], value or '**')
            self.assertFalse(any(key in service.get('environment', {}) for service in services.values()))

    def test_generated_swarm_client_settings_match_base_compose(self):
        prefix = 'APPFLOWY_OFFICIAL_CLIENT_'
        protect = {'MODE': 'protect', 'READS_PER_SECOND': '8'}
        for settings in ({}, protect, {**protect, 'MODE': 'enforce', 'KEYS': '[{"client":"issuer"}]'}):
            with self.subTest(mode=settings.get('MODE', 'off')):
                env = {**clean_environment(), **{prefix + k: v for k, v in settings.items()},
                       'APPFLOWY_CORS_ALLOWED_ORIGINS': ORIGIN, 'APPFLOWY_BASE_URL': ORIGIN}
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
                self.assertEqual(self.policy(MODE=invalid), {'MODE': invalid, 'ORIGIN': ORIGIN})

    def test_enforcement_deployment_adds_no_services_networks_or_images(self):
        for backup in ('', 'backup'):
            with self.subTest(backup=backup):
                opts = dict(activate_all_profiles=False, APPFLOWY_BACKUP_PROFILE=backup,
                            APPFLOWY_BASE_URL=ORIGIN, APPFLOWY_OUTBOUND_OFF='true')
                base = self.config(**opts)
                config = self.config(**opts, APPFLOWY_OFFICIAL_CLIENT_MODE='enforce', **ISSUER, **SESSION)
                services = config['services']
                validate(services)
                self.assertEqual(set(config['networks']), set(base['networks']))
                self.assertEqual(set(services), set(base['services']))
                self.assertEqual('appflowy_backup' in services, bool(backup))
                for name, service in services.items():
                    original = base['services'][name]
                    self.assertEqual(service['image'], original['image'])
                    self.assertEqual(service.get('ports'), original.get('ports'))
                    self.assertFalse(any('REDIS' in key and key not in original.get('environment', {})
                                         for key in service.get('environment', {})))
                    if name != 'appflowy_cloud':
                        self.assertNotIn(ISSUER['APPFLOWY_CLIENT_ENROLLMENT_DIR'], json.dumps(service))
                        self.assertNotIn(SESSION['APPFLOWY_WEB_SESSION_KEY_FILE'], json.dumps(service))
                for folder, target in [('client-enrollment', 'enrollment'), ('web-session', 'web-session')]:
                    route, = [m for m in services['nginx']['volumes']
                              if m['target'] == '/etc/nginx/appflowy-' + target]
                    self.assertEqual(route['source'], str(ROOT / 'docker/nginx' / folder))
                env = services['appflowy_cloud']['environment']
                self.assertEqual(env['APPFLOWY_WEB_SESSION_ORIGIN'], SESSION['APPFLOWY_WEB_URL'])
                self.assertEqual(env['APPFLOWY_WEB_SESSION_GOTRUE_URL'], ORIGIN + '/gotrue')

    def test_preflight_rejects_empty_and_legacy_registries(self):
        services = self.config(APPFLOWY_BASE_URL=ORIGIN, APPFLOWY_OFFICIAL_CLIENT_MODE='enforce',
                               **ISSUER, **SESSION)['services']
        for registry in ('[]', '[{"client":"desktop"}]', '[{"client":"issuer"},{"client":"web"}]'):
            with self.assertRaises(ValueError):
                services['appflowy_cloud']['environment']['APPFLOWY_OFFICIAL_CLIENT_KEYS'] = registry
                validate(services)

    def test_unsigned_enforcement_preflight_rejects_missing_issuer_or_web_key_reuse(self):
        for options in ({}, SESSION, {'APPFLOWY_CLIENT_ENROLLMENT_DIR': '/etc/appflowy/enrollment'},
                        {**ISSUER, 'APPFLOWY_WEB_SESSION_KEY_FILE': '/etc/appflowy/client-enrollment/key.bin'}):
            with self.assertRaises(ValueError):
                validate(self.config(APPFLOWY_BASE_URL=ORIGIN, APPFLOWY_OFFICIAL_CLIENT_MODE='enforce',
                                     **options)['services'])

    def test_same_origin_session_preserves_ws_and_strips_ip_claims(self):
        nginx = (ROOT / 'docker/nginx/nginx.conf').read_text()
        routes = (ROOT / 'docker/nginx/web-session/server-routes.conf').read_text()
        self.assertIn('include /etc/nginx/appflowy-web-session/server-*.conf;', nginx)
        for directive in ('location ^~ /_af/', 'if ($scheme != https)', 'if ($request_uri !~',
                          'proxy_pass $appflowy_cloud_backend;', 'proxy_set_header Host $http_host;',
                          'proxy_set_header Upgrade $http_upgrade;', 'access_log off;',
                          'proxy_set_header Connection $connection_upgrade;',
                          'proxy_set_header X-Real-IP $remote_addr;',
                          'proxy_set_header X-Forwarded-For $remote_addr;', 'error_log /dev/null;'):
            self.assertIn(directive, routes)
        self.assertIn('^/_af/api/workspace/public-form(?:/|$)', routes)
        self.assertIn('~*/(api/workspace/public-form|form)(?:/|[?]|$) "-";', nginx)
        self.assertNotIn('rewrite ', routes)
        self.assertNotIn('proxy_set_header Cookie', routes)
        self.assertIn('~__Host-af-(session|flow)= "";', nginx)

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
                          'proxy_pass $appflowy_cloud_backend;', 'access_log off;',
                          'if ($http_content_encoding != "")', 'error_log /dev/null;'):
            self.assertIn(directive, routes)
        self.assertEqual(dict(re.findall(r'proxy_set_header (\S+) (\S+);', routes)), {
            'Host': '$http_host', 'Authorization': '$http_authorization',
            'X-Real-IP': '$remote_addr', 'X-Forwarded-For': '$remote_addr',
            'X-Forwarded-Proto': '$scheme',
            'Content-Type': '$http_content_type', 'Connection': '""',
        })
