"""Render Compose and Swarm MCP settings without starting services (Helm: helm/appflowy-cloud/tests)."""
import json
import re
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml

from images import ROOT, clean_environment

COMPOSE_FILES = ('docker-compose.yml', 'docker-swarm/docker-stack.yml')
OAUTH_IP_LIMIT = 'APPFLOWY_MCP_OAUTH_IP_RATE_LIMIT_PER_MINUTE'
# Removed: MCP is on by default and only the Admin console's MCP page turns it off.
REMOVED_SWITCH = 'APPFLOWY_MCP_ENABLED'


class McpConfigurationTests(unittest.TestCase):
    def render(self, *args, env=None):
        result = subprocess.run(args, capture_output=True, text=True,
                                env=env or clean_environment(), timeout=60, cwd=ROOT)
        # Rendered manifests can contain credentials. Keep both streams private on failure.
        self.assertEqual(result.returncode, 0, f'{args[0]} {args[1]} rendering failed')
        return result.stdout

    def compose_services(self, file, **values):
        """The rendered services from deploy.env, with `values` set in the shell."""
        config = json.loads(self.render(
            'docker', 'compose', '--env-file', str(ROOT / 'deploy.env'), '-p', 'appflowy-mcp-config',
            '-f', str(ROOT / file), 'config', '--format', 'json', env={**clean_environment(), **values}))
        return config['services']

    def compose_environments(self, file, **values):
        """Cloud's and MCP's environments from deploy.env, with `values` set in the shell."""
        services = self.compose_services(file, **values)
        return services['appflowy_cloud']['environment'], services['appflowy_mcp']['environment']

    def test_presentation_tools_use_private_cloud_and_a_shared_limit(self):
        limit = 'APPFLOWY_PRESENTATION_MAX_CONCURRENT_JOBS'
        url = 'APPFLOWY_PRESENTATION_API_URL'
        for file in COMPOSE_FILES:
            for values, expected in (({}, '4'), ({limit: ''}, '4'), ({limit: '12'}, '12')):
                with self.subTest(file=file, values=values):
                    services = self.compose_services(file, **values)
                    for name in ('appflowy_cloud', 'ai', 'appflowy_mcp'):
                        env = services[name]['environment']
                        self.assertEqual(env[limit], expected, name)
                        if name == 'appflowy_mcp':
                            self.assertEqual(env[url], 'http://appflowy_cloud:8000')
                        else:
                            self.assertNotIn(url, env, name)

    def test_saved_chat_tool_uses_the_private_service_and_scopes_its_settings(self):
        removed_flag = 'APPFLOWY_AI_MCP_ENABLED'
        key = 'APPFLOWY_AI_MCP_CLIENT_SECRET'
        url = 'APPFLOWY_AI_MCP_URL'
        for file in COMPOSE_FILES:
            for values in ({}, {key: 'ab' * 32}, {removed_flag: 'false', key: 'cd' * 32}, {removed_flag: 'true'}):
                with self.subTest(file=file, configured=key in values, legacy=values.get(removed_flag)):
                    services = self.compose_services(file, **values)
                    for name, service in services.items():
                        env = service.get('environment') or {}
                        self.assertNotIn(removed_flag, env.keys(), name)
                        if name in ('ai', 'appflowy_mcp'):
                            self.assertEqual(env[key], values.get(key, ''), name)
                        else:
                            self.assertNotIn(key, env, name)
                        if name == 'ai':
                            self.assertEqual(env[url], 'http://appflowy_mcp:8002/mcp')
                        else:
                            self.assertNotIn(url, env, name)
                    self.assertIn('default', services['ai']['networks'])
                    self.assertIn('default', services['appflowy_mcp']['networks'])
                    self.assertFalse(services['appflowy_mcp'].get('ports'))

    def test_nginx_rejects_the_private_exchange_and_keeps_public_mcp(self):
        nginx = (ROOT / 'docker/nginx/nginx.conf').read_text()
        self.assertRegex(nginx, r'location = /api/mcp/internal/ai/exchange\s*\{\s*return 404;\s*\}')
        for location in ('= /mcp', '= /api/mcp', '^~ /api/mcp/'):
            self.assertRegex(nginx, rf'location {re.escape(location)}\s*\{{\s*proxy_pass \$appflowy_mcp_backend;')

    def test_gotrue_and_mcp_share_the_session_audience(self):
        for file in COMPOSE_FILES:
            for configured in (None, '', 'custom-tenant'):
                with self.subTest(file=file, configured=configured):
                    values = {} if configured is None else {'GOTRUE_JWT_AUD': configured}
                    services = self.compose_services(file, **values)
                    self.assertEqual(services['gotrue']['environment']['GOTRUE_JWT_AUD'],
                                     configured or '')
                    self.assertEqual(services['appflowy_mcp']['environment']['APPFLOWY_GOTRUE_EXPECTED_AUDIENCES'],
                                     configured or '""')

    def test_no_service_receives_an_mcp_on_off_variable(self):
        # The setting saved in Admin always decides, so neither deploy.env nor a value left in the
        # shell from an older release may reach Cloud, MCP or any other service.
        self.assertNotIn(REMOVED_SWITCH, (ROOT / 'deploy.env').read_text())
        for file in COMPOSE_FILES:
            for values in ({}, {REMOVED_SWITCH: 'false'}):
                with self.subTest(file=file, values=values):
                    services = self.compose_services(file, **values)
                    for name in ('appflowy_cloud', 'appflowy_mcp'):
                        self.assertIn(name, services)
                    for name, service in services.items():
                        self.assertNotIn(REMOVED_SWITCH, service.get('environment') or {}, name)

    def test_stop_grace_period_outlasts_mcp_shutdown_drain(self):
        # MCP drains requests in flight (60-second request timeout plus 5 s), then 5 s each for its
        # policy watchers and audit queue; Docker's 10-second default kills tool calls and drops
        # queued audit events.
        drain_seconds = 60 + 5 + 5 + 5
        for file in COMPOSE_FILES:
            with self.subTest(file=file):
                grace = self.compose_services(file)['appflowy_mcp'].get('stop_grace_period', '')
                match = re.fullmatch(r'(?:(\d+)m)?(?:(\d+)s)?', grace)
                self.assertTrue(grace and match, grace)
                self.assertGreater(int(match[1] or 0) * 60 + int(match[2] or 0), drain_seconds)

    def test_body_limit_and_outer_proxies_reach_mcp_only(self):
        # Every call in flight holds its parsed body, so the default stays at 1 MiB. The outer proxy
        # list is blank: the bundled Nginx replaces X-Forwarded-For, so there is nothing to step over.
        for file in COMPOSE_FILES:
            for values, body, outer in (
                ({}, '1048576', ''),
                ({'APPFLOWY_MCP_MAX_BODY_BYTES': '524288', 'APPFLOWY_MCP_OUTER_PROXY_CIDRS': '203.0.113.0/24'},
                 '524288', '203.0.113.0/24'),
            ):
                with self.subTest(file=file, values=values):
                    cloud, mcp = self.compose_environments(file, **values)
                    self.assertEqual(mcp.get('APPFLOWY_MCP_MAX_BODY_BYTES'), body)
                    self.assertEqual(mcp.get('APPFLOWY_MCP_OUTER_PROXY_CIDRS'), outer)
                    self.assertNotIn('APPFLOWY_MCP_MAX_BODY_BYTES', cloud)
                    self.assertNotIn('APPFLOWY_MCP_OUTER_PROXY_CIDRS', cloud)

    def test_plugin_directory_settings_reach_mcp_only(self):
        # Blank publishes nothing: MCP answers 404 for the challenge and omits op_policy_uri/op_tos_uri.
        configured = {'APPFLOWY_MCP_OPENAI_APPS_CHALLENGE': 'ci-challenge-token',
                      'APPFLOWY_MCP_PRIVACY_POLICY_URL': 'https://appflowy.example.test/privacy',
                      'APPFLOWY_MCP_TERMS_OF_SERVICE_URL': 'https://appflowy.example.test/terms'}
        for file in COMPOSE_FILES:
            for values in ({}, configured):
                with self.subTest(file=file, values=values):
                    cloud, mcp = self.compose_environments(file, **values)
                    for name in configured:
                        self.assertEqual(mcp.get(name), values.get(name, ''))
                        self.assertNotIn(name, cloud)

    def test_oauth_ip_limit_is_left_to_the_server_default_unless_configured(self):
        # A deployment value, even one equal to the server default, makes Admin label the limit
        # "From deployment"; Cloud and MCP must also resolve the same limit.
        for file in COMPOSE_FILES:
            for configured in (None, '', '120'):
                with self.subTest(file=file, configured=configured):
                    values = {} if configured is None else {OAUTH_IP_LIMIT: configured}
                    for environment in self.compose_environments(file, **values):
                        self.assertEqual(environment[OAUTH_IP_LIMIT], configured or '')

    def test_audit_fallback_reaches_cloud_and_mcp_alike(self):
        # Until Admin saves the audit switch, Cloud and MCP each read it from their own
        # environment; a value only one of them gets leaves AI-app activity out of the audit log.
        for file in COMPOSE_FILES:
            for configured in (None, 'true'):
                with self.subTest(file=file, configured=configured):
                    values = {} if configured is None else {'APPFLOWY_AUDIT_ENABLE': configured}
                    for environment in self.compose_environments(file, **values):
                        self.assertEqual(environment['APPFLOWY_AUDIT_ENABLE'], configured or '')

    def test_mcp_reads_the_license_under_clouds_origin(self):
        # Cloud keys the installed license by the host of APPFLOWY_BASE_URL, and a self-hosted MCP
        # service serves only with a One, Team or Enterprise license, so it must read the same host.
        for file in COMPOSE_FILES:
            for values in ({}, {'APPFLOWY_MCP_BASE_URL': 'https://ai.example.test'}):
                with self.subTest(file=file, values=values):
                    cloud, mcp = self.compose_environments(file, **values)
                    self.assertTrue(cloud.get('APPFLOWY_BASE_URL'))
                    self.assertEqual(mcp.get('APPFLOWY_BASE_URL'), cloud['APPFLOWY_BASE_URL'])

    def test_cors_origins_are_configurable_for_mcp_only(self):
        # Helm exposes appflowy-mcp.config.corsAllowedOrigins; Compose and Swarm take it from .env.
        origins = 'https://tools.example.test,https://console.example.test'
        for file in COMPOSE_FILES:
            for configured, expected in ((None, 'http://localhost'), (origins, origins)):
                with self.subTest(file=file, configured=configured):
                    values = {} if configured is None else {'APPFLOWY_CORS_ALLOWED_ORIGINS': configured}
                    cloud, mcp = self.compose_environments(file, **values)
                    self.assertEqual(mcp.get('APPFLOWY_CORS_ALLOWED_ORIGINS'), expected)
                    self.assertNotIn('APPFLOWY_CORS_ALLOWED_ORIGINS', cloud)

    def test_backup_writer_environment_contains_only_strings(self):
        config = json.loads(self.render(
            'docker', 'compose', '--env-file', str(ROOT / 'deploy.env'), '-f', 'docker-compose.yml',
            '-f', 'docker-compose.backup.yml', '--profile', 'backup', 'config', '--format', 'json'))
        services = config['services']
        writers = json.loads(services['appflowy_backup']['environment']['APPFLOWY_BACKUP_COMPOSE_WRITERS'])
        self.assertIn('appflowy_mcp', writers)
        for name in [*writers, 'appflowy_backup']:
            for key, value in services[name]['environment'].items():
                self.assertIsInstance(value, str, f'{name}.{key}')

    def test_legacy_environment_and_native_swarm_backup(self):
        # Exercise the real stack parser as well as Compose. Older environment files lack all
        # MCP variables. An explicit blank is still an operator choice to suppress discovery.
        origin = 'https://api.example.test'
        web = 'https://web.example.test:8443'
        old_env = [line for line in (ROOT / 'deploy.env').read_text().splitlines()
                   if not line.startswith(('APPFLOWY_MCP_', 'APPFLOWY_AI_MCP_', 'APPFLOWY_CORS_ALLOWED_ORIGINS='))]
        old_env += ['APPFLOWY_BASE_URL=' + origin, 'APPFLOWY_WEB_URL=' + web,
                    'APPFLOWY_BACKUP_BUCKET=test-backups', 'APPFLOWY_SWARM_BACKUP_RUNTIME_DIR=/tmp/mcp-test']
        stack = ['-c', 'docker-swarm/docker-stack.yml']
        native = ['sh', '-ec', 'set -a; . "$1"; . ./docker-swarm/mcp-env.sh; shift; exec docker stack config "$@"',
                  'stack-config']
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'legacy.env'
            for value in (None, '', 'https://mcp.example.test'):
                with self.subTest(mcp_url=value):
                    extra = [] if value is None else ['APPFLOWY_MCP_BASE_URL=' + value]
                    path.write_text('\n'.join(old_env + extra) + '\n')
                    compose = json.loads(self.render('docker', 'compose', '--env-file', str(path),
                        '-f', 'docker-compose.yml', 'config', '--format', 'json'))
                    swarm = yaml.safe_load(self.render(*native, str(path), *stack))
                    for config in (compose, swarm):
                        services = config['services']
                        for name in ('ai', 'appflowy_mcp'):
                            self.assertEqual(services[name]['environment']['APPFLOWY_AI_MCP_CLIENT_SECRET'], '')
                        for name in ('appflowy_cloud', 'appflowy_mcp', 'appflowy_web'):
                            self.assertEqual(services[name]['environment']['APPFLOWY_MCP_BASE_URL'],
                                             origin if value is None else value, name)
                        # Native Swarm expands only one level of the Web URL fallback.
                        for name in ('appflowy_cloud', 'appflowy_mcp', 'ai', 'appflowy_search'):
                            self.assertEqual(services[name]['environment']['APPFLOWY_WEB_URL'], web, name)
                        self.assertEqual(services['appflowy_mcp']['environment']['APPFLOWY_CORS_ALLOWED_ORIGINS'], web)
            # With MCP scaled to zero the overlay must clear even a populated base credential.
            key = 'APPFLOWY_AI_MCP_CLIENT_SECRET'
            with path.open('a') as settings:
                settings.write(key + '=' + 'ab' * 32 + '\n')
            base = yaml.safe_load(self.render(*native, str(path), *stack))['services']
            self.assertEqual(base['ai']['environment'][key], 'ab' * 32)
            backup = yaml.safe_load(self.render(*native, str(path), *stack, '-c', 'docker-swarm/docker-stack.backup.yml'))
            services = backup['services']
            self.assertEqual(services['appflowy_mcp']['deploy']['replicas'], 0)
            for name in ('ai', 'appflowy_mcp'):
                self.assertEqual(services[name]['environment'][key].strip(), '', name)
            self.assertNotIn(key, services['appflowy_cloud']['environment'].keys())
            for name in ('appflowy_cloud', 'appflowy_web'):
                self.assertEqual(services[name]['environment']['APPFLOWY_MCP_BASE_URL'].strip(), '')

    def test_only_nginx_and_mcp_join_the_trusted_subnet(self):
        for file in COMPOSE_FILES:
            with self.subTest(file=file):
                cidr = '192.0.2.0/28'
                config = json.loads(self.render(
                    'docker', 'compose', '--env-file', str(ROOT / 'deploy.env'), '-f', file,
                    'config', '--format', 'json', env={**clean_environment(), 'APPFLOWY_MCP_PROXY_SUBNET': cidr}))
                net = config['networks']['mcp_proxy']
                self.assertTrue(net['internal'])
                self.assertEqual(net['ipam']['config'][0]['subnet'], cidr)
                services = config['services']
                peers = {name for name, service in services.items() if 'mcp_proxy' in service['networks']}
                self.assertEqual(peers, {'nginx', 'appflowy_mcp'})
                mcp = services['appflowy_mcp']
                self.assertIn('mcp-ingress', mcp['networks']['mcp_proxy']['aliases'])
                self.assertEqual(mcp['environment']['APPFLOWY_MCP_TRUSTED_PROXY_CIDRS'], cidr)
                _, mcp_env = self.compose_environments(file, APPFLOWY_MCP_TRUSTED_PROXY_CIDRS='')
                self.assertEqual(mcp_env['APPFLOWY_MCP_TRUSTED_PROXY_CIDRS'], '')

    def test_images_match_the_helm_digests_and_keep_operator_overrides(self):
        chart = yaml.safe_load((ROOT / 'helm/appflowy-cloud/values.yaml').read_text())
        for file in COMPOSE_FILES:
            defaults = self.compose_services(file)
            custom = self.compose_services(file, GOTRUE_VERSION='test-tag', APPFLOWY_MCP_VERSION='test-tag')
            for name, key in [('gotrue', 'gotrue'), ('appflowy_mcp', 'appflowy-mcp')]:
                with self.subTest(file=file, service=name):
                    image = chart[key]['image']
                    self.assertRegex(image['tag'], r'^\d+\.\d+\.\d+')
                    self.assertRegex(image['digest'], r'^sha256:[0-9a-f]{64}$')
                    self.assertEqual(defaults[name]['image'], f"{image['repository']}:{image['tag']}@{image['digest']}")
                    self.assertEqual(custom[name]['image'], image['repository'] + ':test-tag')


if __name__ == '__main__':
    unittest.main()
