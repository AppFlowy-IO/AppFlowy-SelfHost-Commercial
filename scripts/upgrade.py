#!/usr/bin/env python3
"""Coordinate a maintenance window for an existing Compose installation.

The default action only runs the release's read-only plan. See docs/docker-compose.md
before apply or resume. The operator owns backup verification and external clients.
"""
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
JOB = "appflowy_migrate"
INGRESS = "nginx"
# GoTrue finishes its own schema upgrade before the Cloud job. No other database
# consumer from the previous release should be running during that job.
CLIENTS = ("appflowy_backup", "admin_frontend", "appflowy_web", "appflowy_mcp",
           "ai", "appflowy_worker", "appflowy_search", "appflowy_cloud")
REQUIRE_JOB = ("appflowy_cloud", "appflowy_worker", "appflowy_search", "appflowy_mcp", "ai")


class UpgradeFailed(Exception):
    pass


def compose(*args, capture=False):
    result = subprocess.run(["docker", "compose", *args], cwd=ROOT, text=True,
                            capture_output=capture, timeout=1800)
    if result.returncode:
        raise UpgradeFailed(f"Compose {args[0]} failed (exit {result.returncode})")
    return result.stdout


def check_configuration(config):
    services = config["services"]
    job = services.get(JOB, {})
    cloud = services["appflowy_cloud"]
    url = cloud["environment"].get("APPFLOWY_DATABASE_URL")
    # DATABASE_URL wins over APPFLOWY_DATABASE_URL in the CLI. Refuse custom overrides
    # that would run the job against a different database or bypass a dependency.
    if (not cloud.get("image") or job.get("image") != cloud["image"] or not url
            or job.get("environment") != {"APPFLOWY_DATABASE_URL": url}
            or job.get("entrypoint") != ["/usr/local/bin/appflowy-migrate"]
            or job.get("command") != ["upgrade"] or job.get("restart") != "no"
            or cloud["environment"].get("APPFLOWY_MIGRATION_MODE") != "verify"):
        raise UpgradeFailed("Enable docker-compose.migrate.yml with the matching Cloud image and database")
    for name in REQUIRE_JOB:
        if name in services:
            dependency = services[name].get("depends_on", {}).get(JOB, {})
            if (dependency.get("condition") != "service_completed_successfully"
                    or not dependency.get("required", True)):
                raise UpgradeFailed(f"{name} must wait for a successful migration")
    auth = job.get("depends_on", {}).get("gotrue", {})
    if auth.get("condition") != "service_healthy" or not auth.get("required", True):
        raise UpgradeFailed("The migration must wait for GoTrue health")
    return [name for name in CLIENTS if name in services]


def coordinate(action, state):
    # Never log the resolved project. It contains credentials.
    config = json.loads(compose("config", "--format", "json", capture=True))
    clients = check_configuration(config)
    project = config["name"]
    if action == "apply" and state.exists():
        raise UpgradeFailed("An upgrade is paused. Resolve the cause and use resume")
    if action == "resume" and (not state.exists() or state.read_text() != project):
        raise UpgradeFailed("No paused upgrade for this Compose project")

    # A missing executable, broken connection or invalid history must fail before downtime.
    compose("run", "--rm", "--no-deps", "-T", JOB, "plan")
    if action == "plan":
        return
    # A profile change can leave old containers outside the new configuration.
    running = set(compose("ps", "--status", "running", "--services", capture=True).splitlines())
    if JOB in running:
        raise UpgradeFailed("A migration is already running. Wait for its result before retrying")
    if set(CLIENTS).intersection(running).difference(clients):
        raise UpgradeFailed("Stop old database clients from disabled profiles before upgrading")
    if action == "apply":
        state.write_text(project)
    # No automatic restart in a finally block. A later migration may already have committed.
    compose("stop", INGRESS)
    compose("stop", *clients)
    running = set(compose("ps", "--status", "running", "--services", capture=True).splitlines())
    if set(CLIENTS).intersection(running) or INGRESS in running:
        raise UpgradeFailed("Conflicting services remain active. Finish draining before resume")
    compose("up", "-d", "--wait", "--wait-timeout", "900", *clients)
    compose("run", "--rm", "--no-deps", "-T", JOB, "verify")
    compose("exec", "-T", "appflowy_cloud", "curl", "--fail", "--silent",
            "--max-time", "10", "http://127.0.0.1:8000/api/ready")
    compose("up", "-d", "--wait", "--no-deps", INGRESS)
    state.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="plan", choices=("plan", "apply", "resume"))
    action = parser.parse_args().action
    state = ROOT / ".appflowy-upgrade-paused"
    try:
        # Serialize operators on this checkout. PostgreSQL separately serializes the DDL.
        with (ROOT / ".appflowy-upgrade.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            coordinate(action, state)
    except BlockingIOError:
        sys.exit("Another upgrade is running from this checkout")
    except (UpgradeFailed, subprocess.TimeoutExpired, OSError, ValueError) as error:
        if state.exists():
            print("Upgrade paused. Check service state and migration logs before resume.", file=sys.stderr)
        sys.exit(str(error))


if __name__ == "__main__":
    main()
