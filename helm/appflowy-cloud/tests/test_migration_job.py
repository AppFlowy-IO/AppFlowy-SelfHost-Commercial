"""The optional job owns DDL. Cloud and other workloads can only verify the target schema."""
from pathlib import Path
import subprocess
import unittest

import yaml

CHART = Path(__file__).resolve().parents[1]


class MigrationJobTests(unittest.TestCase):
    def render(self, *options):
        result = subprocess.run(
            ["helm", "template", "migration-test", str(CHART),
             "-f", str(CHART.parents[1] / "ci/helm-values.yaml"),
             "--set", "appflowy-ai.enabled=true,appflowy-cloud.replicaCount=2", *options],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, "Unable to render migration chart")
        resources = [obj for obj in yaml.safe_load_all(result.stdout) if obj]
        jobs = [obj for obj in resources if obj["kind"] == "Job"
                and obj["metadata"].get("labels", {}).get("app.kubernetes.io/component")
                == "appflowy-migrate"]
        deployments = {obj["spec"]["template"]["spec"]["containers"][0]["name"]: obj
                       for obj in resources if obj["kind"] == "Deployment"}
        return jobs, deployments

    def test_default_retains_cloud_migration(self):
        jobs, deployments = self.render()
        self.assertFalse(jobs)
        pod = deployments["appflowy-cloud"]["spec"]["template"]["spec"]
        self.assertNotIn("APPFLOWY_MIGRATION_MODE", {e["name"] for e in pod["containers"][0]["env"]})
        self.assertNotIn("verify-migrations", {c["name"] for c in pod["initContainers"]})

    def test_older_values_without_a_job_setting_keep_automatic_startup(self):
        jobs, _ = self.render("--set", "appflowy-cloud.migrationJob=null")
        self.assertFalse(jobs)

    def test_only_one_job_applies_and_each_consumer_verifies(self):
        jobs, deployments = self.render(
            "--set", "appflowy-cloud.migrationJob.enabled=true,appflowy-cloud.migrationJob.activeDeadlineSeconds=600")
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertTrue(job["metadata"]["name"].endswith("-migrate-1"))
        self.assertEqual(job["spec"]["backoffLimit"], 0)
        self.assertEqual(job["spec"]["activeDeadlineSeconds"], 600)
        pod = job["spec"]["template"]["spec"]
        self.assertEqual(pod["restartPolicy"], "Never")
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertEqual(pod["initContainers"][0]["name"], "wait-for-gotrue")
        migrator = pod["containers"][0]
        self.assertEqual(migrator["command"], ["/usr/local/bin/appflowy-migrate", "upgrade"])
        cloud = deployments["appflowy-cloud"]["spec"]
        self.assertEqual(cloud["replicas"], 2)
        server = cloud["template"]["spec"]["containers"][0]
        self.assertEqual(migrator["image"], server["image"])
        settings = {e["name"]: e for e in server["env"]}
        self.assertEqual(settings["APPFLOWY_MIGRATION_MODE"]["value"], "verify")
        credentials = [settings[k] for k in ("POSTGRES_USER", "POSTGRES_PASSWORD", "APPFLOWY_DATABASE_URL")]
        self.assertEqual(migrator["env"], credentials)
        for name in ("cloud", "worker", "search", "ai", "mcp"):
            workload = deployments[f"appflowy-{name}"]["spec"]["template"]["spec"]
            checks = [c for c in workload["initContainers"] if c["name"] == "verify-migrations"]
            self.assertEqual(len(checks), 1)
            self.assertEqual(checks[0]["command"], ["/usr/local/bin/appflowy-migrate", "verify"])
            self.assertEqual(checks[0]["image"], server["image"])
            self.assertEqual(checks[0]["env"], credentials)
