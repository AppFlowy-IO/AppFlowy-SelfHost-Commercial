# Deployment CI

[Documentation](README.md)

[Deployment integration](../.github/workflows/deployment-test.yml) and
[AppFlowy Backup integration](../.github/workflows/backup-test.yml) report **Deployment tests**
and **Backup tests** on every PR. Pushes to `main`, `master` and `release/public/**` trigger these
workflows only when a root `docker-compose.yml` or `docker-compose.*.yml` file changes.
The same rules apply to `.yaml` files.

| Change | Automatic checks |
| --- | --- |
| No root Compose changes, including release notes, `deploy.env`, CI, Helm or Swarm changes alone | PRs report the required results after change detection. Source checks, image resolution and runtime jobs skip. |
| Only the Web image changed consistently across Compose, generated Swarm and Helm, optionally with documentation | Run source checks and resolve images. Skip all runtime jobs. |
| Any other Compose change, including overlays or a mix of Compose and code changes | Run source checks, image resolution, all three deployment jobs and Compose Backup acceptance. |

The detector compares each PR head to its merge base and the commits before and after each push.
New branches use the merge base with the default branch. To qualify a change outside Compose,
run both workflows manually from GitHub Actions. Each manual run selects its full suite.
Only Backup integration enables `APPFLOWY_BACKUP_PROFILE=backup`.

Release notes can merge before the images exist. Look for compatibility results on the
[image update PR](RELEASE_IMAGES.md#automatic-update-prs) for the corresponding version.
Docker CI publishes the selected images and sends its run URL and version. The receiver
waits for that run to succeed before opening the PR with the published digests. Creating
a `release/public/<version>` branch still triggers the separate Docker build.

When a PR is merged, [Cancel merged PR CI](../.github/workflows/cancel-merged-pr-runs.yml)
cancels its unfinished Backup, deployment, and release Docker workflow runs, including queued
and approval-waiting runs and earlier PR revisions. It verifies the head repository, branch,
commit history, and run attempt before cancellation. Post-merge checks on the target branch
continue normally. The cleanup runs from the trusted base revision without PR-head code.
Cancelling a release Docker run also requests cancellation of its exact dispatched Docker CI
build; it does not cancel other releases. Normal cancellation permits existing diagnostic and
deployment cleanup steps to finish.

The `main` branch requires the always-running **Deployment tests** and **Backup tests**
aggregate checks from GitHub Actions. They fail when change detection fails, source validation
fails, or any selected integration job fails, is cancelled, or is unexpectedly skipped.
Only pushes use workflow-level path filters so every PR can satisfy both required checks.
Branch protection and the repository's auto-merge setting are configured separately from
the workflow files. Automated image-update PRs enable squash auto-merge after
both gates pass, except those that change the MCP image, which wait for a separate PR that ports
the copied MCP files; other PRs do not opt in automatically. See [Release image updates](RELEASE_IMAGES.md).

## What a passing run verifies

Each job starts a fresh installation on its own disposable GitHub-hosted Linux runner:

| Job | Deployment under test |
| --- | --- |
| Compose | The root `docker-compose.yml`, with isolated test configuration. |
| Swarm | `docker-swarm/docker-stack.yml` on a single-node Swarm, with staged startup. |
| Helm | `helm/appflowy-cloud` in a real kind Kubernetes cluster, through the chart's Ingress resources and an ingress controller. |

Swarm's local public origin is `http://127.0.0.1`, avoiding Docker versions whose published ingress ports hang on IPv6 `localhost`. Requests still pass through Swarm's published ingress port and Nginx. Compose and Helm use `http://localhost`.

The workflow resolves the AppFlowy application's image tags once and passes the same immutable Linux AMD64 image digests to the runtime jobs. It does not resolve or pull the Backup image. Image identity checks compare the actual running images against the lock. Before applying those pins, CI also checks the Helm chart's source image references so an incorrect repository or tag cannot be hidden by CI overrides. Helm retains its chart's Redis image and uses a pinned ingress controller in place of Compose/Swarm's standalone Nginx; these exceptions are recorded separately. The Swarm parity check also fails if its generated files have drifted from the root Compose sources.

Both workflows qualify the image references in the proposed deployment files. The selected
Cloud image must include the MCP policy migrations, and MCP must support the configured
GoTrue audience. For an intentional local qualification, `ci/images.py` accepts
`--server-tag` and `--web-tag` and records each overridden reference alongside its original
`configured_source`. See
[Release image updates](RELEASE_IMAGES.md) for publisher events, `_test` exclusions, and review requirements.

All runtime jobs must verify:

- Service readiness and the public API, authentication, Web, Admin, and AI-app (MCP) routes.
  Every MCP route (`/mcp`, `/api/mcp`, `/api/mcp/...`, the OAuth and MCP discovery documents,
  and `/.well-known/openai-apps-challenge`) must answer with MCP's own reply. MCP is on by
  default, but CI installs no One, Team or Enterprise license, so MCP refuses as if it were off:
  its `mcp_disabled` 503. While MCP serves, that is its 401 Bearer challenge naming its resource
  metadata on `/mcp` and `/api/mcp`, its unknown-client error on `/api/mcp/clients`, and its
  discovery metadata on the discovery documents. CI gives MCP the domain-challenge token
  `ci-challenge-token`, which MCP must serve as plain text whether it is on or off. AppFlowy
  Web's 200 page for an unrouted path fails.
- Administrator authentication, ordinary-user provisioning, login, and workspace access.
- Authenticated MCP settings for the ordinary workspace owner, including after workload
  replacement and Backup restore. This request uses the GoTrue access token and exercises
  MCP's audience validation even when the fixture has no MCP license.
- Document creation/readback, database creation, and row creation/edit/readback.
- Attachment upload/download with byte equality, completed Worker HTML import, and keyword search.
- Two browser clients exchanging document edits, reconnecting after Cloud replacement, and retaining content after reload and in a fresh browser context.
- Replacement of storage/application services, followed by readback of the same documents, rows, attachments, imports, and search results. New imports and search indexing must also work after recovery.
- Five checks in the final **Register through AppFlowy Web and sign in from a fresh browser** step: sign-up through Web's form, workspace access, document creation and editing, password sign-in to the same account in a fresh browser context, and readback of that same document's saved title and content. This journey uses neither an API-created user nor injected login tokens.

The default license allows one occupied seat. After every recovery and image check passes, the final step removes only this disposable CI run's verified ordinary-user fixture through the supported Admin API. It checks the recorded creation UUID, generated email, sole workspace ownership, and single membership before deletion, then requires occupied seats to drop from one to zero with the license limit unchanged. The new browser user therefore exercises normal registration within the existing license. Cleanup is restricted to GitHub-hosted CI; it does not delete accounts in the retained local test deployment.

Tests fail on timeouts and failed assertions. Registry download failures also fail the run; the workflow does not silently skip a deployment or a required application check.

After deliberate dependency replacement, existing-user verification allows a bounded
15-second recovery window for application error 1017 while Redis connections reconnect.
Authentication/permission rejections and other errors fail immediately, and verification
must succeed before the original document, row, attachment and search assertions run.
New-user provisioning is not retried by this recovery probe.

Before creating Search fixtures, the administrator's read-only Search overview must report
indexing admission enabled and the service reachable. Fresh installations require two healthy
checks; fixtures must not race that startup gate. This wait is bounded to 60 seconds and never
changes the admission setting. Keyword-search readback remains a separate required assertion.

## Backup acceptance

The separate **AppFlowy Backup integration** check qualifies Backup on pull requests and release
branch pushes. It uses the Backup image configured in `docker-compose.backup.yml`.
A manual run can supply the optional `backup_image` input to test a matching release tag
or digest alongside the configured core images. Each run resolves the selected tags to
digests for reproducibility. Cloud owns the Backup API and database
migrations, so the selected Cloud image must include Backup support too.
The image publishing process must keep the selected Cloud and Backup builds compatible. These
deployment workflows consume published images; they do not build or publish replacement images.
The workflow sets `APPFLOWY_BACKUP_PROFILE=backup`, resolves immutable core and Backup image
digests, and installs the root Compose deployment with `docker-compose.backup.yml`. The runtime
harness writes that profile into the isolated installation's `.env` so ordinary Compose
redeployment keeps Backup enabled. An unavailable image or missing Backup capability fails this
workflow; it is separate from the standard **Deployment tests** check.

The dedicated workflow runs the core application and browser journeys plus the production Backup
process, public Admin API, and restore coordinator. Its additional checks are implemented in
[ci/backup_smoke.py](../ci/backup_smoke.py):

- Discover a ready runner with online backup, schedules, export, and ZIP restore capabilities.
- Dispatch a real one-shot schedule, verify its one-hour retention and expiry metadata, and remove
  the schedule without removing the generated recovery point.
- Check the recovery manifest's online capture interval and omitted derived-data options.
- Export a portable full ZIP, download it as an administrator, reject anonymous and ordinary-user
  downloads, and import it using the server's advertised multipart size.
- Change a database row after capture, restore the imported ZIP, and verify the captured account's
  workspace access, document marker, original row value, attachment bytes, and document/row keyword
  search. Ordinary users must still be denied administrator Backup access.
- Independently read the PostgreSQL database OID and Docker lifecycle events to verify the database
  switch and that every prior writer stopped before the first writer restarted. Check that resource
  writers were replaced, GoTrue restarted, verification-only mode ended, and persisted storage selections
  agree. A short cutover missed by HTTP polling must still have complete daemon event evidence.
- Run ordinary Compose deployment again and require the restored selections and application
  fixture to survive. The runtime harness checks the selected storage across the application
  services rather than relying only on a completed job status.
- Capture a second recovery point including the local Search cache and embeddings, restore it
  through the retained recovery path, and check that Search rebuilds correctly.
- Export and import identity-redacted, synthetic-content, and empty-content profiles against the
  migrated schema. Delete generated export artifacts, wait for catalog deletion, and require their
  downloads to become unavailable.

The lane retains actual Compose source and environment-file references under its private runtime
directory. It adds only explicit CI overrides, so Backup's generated bucket, Redis database, and
Search-directory selections remain effective after recreation. A flattened resolved Compose file
cannot provide that persistence contract. All profiles use fresh disposable data; existing local
deployment state is never a test input.

Backup bootstrap adds the deployment owner's group before dropping to `postgres`. The harness
grants that group read access to the versioned source and CI overrides, and traversal of their
directories, including when the caller uses `umask 077`. The outer runtime directory stays `0700`
and `.env` stays `0600`; bootstrap copies its settings privately before dropping privileges.
The Backup container explicitly advertises its work directory for restore discovery through
Docker metadata. Its entrypoint grants `postgres` ownership of the shared search-volume root
so restore can create new index generations. With Backup enabled, Search prepares its shared
cache ownership before starting as the same UID (`999`) as Backup. LMDB files retain their
private permissions; their common owner can read the data and write the reader lockfile.

`backup-results.json` records completed checks, readiness transitions, and explicit limits.
While readiness is pending, it identifies missing capabilities and operations, the blocker count,
or a temporary HTTP failure without copying arbitrary API response text into logs.
A successful result checks
document marker bytes, not a decoded CRDT-text equivalence proof; it does not prove a concurrent
HTTP/WebSocket edit fell inside the capture interval. Embedding inclusion is checked without
calling an AI provider. The schedule's expiry timestamp and manual artifact deletion are tested,
but the run does not wait one hour to prove automatic expiration. Redacted ZIPs are validated by
the real import worker; their transformed accounts are not activated and independently audited.
Coordinator interruption, rollback at every cutover phase, cross-version upgrades, and historical
customer archives require the server's separate Backup qualification suite.

The optional [Swarm](docker-swarm.md#backup-and-restore) and
[Helm](../helm/appflowy-cloud/README.md#backup-and-restore) adapters have separate deployment
constraints. Their configuration/adapter tests do not substitute for a complete restore run with
the matching adapter image. This workflow's Swarm and Helm jobs test the core application without
Backup; the Compose Backup lane does not certify Swarm or Kubernetes restore.

### Qualify a locally built Backup image

The local runner uses a new Compose project with its own credentials, named data volumes,
network, and loopback HTTP/TLS ports. It can coexist with an existing local AppFlowy installation
or Swarm. It never joins, resets, or reuses those deployments. Docker Compose 2.30+, Python,
and the packages in `docker-swarm/requirements.txt` are required. All core images selected by the
versioned Compose source and the matching Backup image must already exist in the local Docker
engine; this path records native image IDs and never pulls missing images implicitly.

From the repository root, select the completed local build and a new run identifier:

```bash
umask 077
qualification_id="backup-$(date +%Y%m%d-%H%M%S)"
backup_image="appflowyinc/appflowy_backup:your-build-tag"
qualification_runtime="ci/.local/${qualification_id}"
qualification_images="ci/.local/${qualification_id}-images.json"
qualification_artifacts="ci-artifacts/${qualification_id}"

python3 ci/images.py --local --backup --backup-image "$backup_image" --output "$qualification_images"
python3 ci/local_backup.py up --runtime "$qualification_runtime" --images "$qualification_images" --artifacts "$qualification_artifacts"
python3 ci/local_backup.py backup-test --runtime "$qualification_runtime" --images "$qualification_images" --artifacts "$qualification_artifacts"
```

`backup-test` creates the small ordinary application fixture, runs the Backup acceptance workflow
above, and writes `backup-acceptance.json` only after it passes. It does not run the browser
collaboration or registration journeys. Use the full CI workflow for those checks. A missing or
incompatible image is a failed prerequisite, not a passing restore result.

Collect diagnostics after a success or failure, then remove only that run's resources:

```bash
python3 ci/local_backup.py diagnostics --runtime "$qualification_runtime" --images "$qualification_images" --artifacts "$qualification_artifacts"
python3 ci/local_backup.py cleanup --runtime "$qualification_runtime" --images "$qualification_images" --artifacts "$qualification_artifacts"
```

The runtime must be a private child of `ci/.local/`; keep sanitized artifacts outside it.
The runner records a private ownership token and the local Docker endpoint, labels its containers,
networks and volumes, and refuses resources whose ownership differs. A remote Docker context
cannot be hidden by also setting a local `DOCKER_HOST`. It rejects operator application variables
from the Compose process environment. A new `up` requires a new runtime directory, so rerunning it
cannot overwrite credentials or the selected resources of a retained restore. Keep the runtime
directory until cleanup completes, and share only the sanitized artifact directory.
Cleanup and diagnostics use the private copy of the image lock and original source manifest saved
inside that runtime. They therefore remain available after the repository checkout or the original
image-lock file changes. They still require valid ownership and unchanged installed `.env`, Compose
sources, and CI overrides; generated restore selections remain dynamic. Tests and new deployments
always require the current checkout's fingerprint.

## Configuration and evidence

CI starts with `deploy.env`, generates temporary credentials, disables external AI/semantic indexing and SMTP, and applies settings sized for a test runner. Keyword search remains enabled; the Backup fixture keeps application indexing enabled while disabling the background embedding worker. Helm's checked-in test settings are in [ci/helm-values.yaml](../ci/helm-values.yaml).

Docker Compose **2.30 or newer** is checked before rendering. The renderer and image resolver copy
an explicit list of versioned source files to an isolated directory, excluding the operator's
`.env`, `backup-ops/`, and restored selection files. The image lock includes a source fingerprint
covering both Compose files, source environment files, Nginx inputs, and generated Swarm source;
changing any recorded deployment input requires a new lock. Rendered secrets remain private.

Render contracts also verify that Compose and Swarm preserve an explicitly blank Search URL while
retaining the default when it is absent, and that disabling Search in Helm clears Cloud's URL.
The same render checks assert a fixed legacy bootstrap value (`true` for bundled Compose/Swarm,
derived from `appflowy-search.enabled` for Helm), including immunity to retired flags in the
operator environment. These checks do not start services or validate automatic health admission.

Deployment CI resolves the images currently published for the tags in `deploy.env`; it does not
build the companion server source change. A passing render or ordinary deployment journey cannot
establish empty-URL suppression, the 60-second outage pause, or two-check recovery in those images.
Qualify those runtime behaviors against a release containing the Search health coordinator before
claiming compatibility; no numbered minimum server release has yet been qualified for this change.
See [server rollout requirements](docker-compose.md#server-compatibility-and-rollout).

Compose and Swarm do not explicitly configure Redis AOF or a named Redis data volume. Helm retains its existing chart-specific Redis configuration. CI checks application recovery after service replacement, but does not require a Redis marker to survive or claim that Redis-backed queues and pending work are durable.

The standard workflow uploads an image lock and separate sanitized evidence for Compose, Swarm,
and Helm. The Backup workflow uploads its own image lock and Compose Backup evidence. Review the
application checks, browser results, recovery results, running-image evidence,
and diagnostic logs in those artifacts. `core-acceptance.json` records the completed functional and
recovery checks; `backup-results.json` records the additional Backup checks;
`backup-restore-<job>.json` records database identity, writer lifecycle, and hashed storage selections;
`fixture-cleanup.json` records the verified fixture removal. The final registration journey
produces `registration-results.json` and `registration.log`; available results and logs are
collected even if it fails. Final `acceptance.json` is written only after registration passes.
Resolved environment files, generated account credentials, exported backup ZIPs, and Kubernetes
secrets stay in the runner's temporary directory and are not uploaded.

Completed test evidence is saved before collecting optional service diagnostics. Each diagnostic command has a 30-second timeout; failures produce warnings and sanitized details in `diagnostic-failures.json` while collection continues. Single-node Swarm logs come directly from this stack's local task containers, including retained containers from service replacement. A diagnostic failure does not change the result of an application assertion or bypass a failed test step.

Python and Playwright are CI/test dependencies installed by the workflow. They are **not installation requirements** for AppFlowy: the [Swarm setup guide](docker-swarm.md) uses Docker commands directly.

## Self-hosted upgrade check

[Self-hosted upgrade check](../.github/workflows/self-host-upgrade-check.yml) upgrades the team's
own self-hosted server the way a self-hoster does, then checks it. It finds problems that only an
existing installation shows, such as an `.env` older than the deployment files.

It runs when a root Compose file or overlay changes on `main`, including a merged image update,
and on demand from GitHub Actions. Editing release notes, `deploy.env`, scripts or files under
`docker/` alone leaves the server untouched. The upgrade check does not block merges.

On the server, it runs `git pull --ff-only`, then [`ci/upgrade_check.py`](../ci/upgrade_check.py):

1. **Configuration.** `.env` must have the current `COMPOSE_*` lines from `deploy.env`, every
   profile it turns on must start its services, and Compose must print no warnings. If this
   fails, nothing is pulled or restarted.
2. **Upgrade.** `docker compose pull`, then `docker compose up -d --wait`.
3. **Services.** For one minute, every service must have one running container that passes its
   health check and does not restart.
4. **Routes.** Cloud, GoTrue, Admin and Web must answer through Nginx. If
   [IP restrictions](USER_ACCESS.md#ip-restrictions) deny the Docker host, the check
   requires Nginx to confirm that decision and probes the affected GoTrue or Admin
   route over the private Compose network. Other HTTP errors still fail the upgrade.
   Verify sign-in separately from an allowed network.
5. **Cleanup.** When everything passed, it removes this deployment's images that no container
   uses, so each release does not add to the disk. When anything failed, it keeps them, so going
   back to the previous release needs no download.

The run summary lists every service with its status and image, and marks the ones the upgrade
replaced. The log is public, so the check never prints `.env` values or container logs.

### Set up the server connection

1. Create a key pair for CI. Add its public key to the server's `~/.ssh/authorized_keys`, limited
   to this check, so the key cannot open a shell or run anything else:

   ```text
   restrict,command="sh -c 'cd ~/Team && git pull --ff-only --quiet && exec python3 ci/upgrade_check.py'" ssh-ed25519 AAAA… self-host-upgrade-check
   ```

2. In this repository, create the `self-host-server` environment, allow only the `main` branch to
   deploy to it, and add three secrets:

   | Secret | Value |
   | --- | --- |
   | `SELF_HOST_SSH_HOST` | The server's address |
   | `SELF_HOST_SSH_KEY` | The private key |
   | `SELF_HOST_SSH_KNOWN_HOSTS` | The address, a space, then the server's `/etc/ssh/ssh_host_ed25519_key.pub` |

The workflow connects as `ubuntu`.

## Scope of the result

A green check means that the tested commit and recorded images passed these core workflows on fresh Linux AMD64 installations. It does not certify every AppFlowy feature or every deployment environment.

External AI providers, semantic search, SMTP delivery, OAuth/SAML/LDAP/SCIM, HTTPS certificates, ARM64, upgrades from existing databases, interrupted imports, Redis queue durability, Swarm/Helm backup restoration, multi-node Swarm, and high availability require additional tests. The default kind network plugin does not enforce NetworkPolicy, so this job does not certify network isolation. A fresh-install Backup restore does not replace the release-specific migration steps in the [deployment instructions](../README.md). The [self-hosted upgrade check](#self-hosted-upgrade-check) covers one existing installation: the team's server.

The full Compose and Swarm configurations still contain optional AI; the runtime acceptance profile leaves it disabled. Helm renders its normal templates with a separate CI values overlay. Keep these test overrides explicit when extending coverage so CI cannot hide a broken deployment setting.
