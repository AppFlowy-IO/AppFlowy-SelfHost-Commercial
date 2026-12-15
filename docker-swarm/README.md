# AppFlowy on Docker Swarm

Follow the [step-by-step Docker Swarm setup guide](../docs/docker-swarm.md) for a fresh local installation. Deployment uses **Docker commands and your shell**. Python, package installation, and setup scripts are not required.

The [root docker-compose.yml](../docker-compose.yml) is the source of truth. This folder contains its generated Swarm counterpart, an initial-startup override, and optional development tests. The setup and recorded tests cover one Swarm node; they do not establish multi-node or high-availability support.

## Deployment files

- [docker-stack.yml](docker-stack.yml) preserves the 12 application services, including AI and MCP, with the same application images, environment variables, commands, health checks, ports, and volumes.
- [docker-stack.backup.yml](docker-stack.backup.yml) adds opt-in Backup with the Swarm coordinator and Cloud readiness gate. It starts at zero replicas until the application is ready.
- [docker-stack.bootstrap.yml](docker-stack.bootstrap.yml) initially scales application services to zero so infrastructure and migrations can start in order. It does not change application settings.
- `.local/swarm.env` is the operator's private configuration for the direct Docker guide. It is copied from [deploy.env](../deploy.env), edited, and sourced before [mcp-env.sh](mcp-env.sh) to resolve the public URLs, CORS and proxy settings before deployment.

The guide uses stack `appflowy-swarm` and ports `18081`/`18444`. It leaves AI at zero replicas with AI features disabled. To use AI, configure the provider credentials and enable the service as described in the guide. All 12 services remain in the configuration.

The Swarm counterpart makes these explicit compatibility changes:

- Adds legacy Compose `version: '3.8'` and a default overlay network.
- Removes `depends_on`; Swarm does not implement Compose startup ordering.
- Keeps the Compose `backup` profile out of the base stack. Checked-in source environment defaults are inlined without expanding variables; private Compose restore selections are excluded. Other required environment-file paths are rebased to the repository root. Unknown optional/raw files and profiles fail generation for explicit review.
- Excludes the Compose-only `server-logs` collector and its Cloud endpoint/token settings. Its container discovery uses Compose project/service labels and has no Swarm adapter. Enabling `APPFLOWY_SERVER_LOGS_PROFILE` in the shell does not enable log export on Swarm; Admin reports collection as unsupported. Use Docker directly for Swarm log diagnostics.
- Converts `restart` to `deploy.restart_policy`, retaining Swarm's default of one replica and using stop-first updates. Omitting an explicit base replica count lets the bootstrap override set zero replicas on older Docker CLIs.
- Constrains PostgreSQL, MinIO, and Search to `node.labels.appflowy.data == true` so local volumes remain on the designated data node.
- Keeps MinIO at Swarm's default one replica. Compose starts MinIO only when both S3 keys are set, but `docker stack` cannot evaluate that rule. With an [AWS IAM role](../docs/S3_CONFIG.md#aws-s3-with-an-iam-role) instead of keys, MinIO would start with its default login. The S3 guide gives the `-c` file that turns it off; like every file passed to `docker stack deploy`, it must declare `version: '3.8'`.
- Converts Nginx's configuration and certificate mounts to Swarm configs, and its TLS private key mount to a Swarm secret. Source paths are relative to this folder.

Nginx keeps the Compose port syntax, which Swarm publishes through its routing mesh. The mesh does not preserve client source addresses, so MCP's per-address OAuth limit and audit log, and LDAP sign-in throttling, see one address for every client. See [client addresses](../docs/docker-swarm.md#client-addresses) before exposing a Swarm installation to the internet.

Redis matches the root Compose configuration: the image's default command, with no explicit AOF settings, named Redis data volume, or health check. The base stack does not guarantee that Redis-backed queues or pending work survive replacement. See [storage and Redis](../docs/docker-compose.md#storage-and-redis).

## Client access scope

The generated base stack carries `APPFLOWY_OFFICIAL_CLIENT_MODE` to Cloud and MCP,
defaulting to `off`. Cloud receives `APPFLOWY_OFFICIAL_CLIENT_ORIGIN` from
`APPFLOWY_BASE_URL`. It also inherits optional `APPFLOWY_OFFICIAL_CLIENT_KEYS`
and `APPFLOWY_OFFICIAL_CLIENT_READS_PER_SECOND` from the exported environment.
Leave unused names unset. The generator preserves these names without reading
operator values. Use a canonical HTTPS base URL. Apply Cloud migrations and
verify compatible Cloud and MCP images before enabling `protect`.
Export `APPFLOWY_GOTRUE_REDIRECT_ALLOW_LIST` only after checking
[GoTrue redirects](../docs/docker-compose.md#gotrue-redirects). Unset or blank
retains the existing wildcard for compatibility.

Native enrollment, Web sessions, Ed25519 signing and Web pin distribution are
**Compose-only overlays**. The generated Swarm stack omits those mounts and
proxy routes. Keep enforcement disabled until equivalent secure file delivery,
ingress rules and client support have been independently provided and tested.
See [private client access](../docs/docker-compose.md#private-client-access) for
the Compose workflow.

## Startup and storage

`docker stack deploy` submits a deployment; it does not establish application readiness or automatically load `.env`. The guide explicitly loads a trusted shell-compatible environment file, deploys the original YAML files once, and waits for each stage: PostgreSQL/Redis/MinIO, GoTrue, Cloud and its migrations, then Worker/Search/MCP/Web/Admin/Nginx. AI is optional. Passing an already interpolated Compose rendering through another interpolation step can change literal dollar signs, including those in Search's health check.

The bootstrap override is for initial startup or a planned restart: applying it to a running stack scales application services down. For release upgrades, follow the migration and rollout requirements in the [root deployment instructions](../README.md). A generic Swarm rolling update does not implement that sequence, and the local tests have not validated release upgrades.

Label one designated data node `appflowy.data=true`. Docker's local volumes do not move when services move to another node. Single-replica services have downtime during replacement. Multiple Cloud replicas, shared storage, stateful failover, and cross-node networking require separate validation. Backup support uses the opt-in coordinator described below.

## Backup and restore

The opt-in [Backup stack overlay](docker-stack.backup.yml) requires a Backup image containing the Swarm deployment adapter and matching Cloud/Worker/Search images. Its deployment and storage contract is described in [the setup guide](../docs/docker-swarm.md#backup-and-restore). The base stack does not start Backup, even if the Compose `APPFLOWY_BACKUP_PROFILE` setting is enabled.

The adapter supports **one ready manager**, labeled `appflowy.data=true`, with at most one replica per service. Cloud, GoTrue, Worker, and Search must be running before restoration; AI may remain disabled at zero replicas. The supported inventory contains the 11 application/infrastructure services that preceded MCP plus Backup. The Backup overlay sets MCP to zero replicas and clears its advertised origin in Cloud and Web. The adapter cannot drain MCP or update its restore selections. Keep the overlay active across redeployments. Additional writer services and global services require a reviewed adapter extension.

Online full backups, portable exports, and prepared backup/ZIP restoration use the existing backup engine. Restore saves service identities and specifications, scales every writer service to zero, waits for its tasks to stop, and then uses the shared database activation journal. Service updates use the Docker Engine's version check so a concurrent update cannot be overwritten. Cloud starts behind `/api/ready` validation before the remaining writers resume. The coordinator controls its worker through a private socket, preserving the coordinator while draining Backup's database connections.

Keep the private `backup_work` volume and host runtime directory. The adapter publishes `docker-stack.restore.json` there, containing the selected bucket, Redis database, and Search directory. **Include this file on every subsequent stack deployment.** Ordinary task replacement retains the selection in Swarm's service specification. Omitting the file during redeployment can reconnect the application to the original resources.

Do not redeploy, scale, update, remove, or replace services during restoration. An unexpected service identity/specification change stops automatic activation. `swarm-operation.json` records an update whose response may have been lost: the coordinator accepts the exact applied specification at a newer Engine version, or safely repeats the same update against its original version. A conflicting identity, specification, or version remains fenced for operator recovery; retain its journal and investigate rather than deleting the state.

Legacy maintenance-lease capture, multi-node operation, external schedulers, and release migration automation are outside this adapter's supported contract. Unit tests cover service fencing, interrupted updates, configuration drift, and persistent selections. A Backup-enabled Swarm end-to-end acceptance run is still required with the final published image before release; the standard deployment CI lane only exercises the application stack.

## Optional: maintain source parity

These are development checks, not deployment prerequisites. Install Python 3.10 or later and PyYAML in an isolated environment only when using the generator or automated harness:

```bash
python3 -m venv docker-swarm/.venv
source docker-swarm/.venv/bin/activate
python3 -m pip install -r docker-swarm/requirements.txt
python3 docker-swarm/generate.py --check
```

After editing the root Compose file, regenerate and review its counterpart:

```bash
python3 docker-swarm/generate.py
python3 docker-swarm/generate.py --check
```

[generate.py](generate.py) reads raw YAML without loading `.env` or resolving variables. Its parity check fails when the committed counterpart is stale. See [deployment CI](../docs/deployment-ci.md) for Compose, Swarm, and Helm checks.

## Optional: isolated automated tests

The [local.py](local.py) test harness also requires the Docker Compose plugin. It is separate from the direct Docker installation above and uses a different stack namespace, ports, credentials, and volumes. [prepare.py](prepare.py) derives its configuration from the committed Swarm file and [deploy.env](../deploy.env); it never reads your root `.env` or `.local/swarm.env`.

The test profile runs 11 services with AI omitted and semantic embedding workers disabled. Keyword search remains enabled. It generates test credentials, uses local-only SMTP settings, applies smaller resource settings, adds startup health checks, and pins native-platform images to registry digests. Redis retains the base stack's configuration; this profile does not add Redis persistence. Runtime files and evidence live in the ignored `.local/` directory. Keep it private and retain credentials when retaining the test volumes.

With the optional Python environment active:

```bash
python3 -m unittest discover -s docker-swarm/tests -p 'test_*.py'
python3 docker-swarm/local.py up
python3 docker-swarm/local.py status
python3 docker-swarm/local.py test
python3 docker-swarm/local.py verify
```

`up` pulls images, initializes Swarm if needed, and starts the test stack in stages. `up --no-pull` reuses cached image digests. Rerunning it stops the test application and restarts it in order with retained volumes. The harness requires a local Docker endpoint and single-node manager; ownership checks prevent it from changing unrelated services.

The test URL defaults to **<http://127.0.0.1:18080>**, with development TLS on `18443`. Explicit IPv4 avoids Docker's IPv6 ingress issue described in the setup guide. Retained runs use the URL recorded in `.local/metadata.json`. The ordinary user's login is in `.local/ordinary-user.json`; administrative credentials are in `.local/credentials.json`. The default stack is `af-swarm-local`, or the previously recorded stack name. Existing metadata retains the original `af-swarm-local-20261006` experiment's settings.

Optional overrides are `SWARM_TEST_DIR`, `SWARM_STACK_NAME` (must start with `af-swarm-`), `SWARM_HTTP_PORT`, and `SWARM_TLS_PORT`. Use the same values in every terminal for a test run.

To replace selected test services and verify retained fixtures:

```bash
python3 docker-swarm/local.py replace postgres redis minio appflowy_search
python3 docker-swarm/local.py verify
```

### Two-browser realtime and reconnect test

This optional test needs Node.js and the locked browser dependencies:

```bash
npm ci --prefix ci
ci/node_modules/.bin/playwright install chromium
```

Run `local.py test` first to create the ordinary user and workspace, then start:

```bash
node docker-swarm/tests/ui_smoke.mjs
```

The test launches separate browser contexts, creates a document, and checks edits in both directions. When it prints `ready_for_cloud_replacement`, run this in a second terminal:

```bash
python3 docker-swarm/local.py replace appflowy_cloud
```

Cloud replacement signals the waiting browser test after recovery. It checks reconnection, another edit, both client reloads, and a fresh third context without cached document data. Results and screenshots are saved under `.local/`.

To reuse an existing AppFlowy Web checkout's installed Playwright, set `APPFLOWY_WEB_DIR` to that directory. `SWARM_BROWSER_CHANNEL=chrome` uses an installed Google Chrome instead of the default Chromium. These browser dependencies are unrelated to deployment requirements.

### Browser registration test

With the test deployment running and the same Playwright dependencies installed:

```bash
node docker-swarm/tests/registration_smoke.mjs
```

The test checks five outcomes: sign-up through Web's form in a clean browser, workspace access, document creation and editing, password sign-in to the same account in another fresh browser context, and readback of the same document's saved title and content. It does not provision the user through an API or inject login tokens. Sign-up and automatic email confirmation must be enabled, as they are in the isolated test profile; SMTP delivery is outside this test. An available license seat is required. The standalone test does not remove existing users to make room.

Results are saved as `registration-results.json` in the private test directory, with generated credentials in `registration-user.json`. Keep that directory private. Deployment CI runs this journey in its final step for Compose, Swarm, and Helm, after all recovery and image checks. CI first verifies and removes only its own disposable ordinary-user fixture, releasing the default license's occupied seat without changing the license. That cleanup cannot run through the local harness. CI uploads only sanitized evidence; see [deployment CI](../docs/deployment-ci.md) for the ownership checks and result files.

### Stop the automated test stack

```bash
python3 docker-swarm/local.py down
```

Volumes are retained. `python3 docker-swarm/local.py down --leave-swarm` additionally leaves a Swarm created by the harness only when its ownership checks pass and no services or other nodes remain. This command does not manage the separate `appflowy-swarm` stack from the direct Docker guide.

## Recorded local evidence

On 2026-10-06, the Swarm files of that date, before MCP was added, passed a fresh local Linux ARM64 run with 10 services active and AI disabled. The stack with `appflowy_mcp` has not had a recorded local run yet. Redis retained the root Compose defaults without added AOF settings, a named volume, or a health check. All running application image IDs matched the recorded native image lock.

The run passed authentication, document operations, database row creation/edit/readback, attachment byte equality, Worker HTML import, and keyword search. Two browser clients exchanged edits, reconnected after Cloud replacement, and retained matching content after reload and in a fresh browser context. After PostgreSQL, MinIO, Redis, Search, and Worker replacement, existing application data remained readable and fresh imports and search indexing passed. Temporary service interruptions are expected during replacement.

Sanitized results are stored locally in the ignored `ci/.local/swarm-final-evidence/` directory. The temporary verification stack and its volumes were removed. The separately retained `af-swarm-local-20261006` experiment used an older Redis override; it is not the configuration validated by this final run.

These checks do not establish Redis queue durability, multiple-node operation, HA, AI features, HTTPS application workflows, release upgrades, backup restoration, or interrupted-import recovery. See the [deployment CI guide](../docs/deployment-ci.md) for automated coverage and limits.
