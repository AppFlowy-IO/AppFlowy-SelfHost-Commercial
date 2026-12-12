"""Check the default connected deployment and optional isolation from first boot."""
from pathlib import Path
import subprocess
import unittest

import yaml


CHART = Path(__file__).resolve().parents[1]


class OutboundOffTests(unittest.TestCase):
    def test_egress_follows_outbound_off(self):
        for setting in (None, 'false', 'true'):
            outbound_off = setting == 'true'
            command = ['helm', 'template', 'outbound-test', str(CHART),
                       '-f', str(CHART.parents[1] / 'ci/helm-values.yaml'),
                       '--set', 'appflowy-ai.enabled=true']
            if setting is not None:
                command += ['--set', f'global.outboundOff={setting}']
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, 'Helm rendering failed')
            resources = [item for item in yaml.safe_load_all(result.stdout) if item]
            flags = {container['name']: env['value']
                     for item in resources if item['kind'] == 'Deployment'
                     for container in item['spec']['template']['spec']['containers']
                     for env in container.get('env', []) if env['name'] == 'APPFLOWY_OUTBOUND_OFF'}
            self.assertEqual(flags, {'appflowy-' + name: str(outbound_off).lower()
                                     for name in ('cloud', 'worker', 'search', 'ai', 'mcp')})
            policy = next(item for item in resources if item['kind'] == 'NetworkPolicy'
                          and item['metadata']['name'].endswith('-internal'))
            selector = policy['spec']['podSelector']['matchLabels']
            for item in resources:
                if item['kind'] == 'Deployment' and item['metadata']['name'].startswith('appflowy-ci-'):
                    labels = item['spec']['template']['metadata']['labels']
                    for key, value in selector.items():
                        self.assertEqual(labels.get(key), value, item['metadata']['name'])
                if item['kind'] == 'NetworkPolicy' and 'Egress' in item['spec']['policyTypes']:
                    # An empty rule, distinct from an empty rule list, allows all traffic.
                    self.assertNotIn({}, item['spec'].get('egress') or [], item['metadata']['name'])
            rules = policy['spec']['egress']
            self.assertTrue(any('podSelector' in dest for rule in rules for dest in rule['to']))
            self.assertEqual(any('ipBlock' in dest for rule in rules for dest in rule['to']),
                             not outbound_off)
