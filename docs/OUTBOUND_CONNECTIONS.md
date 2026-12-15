# Outbound connections from AppFlowy Cloud

[Documentation](README.md)

**Online activation works by default.** Billing signs `outbound_off=true` only when staff issue a license for an offline installation. [Install that license from text](LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access) to stop Billing and automatic external requests. If you enable MCP, [connecting an AI app](#mcp-client-metadata) can still contact its publisher. The signed restriction applies even when the deployment setting `APPFLOWY_OUTBOUND_OFF` is unset or `false`.

This guide describes the deployment files in this branch and requires compatible self-hosted images. Check the Cloud, Worker, Search, AI, MCP and Admin versions before upgrading. Upgrade Cloud and the other server images before Admin. The new Admin needs `/api/admin/license/network` to allow online setup and SAML metadata tests. Older images may ignore the setting or lack the local installation page. The deployment network still restricts containers independently of their version. See [releases before 0.22.1](#releases-before-0221) for older defaults.

## Choose the network before starting

The deployment switch defaults to `false`. It lets you block outbound traffic **before** installing a license, including on a fresh server or during a restore. With the default setting, opening **Upgrade Plan** can contact Billing before you install the offline license. Changing the license does not reconfigure container networks.

| Deployment | How to isolate before first boot | What changes |
| --- | --- | --- |
| Compose | Set `APPFLOWY_OUTBOUND_OFF=true` in `.env`. | The application network becomes internal. The MCP proxy network is always internal. Only Nginx joins `public_ingress` for the published ports. Use the bundled database, Redis, GoTrue, MinIO and internal service names. |
| Swarm | Set `APPFLOWY_OUTBOUND_OFF=true` in the environment used to deploy the stack. | The generated stack isolates the application overlay. Recreate the network if the setting changes. |
| Helm | Set `global.outboundOff=true`. Keep `networkPolicy.enabled=true` and use a network plugin that enforces egress. | The chart restricts AppFlowy pods to the same release and cluster DNS. The bundled PostgreSQL, Redis and MinIO policies also disable unrestricted external traffic. Check other network policies and external dependencies. |

**Changing the Compose network** requires a maintenance window. Move external dependencies such as PostgreSQL, Redis, object storage and identity providers inside your network first. Back up the data, stop the project with `docker compose down`, set `APPFLOWY_OUTBOUND_OFF`, check `docker compose --env-file .env config --quiet` and run `docker compose up -d`. Keep the same project name and volumes. Never use `down -v` for this change. Installing signed license text alone requires no network recreation.

**For an isolated site**, stage the images in advance, use an internal DNS resolver, keep storage and authentication on the private network and enforce a default-deny egress rule at your network boundary. Check additional networks, proxies, host services and any third-party containers. Restrict DNS forwarding too. Docker image pulls, host processes, Nginx, clients and browser connections have their own network access. A license cannot reconfigure a running container network or a cluster firewall. Use deployment isolation from first boot if the site must never contact an external host.

**Application policy** applies to self-hosted Cloud, Worker, Search, AI and MCP. Both restrictions block Billing and automatic external requests. The deployment switch also blocks interactive MCP metadata requests. An unreadable, invalid or ambiguous license record also blocks them. Without either restriction, individual feature settings still apply.

**Check the policy on each installation.** Open `/api/server-info` on your own Cloud server and look for `data.outbound_off`. Both native and web responses include it before sign-in. Expect `true` when the deployment blocks outbound traffic, an offline license is installed (even after the grace period), or Cloud cannot verify the policy. A value of `false` leaves individual feature switches in effect. Older servers may omit the field. This check covers Cloud’s current policy. Check the other services and the network separately.

**Verify isolation** before onboarding users. Confirm the deployment's network policy and open Upgrade Plan. The local page should show **Install license from text** without requesting plans. Check DNS and firewall logs while starting the services, installing the license, running an import and restarting the server. In particular, check for `beta.appflowy.cloud`, the license issuer, IP lookup services and any previously configured providers. Verify access to the private database and object store as well. Investigate any unexpected external attempt before opening the site.

Connections to public web hosts use HTTPS on TCP port 443 unless a URL names another scheme or port. Image URLs in PDF exports come from page content, so those downloads can use plain HTTP and any port. Mail and LDAP use the ports you configure.

## How the switches work

The following controls apply only when the deployment and the installed license permit outbound requests. The switches for PDF images, the email domain list and mail are in **Admin → Environment**, named after their environment variables. AI has **Enable AI Features** on Admin’s AI page, and desktop updates have their own **Desktop updates** page.

- **Order.** Offline mode takes precedence over saved Admin values. In connected mode, a value saved in Admin decides. If no value is saved, each service reads its environment at startup and uses the default below when the variable is absent. AI uses `AI_ENABLED`. Desktop updates have no environment variable. On Admin → Environment, **Reset to default** deletes a saved value. To disable desktop updates, use the switch on the Desktop updates page.
- **Environment variables.** Compose passes `APPFLOWY_OUTBOUND_OFF` to Cloud, AI, Worker, Search and MCP. Cloud, AI, Worker and Search also receive the same `AI_ENABLED` fallback. Cloud receives the SMTP and AssemblyAI settings and the addresses of the other services. Compose omits the individual feature switches, `APPFLOWY_NOTIFICATION_ENABLE_EMAIL`, and the Apple, IP lookup, S3 Vectors and proxy variables. To set one, add it under `appflowy_cloud` in an [override file](#example-set-variables-with-an-override-file). For `APPFLOWY_MAILER_ENABLED`, add it under `appflowy_worker` too. An Admin setting needs no such change.
- **Timing.** The Cloud replica that saves a value applies it at once. Other Cloud replicas, the Worker and Search follow within 60 seconds. Requests already running finish with the value they read.
- **Failures.** While the saved settings cannot be read, for example during a database outage, each feature stays off for that attempt. Cloud keeps the AI setting it last confirmed.
- **Invalid values.** The on/off variables accept `true`, `false`, `1` and `0` in any letter case, and a blank value counts as unset. The list source accepts an `http` or `https` URL with a host and no user name or password. Any other value stops Cloud at startup with an error that names the variable, and the Worker does the same for `APPFLOWY_MAILER_ENABLED`. An invalid `AI_ENABLED` keeps AI off and logs an error instead. `APPFLOWY_NOTIFICATION_ENABLE_EMAIL` accepts only `true` or `false`; any other value stops Cloud with an error that doesn’t name it.

## Features that contact other hosts

When an administrator selects **Verify domain** in [Managed domains](MANAGED_DOMAINS.md),
Cloud asks its configured DNS resolver for a TXT record under `_appflowy-verify`.
On isolated networks, confirm that the resolver can see this record.

| Feature | What starts a connection? | Where does it go? | Connected-mode default and control |
| --- | --- | --- | --- |
| Desktop updates | A desktop app checks for an update, or an administrator opens Admin → Desktop updates. The request needs no sign-in. Cloud reuses a successful answer for 15 minutes. | `api.github.com`. If the release has an update manifest, also `github.com` and its download host, such as `release-assets.githubusercontent.com`. The app downloads installers itself. | **Off.** **Admin → Desktop updates → Enable auto update** turns lookups on. While it is off, Cloud contacts no GitHub host and still tells older desktops when they must upgrade. |
| Images in PDF exports | An export that includes images refers to an image by URL. Images uploaded to the exported workspace are read from storage instead. | The image’s host, and up to 3 redirects. Private addresses are refused, and no proxy is used. | **Off.** `APPFLOWY_PDF_EXPORT_REMOTE_IMAGES_ENABLED`. While it is off, these images print as placeholders, including uploads from other workspaces and other URLs on your own host. The view export’s `include_images=false` skips all images. |
| Disposable email domain list | An administrator imports the list. Startup and sign-ups never download it. | The configured source. Redirects are refused. | **No source,** so an import reports an error. To allow imports, set `APPFLOWY_DISPOSABLE_DOMAINS_URL` to your mirror or the [upstream list](https://raw.githubusercontent.com/disposable-email-domains/disposable-email-domains/main/disposable_email_blocklist.conf). |
| Email from Cloud and the Worker | Workspace and guest invitations, guest approvals, access requests, and workspace export and import results. Mention emails too, once `APPFLOWY_NOTIFICATION_ENABLE_EMAIL=true` is set for Cloud. Before some invitations, guest approvals and exports, Cloud checks that it can reach the relay. Admin’s mail and overall health checks test it too. | The relay in `APPFLOWY_MAILER_SMTP_HOST` and `APPFLOWY_MAILER_SMTP_PORT`. | **Nothing is sent** until the SMTP settings are complete, and the example password of `deploy.env` counts as unset. To keep your settings but stop mail, turn off `APPFLOWY_MAILER_ENABLED` in Admin, which applies to Cloud and the Worker. |
| AI models | Cloud calls a model for search summaries, embeddings, presentation media, meeting transcription, Server Health’s embedding check and Admin’s vision test. Chat, writing tools, presentations and the model tests on Admin’s AI page go through the `ai` container, and indexing through `appflowy_search`. | Only providers configured in Admin’s AI pages or `.env`, such as `api.openai.com`, `api.anthropic.com`, `generativelanguage.googleapis.com` and `dashscope.aliyuncs.com`. Azure OpenAI, DeepSeek, custom and local providers use the URL you configure. | **On, with no provider configured.** Turning off **Enable AI Features** on Admin’s AI page stops Cloud, Search and the AI service from calling providers, including Admin’s tests. `AI_ENABLED=false` in `.env` reaches only Cloud, so Search keeps calling a configured embedding model. [AI models](MODEL_CONFIG.md) |
| AI Meeting with AssemblyAI | With AI on and a key in Admin or `ASSEMBLYAI_API_KEY`, Cloud uploads recordings, fetches transcripts and gets a token for live audio. The app opens the live audio stream itself. **Test connection** can use a key and endpoints you haven’t saved yet. | `api.assemblyai.com` and `streaming.assemblyai.com`, as set in `ASSEMBLYAI_API_BASE` and `ASSEMBLYAI_STREAMING_API_BASE`, or the endpoints saved in Admin’s meeting settings. AppFlowy Web opens the live stream to `streaming.assemblyai.com` whatever endpoint is configured. | **No key is shipped.** Turning off AI stops these requests and the test. [AI Meeting](AI_MEETING_CONFIG.md) |
| LDAP sign-in | Someone signs in through an enabled directory. An administrator’s **Test connection** contacts the directory **even while it is disabled**. | Your LDAP server, usually TCP 389 for LDAP or StartTLS, or 636 for LDAPS. | **No directory is configured.** Disabling a directory stops sign-in through it, and saving one contacts nothing. [LDAP setup](LDAP.md) |
| Connected apps | A member links an account or uses a connected app. Cloud refreshes a token only when a request needs it. Disconnecting deletes only the local connection. | Google Drive and Calendar use `oauth2.googleapis.com` and `www.googleapis.com`. Slack uses `slack.com`, Notion uses `api.notion.com`, and GitHub uses `github.com` and `api.github.com`. | **No provider is enabled.** Only providers enabled in Admin receive requests. [Connections](CONNECTION.md) |
| Apple account deletion | Someone deletes their own Apple-linked account, and their app sends its Apple token. | `appleid.apple.com` | **Off.** Cloud needs both `APPFLOWY_APPLE_OAUTH_CLIENT_ID` and `APPFLOWY_APPLE_OAUTH_CLIENT_SECRET`, which Docker Compose doesn’t pass to it. The account is deleted locally either way. |

Self-hosted Cloud never sends mobile push notifications through Firebase, even with a service account key.

## When does Cloud contact AppFlowy about a license?

**Only a connected server with permission to contact Billing uses these paths.** Cloud handles the Billing traffic. Worker, Search, AI and MCP do not need direct access to `beta.appflowy.cloud`.

**Billing pages in Admin.** Admin’s license and upgrade pages reach AppFlowy Billing at `beta.appflowy.cloud` through Cloud’s `/api/commercial/billing/` routes. Cloud relays these requests when you verify a commercial account, look up plans or a license, copy a license, manage a subscription, redeem or claim an invitation, or manage registered devices. The routes need no AppFlowy session, so while the relay is on, anyone who can reach your server can make it contact AppFlowy Billing. The bundled Nginx accepts at most 2 requests per second from one address on these routes, in bursts of up to 20 and with at most 10 in progress; the Helm chart’s Ingress has no such limit. The local `GET /api/admin/license/network` endpoint tells Admin whether to load Billing pages. A direct relay request must pass the same policy.

**Installing or checking a license.** Cloud contacts the issuer named in the signed license, normally `beta.appflowy.cloud`:

- When an administrator installs a license, Cloud binds the installation. It sends the license ID, the machine’s hostname, the host of `APPFLOWY_BASE_URL`, a machine fingerprint and installation identifiers. The address it reports is `0.0.0.0`, unless `APPFLOWY_IP_SERVICES` in Cloud’s environment lists IP lookup services, comma-separated, for Cloud to ask in order. `APPFLOWY_DISABLE_IP_DETECTION=true` keeps that lookup off whatever the list says. The supplied Compose file passes neither variable; add them under `appflowy_cloud` in an override file.
- When the license’s next check is due, and when an administrator refreshes it, Cloud verifies the license with its ID, the hostname, the fingerprint and the installation ID. A check that is already due runs at startup, and failed checks are retried with growing delays.

**Usage reports.** Within 30 minutes of a valid license being installed, Cloud enrolls the installation with the issuer, using the signed license and proof of the installation’s identity. An enrolled installation reports right after enrolling and then every 24 hours, even when nobody signs in. A previously enrolled connected server may keep reporting after an ordinary license expires or is removed, while the network policy permits it. Each report holds the installation ID, configured host, machine hostname, server version, collection time and status, the counts of regular users, guests and system administrators when available, and a copy of the installed license.

### A license that turns outbound connections off

To activate without contacting `beta.appflowy.cloud`, sign in to Admin and open `https://your-host/console/upgrade-plan?outbound_off=true` directly. This page skips Billing lookups even with a saved Billing session. Select **Install license from text** and [contact enterprise support](https://appflowy.com/contact) for a license issued to the displayed installation ID. Paste the signed text on the same page. See [License Q&A](LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access).

The link controls this page only. It cannot grant paid access or turn off traffic from other services. Use the deployment setting for isolation from first boot. Keep it enabled during activation and renewal.

- Cloud checks the signature and installation ID locally. It skips public address discovery, binding, verification, refresh, usage enrollment and reports. Admin uses local data and Cloud refuses calls to `/api/commercial/billing/`. Pasting ordinary license text cannot initiate a bind while the offline restriction is installed.
- Installation waits for Billing operations already in progress to finish before committing the restriction. Each retry needs permission again. The previous reporting credential is retired during installation. Removing the offline license alone cannot restore that credential.
- The optional requests in the feature table above are disabled, even if previously enabled in Admin. The [MCP exception](#mcp-client-metadata) applies only to connecting an app, requesting access or approving it. Operations already running outside Billing can finish. Keep the network isolated to cover third-party services, operator-configured infrastructure, other processes and future features.
- Paid features require the matching installation. They end when the [signed grace period](LICENSE_QA.md#12-what-happens-when-the-license-expires) ends. **The network restriction does not expire.** A restored offline license still blocks requests if its installation ID cannot be confirmed. A backup taken before the license was installed can lack this restriction, so keep the deployment offline through restores.
- To renew offline, install new text for the same ID. To return to an ordinary license, follow [Remove an offline license](LICENSE_QA.md#remove-an-offline-license) and configure the deployment for online access before binding. Changing an account or invite in Billing does not change a disconnected server.

## Services on your deployment network

| Service | Default Compose destination | When Cloud uses it |
| --- | --- | --- |
| PostgreSQL | `postgres:5432` (TCP) | At startup and during normal use, to read and save data and listen for changes. |
| Redis | `redis:6379` (TCP) | At startup and during normal use, for caches, queues and live collaboration. |
| MinIO | `http://minio:9000` | At every start, Cloud checks the bucket, creates it if it is missing, and reads its settings; it doesn’t start while MinIO is unreachable. Cloud stores files, snapshots and installation state there. |
| GoTrue | `http://gotrue:9999` | One check at startup, then sign-in and account administration. |
| Search | `http://appflowy_search:4002` | A health check right after startup and every 10 seconds, even when nobody searches, and search and indexing requests. An empty `APPFLOWY_SEARCH_SERVICE_URL` turns the checks off. With [compatible AI and Search images](SEARCH_CONFIG.md#writing-with-selected-documents), AI forwards the user’s session to this address for chat and writing searches. |
| AI service | `http://ai:5001` | AI requests, a check when someone creates a Chat page, presentations and license changes. Cloud never polls it. |
| Server log collector | `http://appflowy_log_collector:8088` | With the server logs profile enabled and log access turned on in Admin’s **Server Health → Logs** (off by default), when an administrator lists, previews or exports logs. [Server logs](docker-compose.md#server-logs) |

If you host PostgreSQL or Redis elsewhere, Cloud connects to the host in `APPFLOWY_DATABASE_URL` or `APPFLOWY_REDIS_URI`. [Deployment settings](../deploy.env)

- **Files and backups.** You can use regional AWS S3 or another S3-compatible store in place of MinIO. Backup keeps its archives in a private bucket in the same storage. With both S3 keys empty, the services use the EC2 instance's AWS IAM role instead ([S3 storage](S3_CONFIG.md)) and read its temporary credentials from the instance metadata service at `169.254.169.254`. [Backup](BACKUP.md)
- **Search vectors.** Cloud and Search store them in PostgreSQL by default. With `VECTOR_STORAGE_TYPE=s3_vectors` (or `s3`), `APPFLOWY_S3_EMBEDDINGS_REGION`, `APPFLOWY_S3_VECTOR_BUCKET` and `APPFLOWY_S3_DOCUMENT_VECTOR_DIMENSION` set for both Cloud and Search, they use the regional AWS endpoint `s3vectors.<region>.api.aws`. The supplied Compose file and Helm chart don’t pass these variables. Without `APPFLOWY_S3_VECTOR_ACCESS_KEY` and `APPFLOWY_S3_VECTOR_SECRET_KEY`, the AWS SDK looks for credentials itself and can contact AWS STS or the instance metadata service at `169.254.169.254`. [AWS S3 Vectors endpoints](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-regions-quotas.html)
- **Outbound proxies.** Most of Cloud’s web requests, including those to AppFlowy Billing, GoTrue and Search, use `HTTP_PROXY` and `HTTPS_PROXY` when they are set in its environment; add the services above to `NO_PROXY` to keep those direct. Requests to MinIO or S3, the log collector, the AI and Admin Search requests Cloud forwards, and image downloads for PDF exports never use a proxy, so a proxy can’t carry Cloud’s object storage traffic.

## Other containers

These are potential connections in a connected deployment. GoTrue, MinIO and backup have no access to the signed license policy. Keep them on the isolated network. Docker itself contacts its registry when it pulls images.

| Container | What starts a connection? | Where does it go? | How to keep it off |
| --- | --- | --- | --- |
| `minio` | Nothing while `MINIO_UPDATE=off`, which Docker Compose, Docker Swarm and the Helm chart set. Without it, MinIO checks for a newer release every time it starts. | `dl.min.io` | Keep `MINIO_UPDATE=off` if you run MinIO with settings of your own. |
| `gotrue` | Sign-in email, such as magic links and password recovery, sign-in through an OAuth or SAML provider you enable, and the metadata URL of a SAML provider an administrator adds. | The relay in `GOTRUE_SMTP_HOST`, and your sign-in providers. | Leave `GOTRUE_SMTP_HOST` empty to send no email. The 0.22.1 image also sends none while `.env` still holds the example SMTP block of `deploy.env`: `smtp.gmail.com` with the example user and password. OAuth and SAML providers stay off until you enable them. |
| `ai` | AI requests that Cloud forwards, such as chat and writing tools, and web search once it is turned on. | Your configured AI providers, including the image URLs they return. Web search uses Brave Search, Tavily or DuckDuckGo, and its web fetch tool opens public pages the model picks, such as results or links in a message, following up to 5 redirects. | Turn off **Enable AI Features** in Admin. Web search is off until it is turned on in Admin’s AI tools settings. |
| `appflowy_search` | Indexing creates embeddings and reads images and scanned PDFs, and Search writes the AI search summaries it answers. | Your configured embedding model, the vision model for images and scanned PDFs, and the chat model for summaries. | Turn off **Enable AI Features** in Admin. |
| `appflowy_worker` | Workspace export and import results sent by email. | The `APPFLOWY_MAILER_SMTP_*` relay. | As for [email from Cloud](#features-that-contact-other-hosts). |
| `appflowy_mcp` | An app connects, a member requests access or an owner approves a custom client. Connected deployments can also fetch documents for list views. | [The app’s metadata URL](#mcp-client-metadata). | Turn off MCP on Admin’s MCP page. MCP also stays off without a One, Team or Enterprise license. [Turning MCP off or on](docker-compose.md#turning-mcp-off-or-on) |
| `admin_frontend` | An administrator tests a SAML metadata URL. | That URL and up to 3 redirects. | Admin checks Cloud’s local network policy before testing the URL. The test runs only when an administrator starts it. |
| `appflowy_backup` | With the backup profile enabled, scheduled and manual backups upload archives. | Your object storage, in a private backup bucket. | The backup profile is off by default. [Backup](BACKUP.md) |

AppFlowy Web’s server contacts only your own server, at `APPFLOWY_BASE_URL`, to render published pages. Its YouTube import for AI Meeting first checks the workspace’s usage with an endpoint that self-hosted Cloud doesn’t serve, so the import fails before it reaches YouTube. [Import from YouTube](AI_MEETING_CONFIG.md#import-from-youtube)

### MCP client metadata

With MCP enabled and licensed, a client can identify itself with an HTTPS URL. On a cache miss, AppFlowy requests a JSON document from that URL to check OAuth redirects and show the app’s name. A normal cache entry lasts five minutes. Clients using a local dynamic registration ID, including Cursor and Perplexity in the current catalog, use the local database.

| Policy | When the MCP service may request a document |
| --- | --- |
| Connected | During OAuth, access requests and approvals, and when showing client details or lists. |
| Signed `outbound_off=true` | During a connection, a signed-in member’s request for access or an owner’s approval of a custom client. Passive lists, client details and connection status use only the cache. |
| `APPFLOWY_OUTBOUND_OFF=true`, MCP disabled, or unknown policy | No publisher requests. A connection that needs an uncached document cannot complete. |

**OAuth can start before sign-in.** Under a signed restriction the initial authorization request can fetch a catalog URL or an exact URL in `MCP_ALLOWED_CLIENT_IDS`. Signed-in actions can also name custom clients. A nonempty allowlist limits these actions to listed IDs. The exception excludes `beta.appflowy.cloud`. For a site that requires zero external traffic, use deployment isolation or disable MCP.

| Catalog app | Metadata URL |
| --- | --- |
| Claude | `https://claude.ai/oauth/mcp-oauth-client-metadata` |
| Claude Code | `https://claude.ai/oauth/claude-code-client-metadata` |
| ChatGPT | `https://chatgpt.com/oauth/client.json` |
| Codex | `https://chatgpt.com/oauth/codex/client.json` |
| VS Code | `https://vscode.dev/oauth/client-metadata.json` |
| VS Code Insiders | `https://insiders.vscode.dev/oauth/client-metadata.json` |
| Raycast | `https://www.raycast.com/.well-known/oauth-client-metadata/raycast.json` |

The publisher sees the server’s public IP, request time and requested path and query. AppFlowy sends no user token, license, workspace ID or document content with this GET. Avoid putting private information in custom client URLs. The service reads `client_id`, `redirect_uris`, `client_name`, `client_uri` and `logo_uri`. This lookup does not download the website or logo.

### Example: set variables with an override file

`docker-compose.yml` passes the deployment setting to all five services. It omits some individual feature switches. To set one there, for example to keep mail off until an administrator saves a value in Admin, save this as `compose.offline.yml` alongside `docker-compose.yml`.

```yaml
services:
  appflowy_cloud:
    environment:
      APPFLOWY_MAILER_ENABLED: "false"
  appflowy_worker:
    environment:
      APPFLOWY_MAILER_ENABLED: "false"
```

Append `:compose.offline.yml` to the existing `COMPOSE_FILE` value in `.env`, then run `docker compose up -d appflowy_cloud appflowy_worker` to apply it. A saved Admin value takes precedence only in connected mode.

## Reading a firewall entry

Start with the container that opened the connection. Your firewall may also record the DNS lookup, or a connection to your proxy instead of the destination.

- **GitHub from `appflowy_cloud`.** Automatic updates are on in **Admin → Desktop updates**, or a member uses a connected GitHub account. If the connection came from a user’s computer, the desktop app may be checking its own update feed or downloading an installer. Desktop `0.14.0` is one version that reads its feed directly from GitHub. [Desktop 0.14.0 update feed](https://github.com/AppFlowy-IO/AppFlowy/blob/5cf3a365dec0d59f64bad1ee4bb1050471a39b93/frontend/appflowy_flutter/lib/startup/tasks/auto_update_task.dart#L20-L21)
- **`beta.appflowy.cloud` on a connected server.** Check the [Billing paths](#when-does-cloud-contact-appflowy-about-a-license), including setup, scheduled checks and any previous enrollment.
- **`beta.appflowy.cloud` on an offline server.** Treat this as unexpected. Identify the source process and image version, verify the deployment setting on every replica, check network membership and compare the installed license with the backup you restored. Worker, Search, AI and MCP should never need this host. Check client traffic separately.
- **`dl.min.io` when the deployment starts.** MinIO checked for updates because it runs without `MINIO_UPDATE=off`, for example from an older Compose file.
- **GitHub, Pixabay or Medium from a user’s computer after an email.** AppFlowy’s emails load their images from `raw.githubusercontent.com`. Access request and workspace invitation emails can show default icons from `cdn.pixabay.com` and `miro.medium.com`, and guest invitations from `cdn.pixabay.com`. The recipient’s mail app fetches them, not your server.
- **A mail relay or AI provider while everyone is idle.** Check whether an administrator opened Admin’s health page. While mail and AI are on, it tests the mail relay and sends the words `health check` to the configured embedding model. Search may also still be indexing queued changes, and the Worker emails export and import results when a job ends. Docker’s scheduled health check only reads `/api/health` at `127.0.0.1:8000`, which contacts nothing.

## Releases before 0.22.1

Images `0.22.0` and earlier make these connections by default:

- **Desktop updates.** Cloud looks up a release on `api.github.com` and `github.com` whenever a desktop asks, at most every 15 minutes, even with automatic updates turned off.
- **PDF exports** download every image URL in the exported content, uploads included, and don’t check whether an address is private.
- **The disposable email domain list** comes from `raw.githubusercontent.com` when an administrator imports it, unless `APPFLOWY_DISPOSABLE_DOMAINS_URL` names another source, and redirects are followed.
- **Email.** With the example SMTP block of `deploy.env`, Cloud connects to `smtp.gmail.com:465` with the example credentials, for example for an access request or an invitation to an existing account. The Worker does the same for workspace export and import results.
- **AI.** Admin’s overall health check sends the words `health check` to a configured embedding model, and the vision and AssemblyAI tests contact their providers, even with AI turned off.
- **Apple.** When someone who signed in with Apple deletes their account, Cloud asks Apple to revoke the supplied token, even without Apple credentials.
- **Billing.** The billing relay has no switch.
- **License binding** asks `checkip.amazonaws.com`, `api.ipify.org`, `ipv4.icanhazip.com` and `ifconfig.me` in turn for the server’s public address. In Cloud’s environment, `APPFLOWY_IP_SERVICES` replaces that list, and `APPFLOWY_DISABLE_IP_DETECTION=true` turns the lookup off.
- **Web search.** The AI service offers web search through DuckDuckGo, and web fetch, unless `WEB_SEARCH_ENABLED=false` is set for it.
- **GoTrue mail.** With the example SMTP block of `deploy.env`, a magic-link or recovery request makes GoTrue contact `smtp.gmail.com`.
- **MCP.** Connection lists, and member status for any client URL a signed-in member names, can fetch AI apps’ metadata documents while MCP is off.

Older images differ further:

- **Before 0.22.0**, an enrolled installation sends a usage report at startup and every 30 minutes.
- **Up to 0.21.8**, Cloud’s commercial account token exchange sent the requesting account’s email and the installation’s GoTrue JWT signing secret to `beta.appflowy.cloud`. The 0.21.9 image omits it. [Cloud 0.21.9 image build](https://github.com/AppFlowy-IO/AppFlowy-Docker-CI/actions/runs/44224795649)

After you upgrade to 0.22.1, desktop update lookups, image downloads in PDF exports, disposable list imports, the license IP lookup and web search stay off unless a saved Admin value or an environment variable turns them on.
