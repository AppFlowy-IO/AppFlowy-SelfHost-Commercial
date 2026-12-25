"""The optional upgrade overlay must use the pinned Cloud release and gate new consumers."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import sys
from unittest.mock import patch
import unittest
import uuid

from configuration import ROOT, isolated_source
from images import clean_environment

sys.path.insert(0, str(ROOT / "scripts"))
import upgrade
sys.path.pop(0)

OVERLAY = "docker-compose.migrate.yml"
JOB = "appflowy_migrate"
CONSUMERS = ("appflowy_cloud", "appflowy_worker", "appflowy_search", "appflowy_mcp", "ai")


class MigrationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = isolated_source(Path(temporary.name))
        shutil.copyfile(ROOT / OVERLAY, self.root / OVERLAY)
        self.env = clean_environment()

    def services(self, backup=False):
        files = ["docker-compose.yml"]
        if backup:
            files.append("docker-compose.backup.yml")
        flags = [arg for name in files + [OVERLAY] for arg in ("-f", name)]
        result = subprocess.run(["docker", "compose", "--env-file", "deploy.env", *flags,
                                 "config", "--format", "json"], cwd=self.root, env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, "Unable to render migration overlay")
        return json.loads(result.stdout)["services"]

    def test_cloud_image_and_database_match_and_only_required_settings_reach_job(self):
        for backup in (False, True):
            with self.subTest(backup=backup):
                services = self.services(backup)
                job, cloud = services[JOB], services["appflowy_cloud"]
                self.assertEqual(job["image"], cloud["image"])
                self.assertEqual(job["entrypoint"], ["/usr/local/bin/appflowy-migrate"])
                self.assertEqual(job["command"], ["upgrade"])
                self.assertEqual(job["restart"], "no")
                self.assertTrue(job["healthcheck"]["disable"])
                self.assertFalse(job.get("ports") or job.get("volumes"))
                self.assertEqual(set(job["environment"]), {"APPFLOWY_DATABASE_URL"})
                self.assertTrue(job["environment"]["APPFLOWY_DATABASE_URL"]
                                == cloud["environment"]["APPFLOWY_DATABASE_URL"])
                self.assertEqual(cloud["environment"]["APPFLOWY_MIGRATION_MODE"], "verify")
                self.assertEqual(job["depends_on"]["gotrue"]["condition"], "service_healthy")
                for service in CONSUMERS:
                    self.assertEqual(services[service]["depends_on"][JOB]["condition"],
                                     "service_completed_successfully")

    def rehearse(self, action, fail=None, running=""):
        self.calls = []
        config = {"name": "isolated-upgrade", "services": self.services()}

        def compose(*args, capture=False):
            self.calls.append(args)
            if fail and fail in args:
                raise upgrade.UpgradeFailed("injected failure")
            if args[0] == "config":
                return json.dumps(config)
            if args[0] == "ps":
                return running
            return ""

        with patch.object(upgrade, "compose", compose):
            upgrade.coordinate(action, self.root / "paused")

    def test_plan_and_preflight_failure_leave_old_release_available(self):
        self.rehearse("plan")
        self.assertEqual([call[0] for call in self.calls], ["config", "run"])
        with self.assertRaises(upgrade.UpgradeFailed):
            self.rehearse("apply", fail="plan")
        self.assertFalse((self.root / "paused").exists())
        self.assertNotIn(("stop", "nginx"), self.calls)
        for running in ["appflowy_backup", JOB]:
            with self.assertRaises(upgrade.UpgradeFailed):
                self.rehearse("apply", running=running)
            self.assertNotIn(("stop", "nginx"), self.calls)

    def test_overrides_cannot_target_another_database_or_start_a_consumer_early(self):
        config = {"services": self.services(backup=True)}
        services = config["services"]
        upgrade.check_configuration(config)
        for target, change in [
            (services[JOB]["environment"], {"DATABASE_URL": "another-database"}),
            (services[JOB]["depends_on"]["gotrue"], {"condition": "service_started"}),
            (services["appflowy_search"]["depends_on"][JOB], {"required": False}),
            (services["appflowy_worker"], {"depends_on": {}}),
        ]:
            with patch.dict(target, change), self.assertRaises(upgrade.UpgradeFailed):
                upgrade.check_configuration(config)

    def test_failed_drain_migration_and_readiness_preserve_pause_across_invocations(self):
        for action, fault, live in (("apply", None, "appflowy_worker"),
                                    ("resume", "--wait-timeout", ""),
                                    ("resume", "verify", ""), ("resume", "exec", "")):
            with self.assertRaises(upgrade.UpgradeFailed):
                self.rehearse(action, fail=fault, running=live)
            self.assertEqual((self.root / "paused").read_text(), "isolated-upgrade")
            self.assertIn(("stop", "nginx"), self.calls)
            self.assertFalse(any(c[0] == "up" and "nginx" in c for c in self.calls))
            if live:
                self.assertFalse(any(c[0] == "up" for c in self.calls))
        with self.assertRaises(upgrade.UpgradeFailed):
            self.rehearse("apply")
        self.rehearse("resume")
        self.assertFalse((self.root / "paused").exists())
        self.assertEqual(self.calls[-1], ("up", "-d", "--wait", "--no-deps", "nginx"))
        with self.assertRaises(upgrade.UpgradeFailed):
            self.rehearse("resume")

    def test_second_operator_cannot_resume_while_first_owns_the_checkout(self):
        state = self.root / ".appflowy-upgrade-paused"
        state.write_text("isolated-upgrade")
        with (self.root / ".appflowy-upgrade.lock").open("a") as owner:
            fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.object(upgrade, "ROOT", self.root), patch.object(upgrade, "compose") as compose, \
                    patch.object(sys, "argv", ["upgrade.py", "resume"]):
                with self.assertRaisesRegex(SystemExit, "Another upgrade is running"):
                    upgrade.main()
                compose.assert_not_called()
        self.assertEqual(state.read_text(), "isolated-upgrade")

    @unittest.skipUnless(os.environ.get("APPFLOWY_TEST_MIGRATION_COMPOSE") == "1",
                         "requires an isolated Docker project and a local BusyBox image")
    def test_failed_job_stays_stopped_until_explicit_retry(self):
        # Exercise Compose itself without production images, published ports, volumes or credentials.
        # The server repository covers the real PostgreSQL process and migration history separately.
        services = self.services()
        project = "migrate-" + uuid.uuid4().hex[:12]
        image = "busybox:1.37.0"
        manifest = self.root / "test.json"
        cmd = ["docker", "compose", "-f", str(manifest), "-p", project]

        def compose(*args):
            return subprocess.run([*cmd, *args], cwd=self.root, env=self.env,
                                  capture_output=True, text=True, timeout=45)

        def state(service):
            cid = compose("ps", "--all", "--quiet", service).stdout.strip()
            if not cid:
                return None
            result = subprocess.check_output(["docker", "inspect", cid], env=self.env,
                                             text=True, timeout=10)
            item = json.loads(result)[0]
            return (item["Id"], item["State"]["Status"], item["State"]["ExitCode"],
                    item["RestartCount"], item["State"]["StartedAt"])

        def deploy(exit_code):
            job = services[JOB]
            fixture = {JOB: {"image": image, "restart": job["restart"],
                             "command": ["sh", "-c", f"exit {exit_code}"]}}
            for name in CONSUMERS:
                fixture[name] = {"image": image, "command": ["sleep", "180"],
                                 "depends_on": {JOB: services[name]["depends_on"][JOB]}}
            for service in fixture.values():
                service["network_mode"] = "none"
            manifest.write_text(json.dumps({"services": fixture}))
            return compose("up", "--pull", "never", "-d", "--wait", "--wait-timeout", "20")

        self.addCleanup(compose, "down", "--timeout", "1")
        previous = None
        for _ in range(2):
            failed = deploy(42)
            self.assertNotEqual(failed.returncode, 0)
            stopped = state(JOB)
            self.assertIsNotNone(stopped, failed.stderr)
            self.assertEqual(stopped[1:4], ("exited", 42, 0))
            self.assertNotEqual(previous, stopped, "the explicit retry did not start a new process")
            # Watch the initial failure beyond two complete 27-second retry budgets.
            time.sleep(60 if previous is None else 2)
            self.assertEqual(state(JOB), stopped)
            previous = stopped
            for name in CONSUMERS:
                row = state(name)
                self.assertTrue(row is None or row[1] == "created", f"{name} started too early")
        result = deploy(0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state(JOB)[1:4], ("exited", 0, 0))
        for name in CONSUMERS:
            self.assertEqual(state(name)[1], "running")
