# AppFlowy Self-Hosted system architecture

[Documentation](README.md)

AppFlowy clients send workspace requests and live edits to **Cloud**. External AI apps
connect to **MCP** for workspace tools. Cloud, **AI** and MCP query **Search** over
the internal network. **Worker** pulls jobs from Redis, so you can
[add Worker replicas](#scale-workers-horizontally) without changing client routes or scaling Cloud.

[![Nginx routes clients to Cloud and MCP. Cloud calls AI. Cloud, AI and MCP query Search. Redis Streams carry background jobs to Worker replicas and indexing tasks to Search.](assets/architecture/system.svg)](assets/architecture/system.svg)

[Open the full-size diagram](assets/architecture/system.svg). Solid arrows show requests.
Dashed arrows follow queued work. Both sets of streams use the same Redis instance.

## Services and entry points

In the supplied [Docker Compose deployment](../docker-compose.yml), only
[Nginx](../docker/nginx/nginx.conf) publishes host ports. It routes sign-in requests
under `/gotrue/` to GoTrue. The addresses below are internal Compose defaults.

| Service and address | Responsibility |
| --- | --- |
| **appflowy-cloud**<br>`appflowy_cloud:8000` | Handles workspace APIs under `/api` and realtime sync over `/ws`. Checks permissions, forwards chat and search requests, and queues background jobs. |
| **appflowy-worker**<br>`appflowy_worker:4001` | Creates snapshots, imports and exports workspaces, duplicates pages and prepares content for indexing. Port 4001 serves health checks and metrics. Jobs arrive through Redis. |
| **appflowy-ai**<br>`ai:5001` | Handles chat and writing requests from Cloud, calls the [configured model provider](MODEL_CONFIG.md) and streams answers back through Cloud. |
| **appflowy-search**<br>`appflowy_search:4002` | Maintains the keyword index, processes embedding jobs when enabled and returns results the caller can access. |
| **appflowy-mcp**<br>`appflowy_mcp:8002` | Serves the [Model Context Protocol](docker-compose.md#ai-apps-mcp) at `/mcp` and OAuth under `/api/mcp`. Executes tools with the user's workspace permissions. |

## How the services work together

### From a live edit to a search result

Cloud shares an edit with connected clients and queues background work. A Worker prepares
the changed content and publishes indexing tasks through Redis. Search consumes those
tasks and updates its indexes. Interactive queries go straight to Search over HTTP, so
collaborators can see an edit before the new text appears in search results.

### Chat with workspace content

AI can ask Search for page context directly. The optional
[saved-chat MCP tool](docker-compose.md#shared-spaces-in-saved-chats) uses a separate
private connection to list shared spaces. [Chat page mentions and writing with selected
documents](SEARCH_CONFIG.md#chat-page-mentions) work independently of that tool.
The 0.22.10 images predate chat page mentions, session-based writing search and automatic
saved-chat MCP setup.

### Workspace export

Cloud records the request in PostgreSQL and queues the job in Redis.
One Worker builds the archive, writes it to [MinIO or S3](S3_CONFIG.md) and updates the job
status in PostgreSQL. The client can check progress through Cloud regardless of which
Worker took the job.

## Scale Workers horizontally

Compose starts one `appflowy-worker` by default. Additional replicas join the same
Redis Streams consumer groups and process independent jobs in parallel. Each stream
entry has one owner at a time. If a Worker stops before acknowledging a job, a peer
can reclaim and retry it after the Worker releases it or its heartbeat expires.

Extra replicas help most when jobs span several workspaces. Some tasks take turns within
a workspace, and only one Worker at a time projects folder changes into PostgreSQL.
Keep **one Search replica** with the supplied [keyword index volume](SEARCH_CONFIG.md#configure-the-index-path).
Search owns the index files and requires a single writer.

### Before you scale

- Run the same Worker image against the same PostgreSQL database, Redis database and
  object storage bucket on every replica.
- Let Compose assign each container a unique hostname. Sharing a fixed `hostname`,
  `APPFLOWY_WORKER_INSTANCE_ID` or `APPFLOWY_WORKER_CONSUMER_NAME` can give multiple
  Workers the same consumer identity.
- Count every replica in the [PostgreSQL connection budget](HARDWARE_SIZING.md#connection-budget).
  Three Workers with a pool limit of 16 each need a budget of 48 connections.
- Return to one Worker before starting a [Compose restore](docker-compose.md#backup).
  The [Swarm](docker-swarm.md#backup-and-restore) and
  [Helm](../helm/appflowy-cloud/README.md#backup-and-restore) Backup configurations
  require one Worker replica while enabled.

### Run three Workers

On an existing Compose installation, wait for Cloud to finish migrations and become
healthy. From the repository root, set the total replica count to three.

```bash
docker compose up -d --no-deps --scale appflowy_worker=3 appflowy_worker
docker compose ps appflowy_worker
```

Expect three running containers. An administrator can also check for three distinct
live instances with `GET /api/admin/worker-instances` on Cloud. Compare queue wait times
and jobs completed per minute under similar load. To return to one Worker, repeat
the first command with `appflowy_worker=1`.

For Kubernetes, set `appflowy-worker.replicaCount` to `3` in your
[Helm values](../helm/appflowy-cloud/values.yaml) and apply the release with your existing overrides.
