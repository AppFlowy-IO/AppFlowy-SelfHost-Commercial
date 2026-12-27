"""Check email confirmation in the rendered GoTrue deployment."""
from pathlib import Path
import subprocess
import unittest

import yaml

CHART = Path(__file__).resolve().parents[1]
ROOT = CHART.parents[1]


class GoTrueChartTests(unittest.TestCase):
    def mailer_autoconfirm(self, *args):
        command = ['helm', 'template', 'signup-test', str(CHART),
                   '--show-only', 'templates/gotrue/deployment.yaml', *args]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        deployment = yaml.safe_load(result.stdout)
        env = deployment['spec']['template']['spec']['containers'][0]['env']
        return next(entry['value'] for entry in env if entry['name'] == 'GOTRUE_MAILER_AUTOCONFIRM')

    def test_email_confirmation_required_by_default(self):
        self.assertEqual(self.mailer_autoconfirm(), 'false')

    def test_ci_can_skip_confirmation_without_smtp(self):
        self.assertEqual(self.mailer_autoconfirm('-f', str(ROOT / 'ci/helm-values.yaml')), 'true')


if __name__ == '__main__':
    unittest.main()
