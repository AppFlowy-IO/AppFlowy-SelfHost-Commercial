# AppFlowy Self-Hosted Commercial

This repository provides the Docker Compose configuration and deployment files needed to configure and run the **AppFlowy Self-Hosted server** on your own infrastructure.

To get started, follow our comprehensive [Step-by-Step Self-Hosting Deployment Guide](https://appflowy.com/docs).

We also provide a series of [self-hosting video tutorials on YouTube](https://www.youtube.com/playlist?list=PLqKX5matmbL6CYkAzzF0T_ecoV6JXe_Xv) covering deployment, configuration, and administration.

Check out our [release notes](#release-notes) for the latest updates, improvements, and fixes.

For how component versions are selected and proposed for deployment releases, see
[Release image updates](docs/RELEASE_IMAGES.md).

To review firewall rules for self-hosted Cloud, see [Outbound connections from AppFlowy Cloud](docs/OUTBOUND_CONNECTIONS.md).

To block email domains, approve signups or restrict signed-in access to your office or VPN,
see [Registration and sign-in rules](docs/USER_ACCESS.md).

For audit configuration, event review, and CSV export in the Admin console, see the illustrated [Audit Logging guide](docs/AUDIT.md).

For Google Drive and Google Calendar setup in Admin and account connections from web and desktop, see the illustrated [Connections guide](docs/CONNECTION.md).

To let users connect Claude, ChatGPT, Cursor, and other AI apps to their workspaces, see
[AI apps (MCP)](docs/docker-compose.md#ai-apps-mcp). The bundled `appflowy_mcp` service is served
on your AppFlowy domain at `https://your-domain/mcp`; hosted AI apps require HTTPS.

For optional server backups, set `APPFLOWY_BACKUP_PROFILE=backup` in `.env` and run
`docker compose up -d` (Compose 2.30 or newer). Once Backup is ready, open **Tools → Backup**.
See the [Backup guide](docs/BACKUP.md) and [Compose details](docs/docker-compose.md#backup).
Existing installations must retain their Compose project name, override files, and
`backup-ops/runtime/` restore selections. Upgrade Cloud, Worker, Search, GoTrue, Admin, and Backup
as a compatible set; follow the [backup upgrade procedure](docs/docker-compose.md#upgrade-with-existing-backups)
for the v0.19.2 storage migration. Swarm and Helm use their own deployment guides and activation
adapters; the [Compose Backup acceptance lane](docs/deployment-ci.md#backup-acceptance) does not
qualify those platforms.

For optional server logs in the Admin console, set `APPFLOWY_SERVER_LOGS_PROFILE=server-logs` in
`.env`; see [Server logs](docs/docker-compose.md#server-logs). To run Backup, server logs, or
both, follow [Optional services](docs/docker-compose.md#optional-services).

To browse and test your installation's business APIs in Swagger UI, see the [OpenAPI guide](docs/OPENAPI.md).

The bundled [`docker/nginx/nginx.conf`](docker/nginx/nginx.conf) serves AppFlowy Web and the APIs from
one origin and forwards every `/api` request, CORS preflights included, to Cloud, so it needs no CORS
rules. If AppFlowy Web runs on another origin behind a proxy, CDN or ingress that answers CORS
preflights itself, that edge's `Access-Control-Allow-Headers` must include `X-Request-Time` and
`X-Request-Stream-Id`, which search and @-mention requests send, and `X-AppFlowy-Media-Retry`, which
lets Web retry a file whose upload is still finishing. Otherwise the browser drops those requests.

## Deployment Options

Ordinary online activation is available by default. A signed [offline license](docs/LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access)
stops AppFlowy’s optional external requests when installed. For isolation from first boot, review
[network settings](docs/OUTBOUND_CONNECTIONS.md#choose-the-network-before-starting).

AppFlowy's production services are powered by our **commercial AppFlowy Cloud codebase**, which is actively developed and maintained by the AppFlowy team.

It supports two deployment models:

* **[AppFlowy Managed Cloud (SaaS)](https://appflowy.com/app):** AppFlowy instances hosted on AWS and fully deployed, operated, upgraded, and maintained by the AppFlowy team.
* **AppFlowy Self-Hosted:** AppFlowy services deployed on your own infrastructure, giving your organization control over its data, authentication, storage, backups, and deployment environment. It is designed for teams and enterprises that require data sovereignty, private infrastructure, or greater control over their deployment.

Both deployment models are powered by the same commercial AppFlowy Cloud codebase.

## AppFlowy Self-Hosted Free Tier

AppFlowy Self-Hosted includes a **Free Tier** for experienced IT professionals, developers, and self-hosting enthusiasts who want to evaluate and deploy AppFlowy on their own infrastructure.

You can start with the Free Tier and upgrade the same deployment to a paid self-hosted plan as your requirements grow.

The Free Tier includes:

- One User Seat (per instance)
- AppFlowy Web App access (via your hosted domain, e.g., https://appflowy.com)
- Up to 3 Guest Editors who can be added to selected pages to collaborate in real-time with granular permissions (Can View / Comment / Edit)
- Version history
- Publish Pages functionality
- Unlimited Workspaces

For detailed pricing, plan limits, and feature comparisons, see:

* [Self-Hosted Plans and Pricing](https://appflowy.com/docs/Self-hosted-Plans-and-Pricing)
* The **Admin Panel** of your self-hosted deployment
* The official [AppFlowy Pricing page](https://appflowy.com/pricing)

## Commercial License

This repository is distributed under the [AppFlowy Self-Hosted Commercial License](https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial/blob/main/SELF_HOST_LICENSE_AGREEMENT.md). Please review the license terms before deploying or redistributing the software.

Commercial self-hosting helps fund the continued development, maintenance, and security of AppFlowy and its open-source projects.

---

## Release Notes

### 🚀 v0.24.0 (Latest)

#### New Features

- **Presentations in AI chat and MCP** — With [presentation tools](docs/docker-compose.md#presentation-tools) enabled, users could create slides from selected pages, browse earlier versions, check progress and request a PowerPoint export. Shared chats used only sources everyone could read.
- **Conditional colors** — The database API and MCP supported rules to highlight whole rows or individual cells, such as overdue dates. Copies of database views kept their rules.
- **PowerPoint templates and diagrams** — AI could lay out new slides on imported template backgrounds, even without placeholders. With a vision model, it could turn images of timelines and flowcharts into editable PowerPoint shapes.
- **Mind maps from databases** — AI could group visible rows from embedded database views into branches and cite the cells behind each summary.

#### Improvements

- **Slide review** — Cloud could recalculate figures from source data and flag numbers it could not confirm.
- **Job recovery** — After a lost response, callers could retrieve a slide or mind map job by request ID without starting another job.
- **Multi-select cells** — Compatible editors could add or remove different options simultaneously without overwriting each other’s changes.
- **Sidebar recovery** — The Worker could recover missing page moves and renames from PostgreSQL after Redis lost updates. It also repaired older row pages that blocked sidebar recovery.
- **Workspace exports** — Download links expired after seven days. Each archive stored a database once across all its views. The 4 GiB content limit excluded uploaded files.
- **Export limits** — Owners could have three workspace exports pending and start 20 in 24 hours. Administrators shared a limit of 10 pending and 100 in 24 hours, including workspace copies. Each user could have five PDF jobs open.

#### Bug Fixes

- Fixed copied dashboards whose filters changed the original. Page copies kept linked views of editable databases and preserved how records opened.
- Preserved direct access to pages in private and custom spaces when guests became members.
- Fixed missing keyword results for new and restored rows. AI search indexed copied and imported pages without waiting for another edit.
- Fixed missing databases with Person properties in redacted exports. PostgreSQL restores respected the recovery timeline selected by pgBackRest.
- Prevented temporary storage failures from discarding pending edits.
- Preserved deeply nested Markdown as a code block when imports exceeded the nesting limit.

#### Security

- **Administrator MFA** — Cloud checked both the token and the active session for proof of multi-factor authentication on enrolled accounts. Other administrators kept their existing sign-in flow.
- **Presentation deletion** — Members could delete an entire deck only if they had created every version. Workspace owners retained permission to delete shared decks.

#### ⚠️ Action Required

- **Database compatibility** — Upgrade Cloud, Worker and [Backup](docs/BACKUP.md#choose-the-backup-image) before using color rules. Older services can lose rules in copies or omit affected databases from redacted exports. Upgrade all writers before relying on concurrent multi-select edits.
- **AI services** — Upgrade AI before Cloud for server-side code and equation prompts. Upgrade all Cloud replicas before enabling MCP presentation tools or using new templates. For [saved chats](docs/docker-compose.md#shared-spaces-in-saved-chats), use a model that supports tools and set the same `APPFLOWY_AI_MCP_CLIENT_SECRET` on AI and MCP.
- **Template privacy** — Template analysis and slide generation can send sample slide images, including visible text, to the configured vision model. Remove sensitive examples before uploading a template.
- **Administrator access** — Upgrade Admin, GoTrue and Cloud together. Verify that GoTrue returns enrolled factors and Cloud can read `auth.sessions.aal`. Check sign-in and token refresh for enrolled administrators and integrations that use their sessions.
- **Custom integrations** — Use V1 for full `EncodedCollab` uploads. Batch uploads skip invalid entries. The workspace Folder update endpoint still accepts V2. For new layouts on imported templates, pass `?compositeSlides=true` when assessing and generating slides.
- **Rollback** — Keep an upgraded Worker running until pending page tree repairs and search indexing jobs finish. Older Workers cannot process the new requests.

**Baseline:** [`0f9bf954148d227dae1948ae2c98f3516a91650f`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/0f9bf954148d227dae1948ae2c98f3516a91650f)

### 🚀 v0.23.4

#### New Features

- **AI presentation history** — The API let readers find earlier versions by source page and rate each version. Members could permanently delete versions they generated. Workspace owners could delete any version.
- **Conditional forms** — Public forms supported follow-up questions based on earlier checkbox and choice answers. Cloud neither required nor accepted answers to hidden questions.

#### Improvements

- **Presentation sources** — AI could use meeting transcripts. With a vision model, it could read scanned PDFs and turn chart and table images into editable PowerPoint elements when two readings agreed.
- **Slide review** — Cloud checked new automatic decks for claims that contradicted the figures. A vision model could also improve layouts. Setting `APPFLOWY_PRESENTATION_SECOND_LOOK=false` disabled these extra model calls.
- **AI meetings** — Lowered the summary minimum from 200 to 100 words across transcripts and notes. A submission ID let callers recover an accepted AssemblyAI job after a lost response.
- **Workspace backups** — Exports preserved row templates, page contents, attachments and per-view defaults. Restored templates did not start recurring jobs.
- **Online backups** — Backup streamed PostgreSQL data to reduce temporary disk use and processed fewer items at once when PostgreSQL or Redis response times rose.
- **Search** — The Worker could resume indexing as soon as it saved a pending snapshot. Row pages stayed searchable when indexing jobs finished out of order.

#### Bug Fixes

- Fixed missed row updates after reconnecting, including edits made through MCP.
- Refreshed database permissions in open sessions after page moves and prevented unrelated database restores from dropping edits.
- Fixed CSV imports with missing trailing cells and Notion imports that lost attachments with commas in their names.
- PDF exports ignored obsolete filters on deleted columns and columns whose type had changed.

#### ⚠️ Action Required

- **Database permissions** — Before migration, check `public.af_workspace_deleted`. Roles that delete workspaces need `INSERT` and `SELECT` on `workspace_id` and `deleted_at`, plus `UPDATE` on `deleted_at`. Cleanup Workers also need `DELETE`.
- **Deleted pages** — Cloud can remove inaccessible decks and mind maps 30 days after someone permanently deletes a source page. This includes pages deleted before the upgrade. To retain these files during upgrades or restores, set `APPFLOWY_PRESENTATION_DELETED_PAGE_DAYS=0` on Cloud before startup.
- **Presentations** — Finish pending jobs and upgrade all Cloud and AI replicas before resuming slide generation and exports. Older Cloud replicas cannot open new automatic decks. For long requests, set the proxy read timeout on `/api/presentation/` to `1320s`.
- **Slide API** — Assessment and generation without a template require `?compositeSlides=true`. If an edit returns `SLIDES_FROM_OLDER_VERSION`, generate a new deck. The original remains available to view and export.
- **Meeting uploads** — For direct AssemblyAI uploads up to 500 MiB, raise the proxy body limit on `/api/meeting/{workspace_id}/v2/upload-audio-file` to allow for multipart overhead. Allow 2,000 MiB of temporary disk space per Cloud process for four concurrent uploads.

**Baseline:** [`1fc7e73af21980682ac689ae4871c5afaf58b591`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/1fc7e73af21980682ac689ae4871c5afaf58b591)

### 🚀 v0.23.3

#### New Features

- **Document recovery** — When an editor opened a damaged page, Cloud could recover readable blocks in a new version and keep a backup of the original. Authorized administrators could preview, apply and verify repairs through the Admin API.
- **AI presentations** — The presentation API streamed progress and could retry individual slides that failed validation in automatically designed decks. PowerPoint exports kept charts editable and listed their sources and calculations in the speaker notes.

#### Improvements

- **Recurring database rows** — Eligible schedules continued under the workspace owner after the editor left. New rows credited AppFlowy Automation. Schedules that needed access to other databases paused until an authorized editor saved them again.
- **CSV imports** — Server-side imports preserved leading zeros in identifiers, kept mixed values as text and could resume after interruptions. With AI enabled, the configured chat model could help distinguish categories, checkboxes and numbers.
- **Slide design** — Automatic presentations used the brief to choose the slide count, fonts and colors. New decks no longer offered built-in palettes. The API limited additional instructions to 1,000 characters.
- **AI search summaries** — Summaries kept matching passages from long pages even when the full text exceeded the model’s input limit.
- **Online backups** — Backup retried reads when edits arrived out of order. An `incomplete_updates` warning flagged saved copies that could lack recent edits. Cleanup protected shared files referenced by older manifest versions.

#### Bug Fixes

- The Worker recovered stalled sidebar updates and missing row pages in older database copies when it could verify the original data.
- Fixed lost select options when two compatible editors added choices at the same time. Scheduled rows stopped reusing recording IDs for undated meeting notes.
- Fixed PDF imports that missed short captions. PDF exports honored saved database filters and rendered Chinese, Japanese and Korean text.
- Fixed incorrect public links after site renames, unwanted tabs in published databases and missing subpages when copying published documents.
- Fixed permission checks for moving and deleting shared pages. Inline comment notifications stopped reaching people who had lost access.

#### ⚠️ Action Required

- **Service order** — Start the new Workers before Cloud. Upgrade all Cloud and MCP writers before reopening documents. Repair on open can discard unsynced edits. Keep the separate Worker setting `APPFLOWY_SNAPSHOT_AUTO_REPAIR_INVALID_PARENT=false` during rollout.
- **AI services** — Upgrade all AI replicas before assigning a meeting model. Upgrade all Cloud and AI replicas before resuming slide generation and exports.
- **CSV privacy** — To keep type detection local, set `csv.ai_inference` to `false` in each server-side import request. With AI enabled, new imports can send ambiguous column headers and up to four sample values per column to the configured chat model by default.

**Baseline:** [`2b9b2f958552f21c953a348b2c33e80b923ef86b`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/2b9b2f958552f21c953a348b2c33e80b923ef86b)

### 🚀 v0.23.2

#### New Features

- **AI presentations** — Users could specify the slide count, colors and layout in the brief or let AI choose them based on the material. Imported templates kept their own styling.
- **Personal meeting preferences** — Members could sync transcript language, speaker labels, retention, automatic sharing and filing rules across supported devices. Settings stayed private to each member. A required workspace meeting database still took precedence.

#### Improvements

- **Recurring database rows** — Schedules could continue in the original database after their editor left. Those that relied on other databases paused until an authorized editor saved them again. New scheduled rows listed **AppFlowy Automation** as the creator.
- **Editable PowerPoint exports** — AI could build charts from figures in document text and tables. Charts switched to horizontal bars to fit long labels. Speaker notes preserved the full wording of shortened text and tables.
- **AI search and chat** — AI Overview kept matching passages even near the end of long pages. Shared chats could find meeting notes in configured locations that everyone in the conversation could read.
- **Row page repairs** — Operators could turn off individual repairs in Cloud and Worker, including automatic page registration and recovery of missing copies.
- **Online backups** — Backup retried reads when pages changed during capture. If it used an earlier verified copy, the [backup report](docs/BACKUP.md#download-an-export-or-report) flagged `incomplete_updates` because recent edits could be missing.

#### Bug Fixes

- Prevented delayed saves from overwriting a restored document. Clients with a stale version must reload before saving.
- Fixed missing plain-text pages in older database copies when the original page was registered late and the Worker could verify its contents and permissions.
- Fixed missing keyword results for rows whose only value was in a newly added column.
- Fixed multipart upload retries that could shrink a storage reservation before the upload finished.
- Prevented backup cleanup from deleting shared data when older manifest versions were hidden by delete markers.

#### ⚠️ Action Required

- **Before upgrading** — Let database copies finish before the new Worker starts its one-time repair. Drain the old workers that process recurring templates and presentations.
- **Large offline restores** — For database dumps over 100 GiB, check available staging space and pass a higher limit in bytes to `appflowy_backup recover --max-bytes`. For format 5, use the uncompressed size.

**Baseline:** [`6a351910acb88c495378d6ddb95e77b6762ca39a`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/6a351910acb88c495378d6ddb95e77b6762ca39a)


### 🚀 v0.23.1

#### New Features

- **Meeting notes database** — Workspace owners could choose a database for new standalone meeting notes and require all members to use it on supported clients. Members still needed write access to the database.
- **Recurring database rows** — With atomic creation enabled, editors could schedule a template to run on multiple days of the week, such as Tuesdays and Thursdays. Templates could also use `@this_page` to link each new row to itself in one-way or two-way relations.

#### Improvements

- **Keyword search** — Search continued indexing other documents when one was waiting for its first snapshot. Cached documents could load between batches of index updates.

#### Bug Fixes

- Fixed cases where conflicting title or icon edits blocked page creation. The Worker preserved later moves and renames when retrying earlier changes.
- Prevented old date and person placeholders from overwriting saved template defaults after a column changed type.
- Cloud stopped polling Microsoft Entra and downloading signing keys when [outbound connections](docs/OUTBOUND_CONNECTIONS.md) were disabled. Valid SCIM tokens still worked locally.
- Fixed a Search shutdown failure when the process reading its logs exited first.

#### ⚠️ Action Required

- **Self-hosted Free** — The Free plan no longer includes desktop or mobile access. If you use these apps, verify that your installation has a One, Team, Enterprise or legacy Seed license before upgrading.
- **Database migration** — If you use [Backup](docs/BACKUP.md#choose-the-backup-image), upgrade it first so redacted exports recognize the new schema. Apply migration `20261216044713` before starting the new Cloud replicas.
- **Meeting notes and recurring rows** — Upgrade all Cloud replicas before requiring a meeting database, scheduling multiple weekdays or using `@this_page`. Older clients ignore the meeting destination and may drop selected weekdays when saving a schedule.

**Baseline:** [`67642132f73b75401678591cff2e7ae2ec0e635c`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/67642132f73b75401678591cff2e7ae2ec0e635c)

### 🚀 v0.23.0

#### New Features

- **Recurring database rows** — Editors could schedule templates to create rows daily, weekly, monthly or yearly, even with the app closed. Schedules used the chosen time zone and required atomic creation.
- **Workspace edits in AI chat** — With tools enabled, AI chat could create and edit pages and databases, add rows or columns and move pages to Trash. Cloud checked the sender’s permissions for each change.
- **Mentions in AI chat** — Users could mention a page to ask about its contents or a person to find their assigned rows. Search checked that everyone in the chat could read each mentioned page.
- **Verified email domains (Seed or higher)** — After DNS verification, administrators could require a SAML provider, limit session duration, restrict workspace creation and sign out one user or an entire domain.
- **Directory sync (Seed or higher)** — Multiple SCIM directories could provision the same workspace. [Trusted SAML sign-in](docs/SCIM_SAML_ACCOUNT_LINKING.md) and [authorized email changes](docs/SCIM_OPERATIONS.md#change-a-sign-in-email) preserved the original account, permissions and seat.
- **Microsoft Entra provisioning** — Administrators could [monitor sync jobs](docs/ENTRA_SCIM_OPERATIONS.md). Entra could renew SCIM tokens automatically with workload identity or a separate client secret for each connection.
- **Offline licensing** — Administrators could [activate a signed license](docs/LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access) for one installation without contacting AppFlowy Billing. Paid features continued through the signed grace period. Renewal required new license text.

#### Improvements

- **Large linked databases** — Anchored views saved space by storing only changes to the database’s row order. Editors could convert eligible views without changing the order they saw.
- **Search and mentions** — Search returned one result when both a row and its page matched. Copied rows and CSV imports became searchable without further edits. Mention suggestions prioritized recent favorites and linked pages.
- **Version history** — Document snapshots ran alongside large database snapshots. Edits made during capture stayed queued for the next version.
- **AI model setup** — Connection tests detected supported response formats and let chat use models that rejected tool calls.
- **Saved AI chats** — With [MCP configured for chat](docs/docker-compose.md#shared-spaces-in-saved-chats), workspace-wide chats could list the shared spaces everyone in the conversation could access.
- **SIEM feeds (Team and Enterprise)** — Administrators could read a collector’s feed by token ID to check its scope and resume from its checkpoint without needing the token secret.

#### Bug Fixes

- Fixed premature timeouts when creating databases with many initial rows. Cloud still honored stricter PostgreSQL timeouts.
- Fixed missing row pages in nested database copies. The Worker also repaired older copies when it could verify the original content.
- Restored the ability to add tabs to standalone databases incorrectly marked as embedded.
- Prevented failed account deletions from removing or transferring the owner’s workspaces.
- Removed extra ID folders from Notion imports and preserved the text of callouts with image icons.
- Fixed a collation mismatch that prevented backups of the bundled PostgreSQL database.

#### Security

- Encrypted saved AI provider, web search and meeting transcription keys in PostgreSQL. AI writing used the signed-in user’s session to retrieve selected documents.
- Removed publisher email addresses from public page metadata. The sharing and publishing APIs reported which actions the signed-in user could take.

#### ⚠️ Action Required

- **Before upgrading** — Let database copy jobs finish before the new Worker starts its one-time repair. If you use SCIM, [pause provisioning and membership changes](docs/SCIM_OPERATIONS.md#upgrade-before-sharing-a-workspace) and drain pending syncs. Take a full backup of Cloud and GoTrue for rollback.
- **Credential conversion** — For a coordinated restart, stop all old readers before starting Cloud or AI. For a rolling upgrade, set `APPFLOWY_AI_CREDENTIAL_BACKFILL=false` on Cloud and AI and pause credential changes and imports. Once all readers are upgraded, restore `true` and restart Cloud and AI.
- **Service order** — Upgrade [Backup](docs/BACKUP.md#choose-the-backup-image) first. Run GoTrue migrations before Cloud migrations. Upgrade Worker and MCP, then [AI and Search together](docs/SEARCH_CONFIG.md#writing-with-selected-documents). Upgrade Admin last. Keep `AI_ENABLE_CHAT_MENTIONS=false` on incoming AI replicas until all AI and Search replicas support mentions.
- **SCIM and SAML** — Stop old Cloud and Worker replicas before migration. Check an existing member’s role and groups before resuming sync. Enable domain policies and account linking only after all replicas support them. Do not downgrade GoTrue while either is active.
- **Anchored views** — Confirm that all readers support anchored row order before creating or converting views. Older clients can show these views as empty.
- **Audit exports** — Use the same private bucket for Cloud and Worker. Grant Worker `s3:GetBucketVersioning` for cleanup. If versioning is enabled or suspended, also grant `s3:ListBucketVersions` and `s3:DeleteObjectVersion` for audit exports.

**Baseline:** [`a8307806ce9c78384f7a2ffb451d6002abd63482`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/a8307806ce9c78384f7a2ffb451d6002abd63482)

### 🚀 v0.22.7

#### New Features

- **Incremental recovery backups** — Online backups reused unchanged database segments and files. Each new recovery point could be restored from its own manifest and the shared repository, even after earlier points expired.
- **Backup encryption** — Administrators could encrypt recovery data before it left the host by setting `APPFLOWY_BACKUP_ENCRYPTION_KEY` on the Backup service. Portable export ZIPs still needed separate protection.
- **AI models by task** — Administrators could assign models to writing, row summaries, presentations and search summaries. Auto used a general-purpose model when no assigned model was eligible. Scanned PDFs and presentation images used the dedicated vision model first. The model configuration API could test a chat model with a sample image for the `visual_input` fallback.
- **S3 access with AWS roles** — Server services could use an EC2, ECS or EKS role when both `APPFLOWY_S3_ACCESS_KEY` and `APPFLOWY_S3_SECRET_KEY` were empty. Signed upload links expired no later than the credentials used to issue them.
- **Redis over TLS** — Cloud, Worker, Search, AI and MCP could connect to Redis with `rediss://`. Services trusted system certificates by default and accepted a custom CA bundle through `SSL_CERT_FILE`.

#### Improvements

- **Backup monitoring** — Backup retried temporary failures after 5, 30 and 120 minutes. Server Health and Prometheus reported overdue or failing backups and the time of the last completed recovery point.
- **Saved AI mind maps** — The API returned the versions of the pages, database rows and attachments used to generate a map. Clients could check whether those sources had changed even after someone restyled the map.

#### Bug Fixes

- Fixed out-of-order collaboration edits getting stuck after the missing edit arrived. Page history previews and restores also stopped including text typed after the selected version.
- Fixed duplicate pages in sidebar navigation and shared outlines, and missing database row covers when an uploaded or linked image lacked an upload type.
- Fixed SAML provider creation and listing when GoTrue omitted an optional attribute default, including for Microsoft Entra ID. Refreshing the provider list after upgrading Cloud showed configurations that GoTrue had already saved.

#### ⚠️ Action Required

- **S3 startup** — The server retired `APPFLOWY_S3_CREATE_BUCKET`. It checks the bucket at startup and tries to create it if storage cannot confirm it exists. For an existing AWS bucket, allow `s3:ListBucket` on that bucket. If you run the bundled MinIO, make sure Compose passes its existing root credentials separately before clearing the application keys.
- **Presentation model aliases** — If aliases for the same model use different execution settings, let their queued jobs finish before upgrading AI. Enable `AI_PRESENTATION_EXACT_MODEL_PINS=true` only after upgrading every AI replica. Drain jobs that use this setting before rolling back.

**Baseline:** [`af9799c264052ab9cbdf6956f24f0cf6004638bc`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/af9799c264052ab9cbdf6956f24f0cf6004638bc)

### 🚀 v0.22.6

#### Improvements

- **Database sync** — Clients could page through available rows while the Worker retried unreadable ones. Retries preserved the client’s place when the data stayed the same. Later syncs picked up repaired rows and row pages.
- **Search indexing** — Embedding jobs stopped retrying snapshots for deleted workspaces. Search suppressed repeated warnings when the same database revision blocked a keyword rebuild. A new metric showed how long the oldest blocked workspace rebuild had been waiting.

#### Bug Fixes

- Fixed database row edits getting stuck while the server checked write access. A successful retry also acknowledged the earlier edits it contained.
- Fixed sidebar recovery stalling after nested pages were added in a batch or an older server acknowledged a move to Trash. Recovery preserved newer edits to parent pages, original Trash timestamps and later restores.
- Reduced repeated checks for Person assignment notifications when a database’s field definitions were unavailable. The Worker retried the database with increasing delays before checking individual rows again.

#### ⚠️ Action Required

- **Database rebuilds** — Before enabling database generation on a v0.22.6 Worker, drain older Cloud and Worker processes that can replace database blob manifests through full rebuilds, restores or resets. During rollback, run those operations on v0.22.6 and keep a compatible Worker running for delayed retries.
- **Sidebar writes** — Start the v0.22.6 Worker’s Folder publisher before upgraded Cloud instances accept sidebar writes. Keep a compatible publisher running until queued page batches finish.
- **Backup** — The bundled v0.22.5 Backup image can report a repaired database as incomplete when its manifest retains row recovery metadata. It can also reject redacted exports of workspaces with corrected Trash timestamps. If you rely on these operations, choose a Backup image that supports v0.22.6 recovery metadata and your PostgreSQL version. [Backup image selection](docs/BACKUP.md#choose-the-backup-image)

**Baseline:** [`5d97a5d907526c870d858fde7bcd66ff0f78f89a`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/5d97a5d907526c870d858fde7bcd66ff0f78f89a)

### 🚀 v0.22.5


#### Improvements

- **Presentation generation** — The server retired mind maps as slide outlines. New and regenerated slides used the selected documents, even when started from a saved mind map. Existing map-based decks opened and exported with their saved slides.
- **Search queue memory** — Search removed indexing tasks from Redis once all required readers finished them. Bulk recovery paused when its queue reached 128 MiB by default and resumed as space became available. Optional Prometheus alerts reported high queue memory or expired work.
- **Search without an embedding model** — The server skipped embedding jobs and retries when no usable default model was configured. Keyword indexing, PDF text extraction and backlink updates continued. Setting a tested default embedding model in Admin enabled embeddings for subsequent edits.

#### Bug Fixes

- Fixed **Remove your own access** for members who inherited page access through a group or space. The page disappeared from their sidebar, and someone authorized to grant Full Access could share it with them again.
- Fixed database row-page recovery stalling when Redis counted keyword indexing tasks that had already left the queue.
- Recovered stuck Trash restores when the same user had queued a later restore or move to Trash for that page. While sidebar recovery blocked page or database creation, the API told callers to wait at least 60 seconds before retrying.
- Fixed tables, charts and images covering text in imported PowerPoint templates, and duplicate slide numbers in previews and exports. When a slide needed a standard layout to fit its content, the renderer kept the template text in speaker notes.

#### Security

- Updated the SQLite library used for Backup’s local indexes to include a write-ahead logging fix.

**Baseline:** [`315d46a3226ddc1fe2ef2fc4fd4dd6f46059f0ac`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/315d46a3226ddc1fe2ef2fc4fd4dd6f46059f0ac)

### 🚀 v0.22.4

#### New Features

- **Background PDF exports** — With `Prefer: respond-async`, API callers could queue a large document or database PDF export on an available Worker, check its status, cancel it or download the result. Small exports still returned the file directly.
- **Request diagnostics** — With the updated Docker log collector and log access enabled, administrators could use a failed request’s `X-Request-Id` to find matching service logs and share a failure summary. [Server log setup](docs/docker-compose.md#server-logs)

#### Improvements

- **Database row pages** — The Worker automatically reconnected older row pages to their databases when it could verify the relationship, even in workspaces nobody opened. Workspace exports preserved those links, and imports recovered them from older archives where possible.
- **Indexing and database sync** — Available Workers prepared documents for search and wrote changed database rows to object storage, reducing the work Cloud did while serving requests. Database rows could appear in keyword search while their relationships were still being indexed.
- **Search AI Overview** — With Search and licensed AI enabled, the server tested whether a lower reasoning effort could produce faster answers with accurate citations. Administrators could inspect the results and roll back a trial.
- **Legacy bulk uploads** — To limit memory use, the server capped collaboration uploads at 16,384 objects per batch, 50 MiB decoded per object and 256 MiB per batch both before and after decompression.

#### Bug Fixes

- Preserved navigation to nested databases in Notion row pages. Completed Notion and Confluence imports appeared in the sidebar even when folder sync was behind.
- Restored the Sites list for workspace Members and Owners and limited it to published pages they could read. Database lists also respected current view permissions and paged through large workspaces more efficiently.
- Fixed missing keyword updates when workspaces shared a view ID and prevented an older file parser from overwriting newer search content.
- Recovered queued moves to Trash after a gap in sidebar sync and preserved the sync checkpoint when retrying snapshot uploads to S3.

#### Security

- Realtime connections required active workspace membership and closed when a user was removed. Users received live document edits and cursor positions only on pages they could read. Creating a linked view required permission to edit its database and add a child at the destination.
- AI Meeting restricted new transcripts to the workspace that submitted them.
- The server delivered uploaded HTML and SVG files as sandboxed attachments and kept inline previews for common images, audio, video and PDFs.
- Updated GoTrue and Backup runtime dependencies with security fixes.

#### ⚠️ Action Required

- **Service upgrade order** — If Backup is enabled, upgrade it before or alongside Cloud, using the image for your PostgreSQL major version. Let Cloud apply its migrations, then start an updated Worker to publish folder changes before upgraded Cloud or MCP instances accept writes. On rollback, keep an updated Worker until it processes pending Trash changes, PDF jobs and row indexing retries. [Backup image selection](docs/BACKUP.md#choose-the-backup-image)
- **Import timeout** — The default lifetime for user imports dropped from 12 hours to one hour, including queue time. Starting a new import freed slots held by expired imports. For longer imports, set `APPFLOWY_WORKER_IMPORT_TASK_PROCESS_EXPIRE_HOURS` to the same whole-hour value on Cloud and Worker. Workspace copies chained to an export are exempt.
- **AI Meeting** — Reopen notes with pending pre-upgrade transcriptions within 30 days of the database migration to retrieve their results. After that window, the server rejects transcript IDs without a workspace record.
- **Proxies and caches** — Purge cached public uploads and template avatars at your CDN or reverse proxy so it serves the new download headers. For cross-origin PDF job requests, allow `Prefer` and expose `Location`, `Preference-Applied` and `Retry-After`.
- **GoTrue connection URLs** — If `GOTRUE_DATABASE_URL` uses pgx v4 options, replace `statement_cache_mode=describe` or `prefer_simple_protocol=true` with `default_query_exec_mode=cache_describe`. Remove `statement_cache_mode=prepare`, `prefer_simple_protocol=false` and `min_read_buffer_size`. If you keep `statement_cache_capacity=0` without an explicit execution mode, add `default_query_exec_mode=describe_exec`.

**Baseline:** [`ee6cf68a7eb8e3dffb04435828875daa0990d2c8`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/ee6cf68a7eb8e3dffb04435828875daa0990d2c8)

### 🚀 v0.22.1

#### New Features

- **SIEM audit feed (Team and Enterprise)** — With audit logging enabled, system administrators could grant collectors read-only access to one workspace or the whole installation. Collectors could resume from a saved checkpoint. [SIEM setup](docs/SIEM.md)
- **Database row API** — Cursor-based sync picked up edits that became visible after an earlier poll. Relation cells returned linked row IDs in pages, with optional titles for rows the caller could read.
- **Delegated database access (opt-in)** — Dashboards could exchange Microsoft Entra ID tokens to read database fields and sync, create or edit rows as the signed-in user. This required a GoTrue build configured for token exchange and matching `APPFLOWY_TOKEN_EXCHANGE_ISSUER` and `APPFLOWY_TOKEN_EXCHANGE_AUDIENCE` settings in Cloud.
- **Outbound connection controls** — Administrators could switch optional outbound connections in Admin → Environment: images from other websites in PDF exports, the disposable email domain list source, Cloud and Worker mail, and the AppFlowy Billing relay behind Admin’s license and upgrade pages. [Outbound connections](docs/OUTBOUND_CONNECTIONS.md)

#### Improvements

- **Workspace search** — Keyword search matched Russian word forms and е/ё spellings and handled typos in other non-Latin scripts. English queries such as “show my todo tasks” found open assignments in recently visited documents and grids.
- **Search indexing** — Reused embeddings for unchanged passages after edits and let other indexing work proceed while a task waited for a snapshot.
- **Optional connections off by default** — On self-hosted servers, desktop update lookups, images from other websites in PDF exports, disposable email domain list imports, the public address lookup during license binding and web search in AI chat stayed off until an administrator turned them on. The example SMTP settings of `deploy.env` no longer made Cloud, the Worker or GoTrue try the example mail relay.
- **AI switch** — **Enable AI Features** applied the same rule in Cloud, Search, the Worker and the AI service. While it was off, Admin’s embedding, vision and AssemblyAI tests contacted no provider, and AI provider and model settings stayed available. A database outage or an invalid stored value no longer switched AI on in some services.
- **PDF export** — Images uploaded to the exported workspace were read from storage and embedded whatever the remote image setting. Images that could not be decoded printed as placeholders instead of failing the export, and math blocks printed their equation source.

#### Bug Fixes

- Recovered stalled sidebar renames and favorite updates after incomplete syncs, preserving favorite order.
- Fixed row pages failing to reopen from another linked view of the same database. Page and linked-view creation retried after temporary lock conflicts.
- Protected resumed uploads from cleanup. Backup flagged missing row-page content and rejected captures when a ready attachment was missing or had the wrong size.
- Treated AI provider settings that still held `deploy.env` template text as unset, so those providers no longer appeared available. Template center edits on self-hosted servers required a system administrator.
- Finished workspace exports without their result email while mail was off, instead of retrying for days. Account deletion contacted Apple only when Apple credentials were configured.

#### ⚠️ Action Required

- **Server and Backup upgrade** — Let Cloud apply its PostgreSQL migrations before starting the updated MCP service or running Backup jobs. Match Backup to your PostgreSQL major version. Incremental captures still need staging space for a full dump. Restoring one requires format-4-capable tools, the full base and every intervening increment. [Backup image selection](docs/BACKUP.md#choose-the-backup-image)
- **SIEM recovery** — After a full restore, or a logical PostgreSQL restore that resets the feed, issue fresh collector tokens and replay retained events. Deduplicate by event ID.
- **Worker rollback** — To revert to a Worker without delayed indexing retries, stop the upgraded Workers and let in-flight jobs finish. With indexing enabled, run the upgraded server’s `promote_due.lua` once per second until `af:realtime_index_task_retries` is empty.
- **Optional outbound features** — Turn back on what you rely on: **Enable auto update** in Admin → Desktop updates, `APPFLOWY_PDF_EXPORT_REMOTE_IMAGES_ENABLED` and an `APPFLOWY_DISPOSABLE_DOMAINS_URL` source in Admin → Environment, and web search in Admin’s AI tools settings. If `.env` sets `AI_ENABLED`, use `true`, `false`, `1` or `0`; any other value now keeps AI off. [Outbound connections](docs/OUTBOUND_CONNECTIONS.md)

**Baseline:** [`bc6314249a52fa56964b742aac496aded403fe18`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/bc6314249a52fa56964b742aac496aded403fe18)

### 🚀 v0.21.10

#### Improvements

- **Snapshot storage and database sync** — Kept snapshots readable in PostgreSQL when converting them for S3 would exceed the read limit. Large database syncs read rows and their pages in smaller batches when their combined size exceeded the limit.
- **Creation diagnostics** — Cloud logs explained rejected requests, including default Grids with duplicate row IDs and documents submitted with embedded databases. They also recorded whether a row creation retry succeeded.

#### Bug Fixes

- Retried standalone row creation once after a concurrent database edit. If the server could not verify an earlier attempt, it returned a conflict that callers could retry with the same request ID.
- Kept edits in order when a document restore rolled back. Syncing a new child page after a delay also preserved the parent page’s last editor and edit time.

#### ⚠️ Action Required

- **Redacted Backup exports** — Before running identity-redacted or sanitized debug exports, upgrade Backup to a build that matches your PostgreSQL version and recognizes the snapshot offload table added in v0.21.9. Both exports omit the source installation’s pending upload jobs. [Backup image selection](docs/BACKUP.md#choose-the-backup-image)
- **Paused assignment processing** — If a Worker update fixes the cause of a paused assignment job without an edit to its row or schema, requeue the affected row or database with `af_mark_person_assignment_dirty`.

**Baseline:** [`4de0fe72e18a52489090ef230db523191297e1e2`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/4de0fe72e18a52489090ef230db523191297e1e2)

### 🚀 v0.21.9

#### New Features

- **Mention search API** — Added opt-in suggestions for a bare `@`, explanations for ranked results, and partial responses when a source was slow or unavailable.

#### Improvements

- **Mention relevance** — Used recent activity and page context to rank pages and databases, and recent interactions to rank people. Added page-title matching for one- and two-character queries. Self-hosted servers recorded recent page creation and edit activity by default.
- **Database row-page recovery** — Queued registration of eligible row pages when an authorized user opened their database. Reads that identified the row also repaired eligible pages, making them discoverable in keyword search after indexing.
- **Collaboration storage** — Kept snapshots stored in PostgreSQL readable during S3-compatible storage outages and retried pending uploads in the background, including after a service restart.

#### Bug Fixes

- Tightened access checks for files, databases, history, and sharing, and synchronized profile email with the address confirmed by the sign-in service. Updated HTTP and TLS dependencies with security fixes.
- Kept newly synced database rows from dropping out of search and preserved sidebar updates when the underlying folder structure changed.
- Localized the sign-up error for email addresses outside the allowlist.

#### ⚠️ Action Required

- **Server upgrade** — Let active Backup captures and other long-running PostgreSQL transactions finish before upgrading Cloud. Wait for Cloud to finish applying its bundled migrations before starting the updated Worker, Search, and optional MCP services.
- **Redacted Backup exports** — If you rely on identity-redacted or sanitized debug exports, wait for a Backup build that supports the new snapshot offload schema before upgrading.
- **Keyword indexing** — If Search runs with keyword search or its keyword worker disabled, set `APPFLOWY_WORKER_ROW_PAGE_BACKFILL_KEYWORD_REFRESH_ENABLED=false` in the Worker environment so row-page recovery can proceed.
- **Cross-origin proxies** — If your proxy answers CORS preflights, allow `X-Request-Time`, `X-Request-Stream-Id`, and `X-AppFlowy-Media-Retry` in its request-header allowlist.
- **Publishing integrations** — Use server administrator credentials for the installation-wide published-page list.

**Baseline:** [`07d131e173b172f9ba5129a1a66f19e39c80b614`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/07d131e173b172f9ba5129a1a66f19e39c80b614)

### 🚀 v0.21.8

#### New Features

- **AI Meeting configuration** — Added Admin APIs to configure and test AssemblyAI transcription and streaming connections without restarting Cloud. Saved settings overrode individual environment values and could be reset to their fallbacks.
- **Server log snapshots (opt-in)** — Added administrator-only previews and ZIP exports of retained Docker logs, with service, time, severity and text filters, credential masking, and coverage and truncation details.

#### Improvements

- **Directory-managed membership** — Kept SCIM membership changes under directory control, blocked local invitations and removals from bypassing that control, and preserved managed guest identities when their last page share was revoked.
- **AI model selection** — Improved Auto selection for chat, search summaries and transcription, including recovery from removed chat or summary models. Blank `DEFAULT_AI_MODEL` values selected Auto.
- **Background processing** — Limited queued database work and concurrent storage writes, scheduled busy databases more fairly, and retained accepted updates during storage retries.

#### Bug Fixes

- Fixed child-page creation under eligible incomplete database-row pages, copied sub-page links and partial MCP duplication retries; recovered additional verified legacy sidebar sync gaps.
- Corrected access checks for publishing, private attachment copies, Trash and mention suggestions, and protected shared published attachments and replacement files during cleanup.
- Prevented queued AI instructions from overwriting newer edits or clears, and reused generated images after file-publication failures.
- Fixed SCIM provisioning and retry recovery when GoTrue used an empty token audience.
- Fixed native PDF indexing failures caused by NUL characters in extracted text.

#### ⚠️ Action Required

- **Cloud, AI and Backup upgrade** — Apply the bundled database migrations and upgrade Cloud before starting the updated AI service. Stop or drain old AI instruction writers before activating upgraded AI replicas, and upgrade Backup with Cloud when enabled. Do not roll AI back to older instruction writers while new instruction updates remain queued.
- **Search summaries** — Initialize the Admin model registry if the installation relied only on environment credentials. `AI_OPENAI_API_SUMMARY_MODEL` no longer selected the runtime summary model.
- **Publishing integrations** — Require current Member or Owner membership and Full Access to every source page and dependency being published; read or edit access alone no longer authorized publication.
- **Optional server logs** — Follow the [Server logs setup guide](docs/docker-compose.md#server-logs) to deploy the collector. Upgrade all Cloud replicas before enabling access through `/api/admin/server-logs/settings`; access defaulted to off even with a configured collector.

**Baseline:** [`29a7b1086aaebba607a439fde196286b3f020cfb`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/29a7b1086aaebba607a439fde196286b3f020cfb)

### 🚀 v0.21.7

#### New Features

- **Server log diagnostics (opt-in, Docker)** — Added administrator-only APIs to preview retained service logs and download ZIP support archives, filtered by service, time, severity, or text. Results masked common credentials and reported coverage gaps and truncation.

#### Improvements

- **Database background work** — Limited queued updates and concurrent storage writes across retries, combined repeated maintenance requests, and gave busy databases fair turns to reduce resource pressure and delays for other databases.
- **AI image generation** — Reused successfully generated images when retrying downloads or storage writes, avoiding repeated generation after temporary publication failures.

#### Bug Fixes

- Fixed child-page and database creation inside eligible row pages with missing registration, and recovered additional legacy sidebar synchronization gaps while preserving client edits.
- Fixed incomplete MCP page copies, unnecessary duplicate data on retries, and copy failures caused by unsynced row templates.
- Prevented delayed AI instruction updates from overwriting newer profile edits or cleared instructions.
- Fixed SCIM provisioning with an unset GoTrue JWT audience, and preserved cleanup for automatic signup permissions across failed workspace deletions.

#### ⚠️ Action Required

- **Cloud and AI upgrade** — Apply the included database migration and upgrade Cloud before starting upgraded AI replicas. Stop or drain old AI instruction writers before activating the new replicas; do not roll AI back while versioned instruction updates remain pending.
- **Server logs (optional)** — Use compatible Cloud, Admin, and log-collector images and follow the [Server logs setup](docs/docker-compose.md#server-logs), including `APPFLOWY_SERVER_LOGS_PROFILE=server-logs`. Log access defaulted to off; enable **Allow log access** in Admin after configuring the collector. Upgrade every Cloud replica before relying on the saved access setting.
- **Failed SCIM provisioning** — Retry previously rejected User provisioning, followed by Group synchronization, after upgrading. Keep an existing unset `GOTRUE_JWT_AUD` unchanged.

**Baseline:** [`e7fe0cfc5aa4956854ad87e20e75db8cedd93fd5`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/e7fe0cfc5aa4956854ad87e20e75db8cedd93fd5)


### 🚀 v0.21.0

#### New Features

- **Managed AI app connections (One, Team, and Enterprise)** — Added live Admin API controls for MCP availability, email and domain access rules, rate limits, and policy history. Added workspace app approval policies and APIs for members to review and disconnect their connections.
- **MCP workspace authoring** — Added tools to create spaces with access settings, embed database views, edit saved filters and chart or dashboard settings, and configure form questions and sharing links.
- **SCIM and permission diagnostic exports (Seed plan or higher)** — Added an Admin API to download received directory state and its permission projection for support investigations, optionally scoped to an affected user or page. Excluded user names, email addresses, credentials, and document content.

#### Improvements

- **Mention suggestions** — Ranked matches by quality before recent activity, using recently viewed pages and recently mentioned people to order comparable matches.
- **AI answers** — Improved workspace evidence selection and passage coverage, retained table text, and preserved source citations when combining workspace retrieval with web search.
- **Background indexing** — Reused saved image and OCR text after shared caches expired, kept unrelated work moving during workspace lease contention, and paced retries for incomplete database generations and busy embedding writes.

#### Bug Fixes

- Fixed row-creation failures during transient database lock contention, deleted-field references in new views, and MCP row inserts that could discard concurrent rows or view settings.
- Recovered eligible legacy sidebar rename and move queues, retained the latest delayed synchronization requests, and bounded permission-recovery retries.
- Fixed SCIM provisioning for authentication accounts without a Cloud profile and legacy mixed-case email addresses.
- Fixed stale attachment references when republishing renamed pages and full-backup exports failing during temporary-dump cleanup.

#### ⚠️ Action Required

- **MCP setup and policy** — To use AI app connections, deploy the standalone MCP service, set a consistent public origin through `APPFLOWY_MCP_BASE_URL` on Cloud and MCP, and forward its transport, OAuth, discovery, and connection-management routes. Remote AI apps required public HTTPS. MCP defaulted to on for eligible licenses unless a saved Admin policy disabled it; use `/api/admin/mcp/policy` for changes. Environment flags no longer disabled MCP, and generic system-config writes no longer accepted MCP settings.
- **Existing MCP deployments** — Replace older MCP replicas together to avoid approval-policy incompatibilities. Before rollback to the previous approval model, approve each required client ID in every affected workspace.

**Baseline:** [`a57c982ef2ba2d2362f193e7577efb067e8bc4a3`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/a57c982ef2ba2d2362f193e7577efb067e8bc4a3)

### 🚀 v0.20.5

#### New Features

- **Progressive search API** — Added an opt-in streaming endpoint for API clients to receive keyword matches while semantic retrieval continued, followed by final ranked results. Each published snapshot rechecked read access.
- **Content indexing dashboard** — Added a dedicated Grafana dashboard for indexing queues, image and PDF processing, cache reuse, provider work, and resource pressure.

#### Improvements

- **Content indexing defaults** — Enabled native PDF text indexing and structural backlinks by default without requiring AI, while preserving existing Admin overrides. PDF OCR and AI-based graph enrichment remained opt-in.
- **Database PDF exports** — Kept wide tables readable across pages, with repeated headers and primary columns. Added A4, A3, Letter, and Legal paper options and portrait or landscape orientation to the export API. Incomplete row loading now failed the export instead of silently omitting rows.
- **Indexing efficiency** — Reduced repeated keyword-index reads for repetitive text, admitted embedding writes in queue order, and retained deferred writes for retry during database contention.
- **Recovery backups** — Excluded temporary import files, diagnostic archives, and verified expired or retired objects while retaining saved content, attachments, and history. Restores cancelled unfinished imports, which required a fresh upload to restart.

#### Bug Fixes

- Rejected attachment uploads with declared-size mismatches and prevented delayed cleanup from deleting replacement files.
- Fixed AI failures with providers that rejected temperature settings and corrected ignored imported presentation layouts.
- Filtered newer notification types from older clients' inboxes and realtime updates to prevent decoding failures.
- Stopped repeated processing of oversized assignment sources and unchanged database views with unreadable row-order data.
- Removed credentials, authentication payloads, and signed URLs from additional service logs and verbose driver diagnostics.

#### ⚠️ Action Required

- **Attachment storage upgrade** — Pause uploads, apply the database migrations, and upgrade all attachment readers and writers, including Cloud, Worker, Search, and Backup, before resuming uploads. Older binaries cannot read newly stored file generations; any rollback must also use images that support the new storage layout.

**Baseline:** [`afeba0248679d10d1c8a68f3cde4502eb8d20214`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/afeba0248679d10d1c8a68f3cde4502eb8d20214)

### 🚀 v0.20.4

#### Improvements

- **AI search summaries** — Added a 1.5-second vector-query budget when usable keyword matches were available, allowing summaries to continue from those matches if semantic retrieval was slow or failed. Added `APPFLOWY_SEARCH_SUMMARY_VECTOR_BUDGET_MS` for tuning; `0` disabled the budget.
- **Realtime sync** — Increased the default per-workspace allowance for queued and active updates from 256 to 1,024 to absorb brief reconnect bursts, and added saturation counters and capacity panels to the realtime diagnostics dashboard.

#### Bug Fixes

- Fixed Improve Writing and Spelling/Grammar replies that lost generated answers or explanations when the AI stream ended.
- Corrected AI-summary citations, including duplicate references to the same database row and its page.


**Baseline:** [`8f3948d23e1016b7e801ee05b6f81da4e2eec281`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/8f3948d23e1016b7e801ee05b6f81da4e2eec281)

### 🚀 v0.20.2

#### New Features

- **Presentation and mind-map APIs** — Added server APIs to generate, save, and version slides and mind maps from authorized workspace content, reuse unchanged results, review imported PowerPoint styles, and export editable PowerPoint files. AI generation required AI to be enabled and included in the installation license; structural maps were available without AI.
- **Image search (opt-in)** — Added keyword matching for image descriptions and recognized text in documents and database Files & media cells. Processing required AI and an enabled default vision model; existing content entered processing after its next edit.
- **Native-update policy API** — Added the `desktop_auto_update_enabled` Admin setting, enabled by default, to control automatic-update feeds per server for compatible macOS and Windows clients. Discovery validated platform-specific feeds while retaining minimum-version enforcement and manual downloads.

#### Improvements

- **Semantic indexing** — Isolated and paced pgvector writes to reduce competition with interactive database requests, skipped unchanged vectors, and added optional resumable batch ingestion for large documents.
- **Attachment search** — Reused image analysis and PDF parses within each workspace, waited for edits to settle before processing files, and extended PDF text search to database-row attachments.
- **Page history** — Made version generation and restore protection always active. `APPFLOWY_PAGE_HISTORY_ENABLE` and domain feature rules no longer disabled page history; database history remained opt-in.

#### Bug Fixes

- Fixed database-field creation failures during brief storage contention and saved complete hidden row-template content without adding template sources to visible rows.
- Fixed cases where shared navigation showed entries beneath trashed parents, corrected MCP discovery permission checks, and bounded MCP query and OAuth request work.
- Retained snapshot retries while creator admission was unavailable and prevented abandoned background tasks from being starved by other pending work.
- Fixed Search crashes or hangs on malformed documents and row lists, unnecessary service restarts after background timeouts, and missed image/PDF uploads that arrived after their page was saved.
- Removed credentials from Worker startup and GoTrue request-failure logs.

**Baseline:** [`ff94f4c3563e7252b5e08e6d980e3063129febd7`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/ff94f4c3563e7252b5e08e6d980e3063129febd7)

### 🚀 v0.20.0

#### New Features

- **Row-document recovery API** — Added an explicit, user-confirmed command to recreate a missing database-row page as an empty document so editing could resume. Existing readable content was preserved; recovery required page history and version enforcement.
- **Operational diagnostics** — Added a Grafana alert overview and expanded Search, creation, and sync dashboards to distinguish request failures, partial results, processing delays, and indexing backlogs. Added opt-in Prometheus warnings for Search availability, latency, and stalled indexing.

#### Improvements

- **Keyword search** — Reduced unnecessary matching, document loading, and ranking work while preserving permission checks, typo tolerance, and result ordering.
- **Creation and navigation** — Reduced repeated database reads in page, row, and linked-view creation, permission checks, and mention suggestions, and shortened page-duplication waits.
- **Full-sync batches** — Increased the default standard batch limit to 1,000 items and added `APPFLOWY_FULL_SYNC_BATCH_MAX_ITEMS` for operator tuning after a Cloud restart.
- **Background indexing** — Deferred new indexing work under Redis memory pressure and retained pending snapshot-indexing tasks in PostgreSQL for recovery across Worker restarts.

#### Bug Fixes

- Fixed stalled sidebar updates, automatically recovered eligible legacy Folder initialization gaps, and closed stalled realtime connections so clients could reconnect.
- Fixed row and linked-view creation in legacy databases, inconsistent Notion row-document metadata, and List property visibility.
- Preserved unknown database layout and property-type values and rejected unsupported edits without rewriting their content.
- Fixed Search rebuilds blocked by invalid database references, stale index writes during CPU contention, and incorrect exclusions in negated metadata filters.
- Enforced login revocation after password changes and recovery, including open realtime connections and MCP authorization.
- Fixed AI chat workspace checks, large chat-history proxy failures, and dropped document context in AI answers.

#### ⚠️ Action Required

- **Missing-row recovery** — Upgrade every realtime-writing server before enabling the recovery command, and keep `APPFLOWY_PAGE_HISTORY_ENABLE=true`. Require explicit user confirmation because recreation can discard unsynced content on other devices.
- **Authentication compatibility** — Sign in again or reauthorize legacy MCP connections whose credentials lack a live GoTrue session. Custom requests to `/api/meeting/summary_templates` now require bearer authentication.

**Baseline:** [`e3e0ed628f9514cbd57616db71891223eb5a400d`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/e3e0ed628f9514cbd57616db71891223eb5a400d)

### 🚀 v0.19.11

#### New Features

- **Creation API diagnostics** — Added metrics and a Grafana dashboard to identify delays in page, database, linked-view, and row creation.

#### Improvements

- **Page and database creation** — Reduced database round trips and contention in atomic creation APIs, and batched row uploads during database duplication.
- **Workspace navigation** — Reduced data loaded for Recent, Favorites, and Trash, and avoided waiting for unrelated sidebar updates when opening saved pages.
- **Realtime sync** — Reduced contention during full sync and improved permission recovery under load.

#### Bug Fixes

- Fixed incomplete synchronization metadata in stored database reads that could prevent row or linked-view creation.
- Fixed AI provider refreshes that could block shared server work or apply stale configuration.
- Strengthened deleted-account checks when the deletion cache was unavailable or contained invalid data.
- Limited Search retry batches to reduce Redis stalls and bounded retries for missing database content.

**Baseline:** [`c0bb51bc5038ca87b83a9d6ffb95e6fdeb847d6f`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/c0bb51bc5038ca87b83a9d6ffb95e6fdeb847d6f)

### 🚀 v0.19.9

#### New Features

- **Search activity APIs** — Added process-level visibility into active indexing and embedding work, workspace maintenance, and deferred recovery through the Admin Search overview API.
- **Search and database health monitoring** — Added Grafana dashboards and metrics for search latency, indexing progress, database generation, isolated corrupt rows, and download readiness.

#### Improvements

- **Realtime sync** — Reduced repeated permission and restore checks, retained verified caches during permission renewal, and shared concurrent database loads to reduce contention during busy periods.
- **Search indexing** — Improved keyword batching on servers with limited CPU capacity, isolated workspace rebuild failures, and preserved queued indexing work during temporary dependency failures.

#### Bug Fixes

- Fixed linked-database creation that could remain stuck after Notion imports with inconsistent embedded/sidebar metadata.
- Fixed malformed database row lists disrupting snapshot processing and restore notifications missed during permission recovery or reconnects.
- Fixed cases where slightly oversized creation uploads produced proxy errors instead of HTTP 413 responses.

**Baseline:** [`9d8008d4a02d1ed2f9f3819ceb2c82993562390d`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/9d8008d4a02d1ed2f9f3819ceb2c82993562390d)

### 🚀 v0.19.8

#### New Features

- **Desktop update policy APIs** — Added server APIs to discover platform-specific desktop installers and configure the minimum desktop version advertised to clients without restarting Cloud.

#### Improvements

- **Permission recovery** — Reduced PostgreSQL work after restarts and cache misses by reusing validated Redis permission snapshots, sharing concurrent loads, and combining recovery queries.
- **Permission updates** — Preserved unchanged cached workspace structure during page, group, and access changes, reducing unnecessary reloads while refreshing affected permissions.


**Baseline:** [`4b077abb51134cf53d0a8d080c921397ea5faa10`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/4b077abb51134cf53d0a8d080c921397ea5faa10)

### 🚀 v0.19.7

#### New Features

- **Atomic creation APIs** — Added server APIs that saved new pages, spaces, databases, linked views, and rows together with their required content and references. Compatible clients and integrations could retry interrupted requests without creating duplicate or partially saved objects.
- **PostgreSQL 17 and 18 backups** — Added Backup runtime support for online recovery and redacted exports on PostgreSQL 17 and 18, including preservation of database locale settings.

#### Improvements

- **Realtime database sync** — Added restore identifiers to database and row WebSocket replies so compatible clients could use realtime updates while checking that received data belonged to the expected database restore.
- **Permission checks** — Reduced repeated database work during concurrent synchronization and reconnects by batching restore checks and sharing short-lived permission-change observations across server replicas.

#### Bug Fixes

- Fixed stale sidebar responses after missed cache invalidation and unnecessary navigation delays while background updates caught up.
- Fixed database page loads that silently omitted rows after temporary read failures, and page-opening races during row creation.
- Fixed stale client requests after full-server restores for clients that supplied the restore identifier.


**Baseline:** [`6cebfb21c7b4161f2057766c7bf9308d8902173e`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/6cebfb21c7b4161f2057766c7bf9308d8902173e)

### 🚀 v0.19.6

#### New Features

- **Search monitoring and queue controls** — Added Admin APIs across all license tiers to inspect Search availability, indexing state, storage, queue activity, and recovery progress. Administrators could preview and remove selected queued work in bounded batches; discarded updates could leave results stale until the affected workspaces were rebuilt.
- **Interactive API documentation** — Added a built-in Swagger console at `/api/docs` to explore business APIs and send requests using a user access token, plus a downloadable OpenAPI specification at `/api/docs/openapi.json`. Documentation assets were bundled with Cloud and required no separate deployment.
- **SCIM monitoring and recovery (Seed plan or higher)** — Added Admin APIs to inspect group synchronization, identify membership mismatches and users waiting for seats, and retry received group changes.
- **Managed SCIM profiles and roles (opt-in, Seed plan or higher)** — Added support for structured names and employee attributes, optional synchronization of workspace display names, and explicit Member or Guest roles through the AppFlowy SCIM extension.

#### Improvements

- **Search recovery** — Automatically paused new indexing work after sustained Search health failures, retained queued work, and resumed indexing with catch-up for changes made during the pause. Page and Quick Note writes continued while indexing was paused.
- **SCIM provisioning** — Queued activations blocked by seat limits without granting workspace access, then retried them automatically after an updated license was installed or seats became available.
- **Snapshot processing** — Reduced repeated writes of unchanged recovery checkpoints.

#### Bug Fixes

- Fixed navigation for page-only invitations to Custom spaces, and MCP OAuth access and refresh checks after workspace removal or Guest downgrades.
- Fixed permission-denied errors when opening eligible legacy row documents created separately from their database rows, while preserving database access checks.
- Fixed loss of quarantined sync recovery data and retry history after Redis expiry or replacement by retaining them in PostgreSQL.
- Fixed Admin database scans that could stall on large workspaces by limiting work per request, preserving completed progress between pages, and reporting row timeouts explicitly.

#### ⚠️ Action Required

- **SCIM configuration and rollback** — Pause provisioning while Cloud replicas run different versions. Enable `sync_profile_names` and `allow_scim_roles` per connection through the Admin API when needed; both defaulted to off. Before rollback, drain or cancel all waiting activations, disable both policies, and let queued role updates finish. Older builds could not round-trip the new profile attributes.
- **Custom reverse proxies** — If API routes are restricted, forward `/api/docs` and its subpaths to Cloud for the new console, and `/api/error-messages` for the error catalog. The bundled Nginx configuration already supported these routes.

**Baseline:** [`00887d7d06218a36913b259ad3e40d395a448216`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/00887d7d06218a36913b259ad3e40d395a448216)

### 🚀 v0.19.5

#### Bug Fixes

- Fixed missed sidebar updates for connected viewers and stale database row synchronization after deletions and restores.
- Fixed document import retries that could discard pages and attachments already saved before a temporary conflict.
- Fixed stale attachment access checks after unpublishing.


**Baseline:** [`d55254037786da52456dfab1ccbf931e8e3a9772`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/d55254037786da52456dfab1ccbf931e8e3a9772)

### 🚀 v0.19.2

#### New Features

- **Legacy Word imports** — Added server support for importing `.doc` files into editable pages, including Word 97–2003 documents and HTML/MHTML exports with supported formatting, tables, and embedded images.
- **Email-domain blocking (opt-in)** — Added Admin APIs to manage a registration email-domain blocklist and switch enforcement on or off independently of signup approval.

#### Improvements

- **Large imports** — Improved handling of database contention with smaller writes for imported content and attachments, plus retries for temporary lock conflicts.

#### Bug Fixes

- Fixed realtime sync stalls after permission changes and reconnects, including recovery from temporary backend failures.
- Fixed DOCX imports that lost inherited bold formatting or embedded images.
- Fixed MCP database-row deletions that left stored rows and connected views inconsistent after interrupted updates.

#### ⚠️ Action Required

- **Service rollout** — Drain application traffic and stop existing writers before the storage migration. Let updated Cloud finish migrations, then start matching self-hosted Worker, Search, and optional MCP builds before resuming traffic. Use the updated GoTrue image for the startup-permission fix.
- **Migration tooling and rollback** — Use Cloud's updated startup migration runner, or `appflowy-migrate` for custom migration jobs. Preserve existing migration records and checksums. Rollback builds must support the updated migration runner and storage protocol.
- **Email-domain blocking** — If blocking is required, set `email_domain_blocking_enabled=true` through the Admin system-configuration API. Existing domain lists were preserved, but enforcement defaulted to off and list downloads became explicit Admin actions.

**Baseline:** [`36aaa3ca0a26043f8c26222f28713083ba072a13`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/36aaa3ca0a26043f8c26222f28713083ba072a13)

### 🚀 v0.19.0

#### New Features

- **PDF and Word imports (Desktop)** — Added imports of PDF and DOCX files into editable pages in workspaces connected to a server, with batch progress and warnings for unsupported content.
- **Database version history (Desktop, opt-in)** — Added previews and restoration of saved database versions, with a recovery checkpoint before restoring.
- **Formulas and rollups (Desktop)** — Added formulas that read properties from related rows, rollups of formula results, and counts or percentages matching multiple selected options.
- **MCP database tools** — Added creation of Timeline and Form views and creation or editing of Formula properties. Formula results remained calculated by clients.

#### Improvements

- **Formula editing (Desktop)** — Opened the editor below the selected cell, added property-reference chips, and improved editing and copying of long formulas.
- **Timeline views (Desktop)** — Added resizable table columns with saved widths and improved settings layouts.
- **Import controls** — Added runtime configuration of document and ZIP upload limits through the Admin API. Enforced a shared limit of three ongoing imports per user across workspaces; `MAXIMUM_IMPORT_PENDING_TASK` no longer changed that limit.

#### Bug Fixes

- Fixed database restores so sidebar entries, relations, row metadata, and published-page cleanup followed the restored state, and connected clients recovered from stale updates.
- Fixed Desktop linked-database recovery, tab refreshes, and spurious missing-database errors when switching workspaces; corrected self-hosted feature availability and cloud upgrade prompts.
- Fixed interrupted import delivery and cleanup so retries recovered unfinished work without creating duplicate document pages.

#### ⚠️ Action Required

- **Service rollout** — Let Cloud's migrations finish before starting updated Worker, Search, and optional MCP services. Use matching self-hosted builds throughout, resume import traffic only after the updated Worker is running, and update the Desktop companion client separately.
- **Database history** — To enable the Desktop feature, set `APPFLOWY_DATABASE_HISTORY_ENABLED=true` on Cloud and restart it after rollout. Keep page-history generation and database blob storage enabled, and use Desktop `0.14.6` or newer. The old `APPFLOWY_DATABASE_HISTORY_RESTORE_PERMISSION_FENCE_READY` flag was removed.
- **Import storage permissions** — Ensure Cloud's S3 credentials can list and abort multipart uploads so interrupted imports can be cleaned up.

**Baseline:** [`3066747196d8e39a1b9fe1b2b9eff3f697be3707`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/3066747196d8e39a1b9fe1b2b9eff3f697be3707)

**Desktop Baseline:** [`781e514d5e6b75e8a9d5b69e8fb685bbaa728ae1`](https://github.com/AppFlowy-IO/AppFlowy-Premium/commit/781e514d5e6b75e8a9d5b69e8fb685bbaa728ae1)

### 🚀 v0.18.10

#### Bug Fixes

- Fixed integration authorization in AppFlowy Web so connection popups returned results to the browser and avoided unwanted desktop launches.

#### ⚠️ Action Required

- **Web connections** — When using Connections in AppFlowy Web, deploy Cloud alongside a Web build that supports the browser OAuth callback.

**Baseline:** [`ac05c6f4988e8b76c1b003b35076e9564d25841d`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/ac05c6f4988e8b76c1b003b35076e9564d25841d)

### 🚀 v0.18.9

#### New Features

- **Database history previews and recovery** — Added APIs to preview saved database views and rows without changing live data, and to require a recovery checkpoint before restoring so the previous database state could be recovered.
- **Formula fields** — Added server support for Formula properties, preserving expressions and display settings for calculation in compatible clients.
- **Confluence CSV imports** — Added single-space CSV ZIP imports with page hierarchy and attachments, preserved source metadata and comments as document content, and reported omitted or unsupported content.

#### Improvements

- **Timeline views** — Expanded saved settings for dependencies, separate start and end dates, progress, and weekend-aware scheduling, and included embedded Timeline content in PDF exports.

#### Bug Fixes

- Fixed database duplication so self-relations, saved relation filters, and Timeline dependencies referenced the copied rows correctly.
- Fixed inconsistent initialization of new row documents that could cause content loss when client and server initialized the same document independently.

#### ⚠️ Action Required

- **Service rollout** — Upgrade Cloud and Worker together, and let Cloud's database migrations finish before deploying clients that use the new history preview and recovery APIs.
- **Row-document sync** — Deploy desktop/mobile clients containing the matching document-initialization fix alongside the server. This prevented new conflicting histories; it did not repair previously damaged documents.

**Baseline:** [`fa6a37bee7bb1e5380e51cdceb909da17022c95e`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/fa6a37bee7bb1e5380e51cdceb909da17022c95e)

### 🚀 v0.18.8

#### New Features

- **Confluence imports** — Added Confluence HTML ZIP imports into new or existing workspaces, with page hierarchy, attachments, internal links, and editable tables.
- **Admin audit APIs** — Added audit search and CSV export across workspaces, plus coverage for space, group, sharing, and directory permission changes when auditing was enabled.


#### Bug Fixes

- Fixed legacy row-document access for users with read-only permissions and enforced page and space restrictions on Notion import destinations.
- Fixed stale snapshots and incomplete template copies, preserved pending updates through temporary storage failures, and reduced excessive retries in sync recovery and search indexing.

**Baseline:** [`61160e37c6c790baff826183837b392cbcb7875c`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/61160e37c6c790baff826183837b392cbcb7875c)

### 🚀 v0.18.6

#### New Features

- **Saved publishing preferences** — Added an API to manage comment and duplication settings while pages were unpublished, preserving each page's choices across republishing and public URL reuse.

#### Improvements

- **Publishing diagnostics** — Added failure-stage, page, and asset details to server logs to help operators diagnose publishing errors.

#### Bug Fixes

- Fixed publishing failures caused by missing document child blocks or file metadata; missing files no longer blocked the rest of a page from publishing.
- Fixed database publishing failures from repeated file references and preserved references to existing public files during republishing.

#### ⚠️ Action Required

- **Publishing settings clients** — If deploying clients that use the new publishing settings API, upgrade Cloud and let its database migrations finish first.

**Baseline:** [`0314742175473683ab18d5b86147108d0a007fad`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/0314742175473683ab18d5b86147108d0a007fad)

### 🚀 v0.18.5

#### New Features

- **Database forms** — Added form views with public sharing, anonymous submissions, and file uploads, with responses automatically saved as database rows.
- **Legacy database upgrades** — Added an upgrade API that organized eligible legacy database views under a tab container while preserving database and view identities and existing content.

#### Improvements

- **Search** — Preserved document headings, table context, and database field names in semantic indexing, bounded retained indexing memory, and improved queue backlog draining.
- **Automatic row repair** — Enabled paced, resumable repair of verified missing database-row parent records so members regained access to affected row documents.
- **Web compatibility** — Added an independent minimum Web client version through `APPFLOWY_MIN_WEB_CLIENT_VERSION`, defaulting to `0.17.1`, and exposed it alongside the server version.

#### Bug Fixes

- Fixed page-permission precedence and inconsistent sharing details, and prevented access increases through self-revocation.
- Fixed account deletion and member removal involving owned private spaces, and authentication responses with missing identity sign-in timestamps.
- Fixed recoverable Folder stalls, stale mutation replay, and missing or misordered sidebar updates.

#### ⚠️ Action Required

- **Service rollout** — Upgrade Cloud, Worker, and Search together, allowing Cloud's migrations to finish before starting the updated Worker and Search. Custom `APPFLOWY_WORKER_DATABASE_MAX_CONNECTIONS` settings must allow at least three connections.

**Baseline:** [`e01e7f2a96c6f7acc3b19d0c3a2687fb18cdaadb`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/e01e7f2a96c6f7acc3b19d0c3a2687fb18cdaadb)

### 🚀 v0.18.3

#### Improvements

- **Permission caching** — Isolated access-detail group projections from realtime authorization and added a rollout-gated per-object Folder inventory, reducing broad cache invalidation without weakening access checks.
- **Restore capacity** — Added auto-sized memory and disk staging profiles that bounded restore memory, row, object, and temporary-storage use to the Cloud container's configured limits.
- **Search summaries** — Separated long AI-summary requests from ordinary interactive search timeouts so provider timeouts could return a structured response instead of an empty HTTP timeout.

#### Bug Fixes

- Fixed CSV imports so inferred field types were preserved, a later Rich Text column could become the title, and typed-only CSVs received a populated title without changing the source columns.
- Fixed commercial seat enforcement so creating or joining another workspace did not double-count an existing person, while genuine distinct-user increases still respected the license limit after legacy overages or downgrades.
- Fixed collaboration recovery by containing exact pending-gap resend loops, guaranteeing manifest repair after quarantine, repairing drained Folder projection wedges on Worker cold start, and backing off failed database-blob reconciliation.
- Fixed legacy row-document access so pages created before provenance tracking safely inherited their parent database permission on first open without a migration.

**Baseline:** [`7cc1303f1254e1001de7d85e9c46132f64bd1b65`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/7cc1303f1254e1001de7d85e9c46132f64bd1b65)

### 🚀 v0.18.0

#### New Features

- **Structured space permissions** — Added Public, Private, and Custom spaces with owner, member, and everyone-else access levels, access requests, safe visibility transitions, and controls for invitations, sidebar editing, guests, public links, and exports.
- **Workspace groups** — Added manual group management and group-based access to spaces and individual pages; SCIM groups were projected into the same permission model.
- **Admin recovery and diagnostics** — Added restoration of permanently deleted document and database views when their underlying collabs survived, plus secure download of database blobs selected through the database inspector.
- **Database attribution** — Added read-only Created by and Last edited by fields and a row-by-ID update API that maintained editor attribution.

#### Bug Fixes

- Fixed workspace imports, exports, and CSV completion so recoverable content and row ordering were preserved instead of failing or reporting completion too early.
- Fixed published database duplication and unpublishing across multi-view databases, relation dependencies, legacy relation identifiers, and incomplete database payloads.
- Fixed realtime recovery issues involving Redis awareness reconnects, dependent updates, orphaned views, Folder create retries, and database-row template uploads.
- Fixed space ownership and guest and group visibility edge cases, inline-comment anchoring and cross-device notifications, and renewed-license rebind consistency.
- Fixed a SQL injection vulnerability in the Quick Note API endpoint.

**Baseline:** [`d07810bafe7cc24925d0d20eda2028919fbfd517`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Preminum/commit/d07810bafe7cc24925d0d20eda2028919fbfd517)

### 🚀 v0.17.4

#### Highlights

- **Collaboration & sync** — Improved realtime diagnostics, queue performance, replay recovery, and full-state synchronization.
- **Data integrity** — Strengthened snapshots, database row recovery, private folder repair, and transient-write handling.
- **Administration** — Added client diagnostic log upload and download, collab snapshot previews, and cloud invite and license management.
- **Publishing & templates** — Unpublished trashed page trees automatically and fixed legacy, large-ID, and nested template publishing.
- **Additional fixes** — Improved permissions, authentication rate-limit handling, workspace exports, folder-only chat attachments, and self-hosted Ollama Qwen documentation.

**Baseline:** [`359e02ed78e825908e912376f586b4abebe7b4bb`](https://github.com/AppFlowy-IO/AppFlowy-Cloud-Premium/commit/359e02ed78e825908e912376f586b4abebe7b4bb)

### 🚀 v0.17.3

#### Enterprise Identity

- **SCIM 2.0 directory sync** — Provision and deprovision users and Groups from Microsoft Entra ID, Okta, Authentik, and other compatible identity providers. Directory Groups can be mapped to AppFlowy workspace roles.
- **LDAP login** — Authenticate against configured LDAP directories and, when automatic provisioning is enabled, add users to their workspace on first login.
- **Enterprise identity administration** — Configure LDAP, SCIM, and custom OIDC connections through AppFlowy Admin.

These enterprise-authentication features require the Seed plan or higher. SCIM handles directory provisioning only; users continue to sign in through LDAP, SAML, or OIDC.

#### Required Companion Versions

Use these component versions with the v0.17.3 enterprise identity features:

| Component | Version | Purpose |
| --- | --- | --- |
| Admin Frontend | `0.16.5` | Configure LDAP, SCIM, and custom OIDC connections |
| AppFlowy | `0.17.1` | Desktop LDAP and custom OIDC sign-in |
| AppFlowy Web | `0.16.5` | Web LDAP and custom OIDC sign-in |

#### ⚠️ Action Required: Expose SCIM Through Nginx

SCIM is served at `/scim/v2/*`. The standard self-host deployment bind-mounts this repository's [`docker/nginx/nginx.conf`](docker/nginx/nginx.conf) into the Nginx container, so upgrading only the `appflowy_cloud` image does not update its routes.

In a copied or customized Nginx configuration, add this sibling location alongside the `location /` frontend catch-all:

```nginx
location /scim {
    # The bundled Nginx terminates TLS itself. Never redirect a bearer request
    # after its credential has already crossed plaintext.
    if ($scheme != https) {
        return 403;
    }

    # SCIM filters can contain email addresses and external IDs.
    access_log off;
    error_log /dev/null;
    # No trailing slash or rewrite: preserve /scim/v2/* for AppFlowy Cloud.
    proxy_pass $appflowy_cloud_backend;
}
```

LDAP also needs a trusted client address for per-IP rate limiting. In the existing `location /api`, add this directive, replacing any existing `X-Forwarded-For` directive rather than adding a duplicate:

```nginx
proxy_set_header X-Forwarded-For $remote_addr;
```

For rollout:

1. Upgrade `appflowy_cloud` and wait for its migrations and health checks to complete.
2. Reload or recreate Nginx with the SCIM route.
3. In Admin Frontend `0.16.5`, create the SCIM connection and copy the bearer token when it is returned. Configure the identity provider to use `https://<host>/scim/v2`. AppFlowy stores only the token hash, and the token must be rotated before its 90-day expiry.

The bundled Nginx listens on `443 ssl`, which is why the block above checks `$scheme`. Replace its development certificate with a valid certificate trusted by the identity provider. If a trusted load balancer terminates TLS before Nginx, enforce HTTPS at that outer edge and configure Nginx's trusted real-client-IP boundary explicitly instead of copying the guard unchanged. Do not redirect SCIM bearer-token requests from HTTP to HTTPS.

No additional Docker Compose service, port, SCIM environment variable, CORS rule, or proprietary header is required. Nginx forwards the standard `Authorization` header by default. If another edge applies browser login or external authentication, exempt `/scim` so it does not consume that header; do not cache SCIM responses or automatically retry non-idempotent `POST` or `PATCH` requests. For new and existing installations, ensure these directives are present in the local bind-mounted configuration.

### 🚀 v0.17.2

#### Workspace Import & Export

- Hardened workspace imports to improve data integrity.
- Made degraded workspace exports tolerate inactive collabs.

#### Collaboration & Sync

- Upgraded RocksDB to prevent file descriptor leaks.
- Improved sync speed and performance, especially under heavy workloads.

#### Repair & Migration

- Fixed retained Folder tail recovery when the frontier is missing.
- Improved the Folder frontier migration so it converges on stalled backlogs.

#### Permissions

- Shared active-identity evidence across sessions during the SLO window.


### 🚀 v0.17.1

#### AppFlowy Server

- **Workspace export** — Fixed failures for large workspaces, stalled tasks, and workspaces with missing or inconsistent data, while preserving all readable content.
- **Database blob diff API** — Added opt-in paginated responses with bounded page sizes and resumable continuation cursors for `POST /api/workspace/{workspace_id}/database/{database_id}/blob/diff`, while preserving compatibility with existing clients.
- **Search indexing** — Made workspace index repair bounded and progressive so one problematic document cannot stall indexing for the rest of the workspace.
- **Client compatibility** — Added `APPFLOWY_MIN_CLIENT_VERSION` so operators can configure the minimum supported client version.

### 🚀 v0.17.0


#### Highlights

- **More reliable realtime collaboration** — Stronger sync and reconnection handling keeps documents in sync, recovers cleanly after interruptions, and monitors for stalls.
- **More durable snapshots and version history** — Improved snapshot recovery and gating so saved versions and history stay dependable.
- **Stronger permissions** — Explicit per-page permissions for workspace members, with revocations now taking effect immediately.
- **Better database integrity** — More consistent row identity and safer handling of concurrent edits.
- **Faster, leaner search and AI** — Lower CPU and memory usage in search and AI indexing, with better prioritization and grounding.

#### Collaboration & Sync

- Improved WebSocket reconnection and recovery after interruptions.
- More reliable convergence so everyone sees the same, correct document state.
- Fixed syncing of restored versions.
- Improved handling of missing or out-of-order updates, including quarantine of problematic gaps.

#### Permissions

- Added explicit page-level permissions for workspace members.
- Permission revocations now take effect immediately.
- Fixed cases where stale permissions could linger.
- Editors can now resolve comments.
- Isolated notifications per user so people only see what is meant for them.

#### Snapshots & Version History

- Improved snapshot recovery and worker reliability.
- Version history now relies on durable snapshots.

#### Database

- More consistent database row identity for reliable parent/child relationships.
- Safer database migrations.
- Support for concurrent workspace updates.
- Improved row-permission performance.
- Reduced memory usage when comparing large database entries.

#### Search & AI

- Lower CPU usage and better backpressure handling in search.
- Smarter query prioritization.
- Provider-aware AI indexing with support for dynamic embedding dimensions.

#### Improvements & Fixes

- Improved mention notifications.
- Isolated the recent-pages cache to prevent cross-contamination.

#### Upgrade & Rollout Notes

- This release includes database identity migrations.
- Deploy AppFlowy Cloud and AppFlowy Worker together.
- Deploy AppFlowy Cloud before AppFlowy AI and Admin Frontend.
- Changing embedding models or dimensions requires re-embedding existing content.

### 🚀 v0.15.0

#### New Features

- **Signup whitelist** — Admins can control who is allowed to register by managing domain and email allowlists from the admin dashboard. Signup whitelisting can be toggled on or off at any time without redeployment.
- **System-wide AI toggle** — A single admin setting now disables all AI functionality across the platform. When turned off, all AI features become unavailable instantly across every service.
- **Guest-invite admin approval** — Workspace owners can now queue guest invitations that require admin approval before the invite email is sent. Admins receive email notifications for new pending requests and can review, approve, or reject invites from the admin dashboard. Clients can distinguish between invites waiting on admin approval and those waiting on the invitee to accept.

---

#### Signup Whitelist

Admins can restrict new user registrations by enabling the signup whitelist in the admin dashboard. When enabled, only users whose email matches the configured allowlist (by domain or individual address) can sign up.

By default, the signup whitelist is **disabled**, so anyone can register.
![Signup whitelist toggle](asset/signup_control_toggle.png)

**To enable it:**

1. Set the environment variable `GOTRUE_DISABLE_SIGNUP=false`. The signup whitelist only takes effect when signups are enabled at the GoTrue level — if `GOTRUE_DISABLE_SIGNUP=true`, all signups are blocked regardless of the whitelist.
2. In the admin dashboard, toggle on **Enable Signup Whitelist**.
3. Add allowed email domains (e.g., `@yourcompany.com`) or specific email addresses.

![Configure allowed domains and emails](asset/enable_signup_control.png)

---

#### Guest-Invite Admin Approval

From the admin frontend, navigate to **Users → Guest Invite** to view pending guest invitations. You can approve or reject each request; approved invites trigger the invitation email automatically.

To require admin approval for all guest invites, toggle on **Require admin approval for guest invites**. This setting is **off** by default.

**Example — admin approval disabled:**

A workspace owner invites `user_a@appflowy.io`. The guest receives the invitation email immediately and can accept it without admin intervention.

![Admin view — approval disabled](asset/admin_approve_guest.png)
![Invitee view — user_a](asset/user_a.png)

**Example — admin approval enabled:**

A workspace owner invites `user_b@appflowy.io`. The invitation is marked **Pending Admin Approval**. Once an admin approves it, the guest receives the invitation email and can accept it to access the workspace.

![Admin view — approval enabled](asset/admin_approve_guest_on.png)
![Invitee view — user_b](asset/user_b.png)

---

#### ⚠️ Action Required: Upgrade Services

This release requires upgrading the following services to `0.15.0`:

- `appflowy-cloud`
- `gotrue`
- `admin-frontend`

### 🚀 v0.14.17

#### New Features

- Added server-side database row duplication, including row document cloning
- Improved published database pages so sibling database views are surfaced more consistently in published outlines and page metadata

#### Bug Fixes

- Fixed unpublished collabs to return `RecordNotFound` instead of stale publish metadata
- Fixed PDF export title and spacing issues
- Fixed relation rendering in PDF export to use relation titles instead of raw UUIDs
- Fixed hidden database fields appearing in PDF exports
- Fixed duplicate-row metadata so failed row-document duplication does not leave dangling document references

**Platform Compatibility**

- Replaced `aws-lc-rs` with `ring` to prevent `SIGILL` crashes on ARM64 Raspberry Pi deployments

### 🚀 v0.13.8

#### Bug Fixes

- Fix Notion import issues: handle inaccessible databases/documents, restore missing database row pages, and abort import gracefully when the zip file is corrupted
- Fix miscellaneous application logic bugs

#### Optimizations

- Optimize Redis connection handling for different usage scenarios

---

### 🚀 v0.13.4

#### Optimizations

- Optimize Redis connection
- Fix missing access to pages after importing a Notion zip file

---

### 🚀 v0.13.2

#### Optimizations

**AppFlowy Search**

- Support cancellable search requests
- Pipeline search requests with automatic cancellation of in-flight previous requests

**AppFlowy Worker**

- Fix Notion import bug: corrected embedded database view links and mention database links
- Fix additional Notion import bugs

---

### 🚀 v0.13.0

#### New Features

**AppFlowy Search**

A new dedicated search service (`appflowy_search`) is now available, enabling both keyword and semantic (vector) search across your documents. It runs as a standalone service on port 4002.

**Setup:**
- Pull the latest [`docker-compose.yml`](docker-compose.yml) from this repository, as it has been updated to include this service
- `APPFLOWY_SEARCH_SERVICE_URL` defaults to `http://appflowy_search:4002` and works out of the box. You only need to set it if you have a custom deployment configuration

**AppFlowy AI**

AI chat now leverages the search service for context retrieval, delivering more relevant and accurate responses by drawing from your workspace content.

**Admin Frontend**

A new **AI** tab has been added to the admin panel, allowing you to configure AI models and switch providers on the fly — no redeployment required.

![](./asset/admin_ai_config.png)

---

#### ⚠️ Action Required: Nginx Configuration Update

If you are using a **custom Nginx configuration**, you need to add the following location block:

```nginx
location /ai/ {
    proxy_pass $appflowy_cloud_backend;
    proxy_set_header X-Request-Id $request_id;
    proxy_set_header Host $http_host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

> **Note:** If you are using this repository's default [`docker/nginx/nginx.conf`](docker/nginx/nginx.conf), this change is already included — no action needed.

### 🚀 v0.10.1

#### Features

- Added AI Meeting feature for intelligent meeting assistance
  - **Requires:** Set the `ASSEMBLYAI_API_KEY` environment variable. [Get your API key here](https://www.assemblyai.com/docs/faq/how-to-get-your-api-key)
- Enhanced Web API with improved database creation capabilities

#### Improvements

- Improved performance by caching user and member profiles in Redis

### 🚀 v0.9.159

#### Improvements

- Optimized the Publish Page for faster loading and smoother performance
- Made file and image URLs private across the app, with access allowed only on the Publish Page

#### Bug Fixes

- Fixed an issue in the join-by-invite-code flow where an already-seated Member/Owner was incorrectly counted again. The system now properly avoids consuming an extra seat

#### Other Changes

- Deprecated the ws v1 API endpoint in preparation for future cleanup and migration
