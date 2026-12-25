# Outbound connections from AppFlowy Cloud

[Documentation](README.md)

**For [online activation](LICENSE_QA.md#3-how-do-i-activate-a-license)**, leave outbound
access enabled (the default). Allow HTTPS (TCP 443) from AppFlowy Cloud to
`beta.appflowy.cloud` for Billing, license checks and usage reports.
[Choose which optional features can connect](#how-the-switches-work).

**For an isolated installation**, block outbound connections before the first start or restore.
An offline license blocks Billing and automatic external requests from AppFlowy.
[Connecting an AI app](#mcp-client-metadata) can still contact its publisher.

## Choose the network before starting

Use deployment files and images from the same release. When upgrading, update Cloud
and the other server components before Admin.

For an isolated site, download the images in advance. Use internal DNS and make sure
the database, Redis, [object storage](S3_CONFIG.md) and sign-in services are reachable
on the private network. Block outbound internet access at your firewall, including traffic
from the host and any additional containers. Check DNS forwarding and proxies too.

| Deployment | How to block outbound connections |
| --- | --- |
| [Docker Compose](docker-compose.md) | Set `APPFLOWY_OUTBOUND_OFF=true` in the root `.env` before running `docker compose up -d`. |
| [Docker Swarm](docker-swarm.md) | Set `APPFLOWY_OUTBOUND_OFF=true` in `docker-swarm/.local/swarm.env`. Reload the file before deploying the stack. |
| [Helm](../helm/appflowy-cloud/README.md) | Set `global.outboundOff=true` and keep `networkPolicy.enabled=true`. Use a network plugin that enforces outbound rules and check that other policies do not allow external traffic. |

### Change the network on an existing deployment

Changing the network requires downtime for Compose and Swarm. [Back up your data](BACKUP.md)
first. Keep the same project name and data volumes.

- **Compose** — Run `docker compose down` without `-v`. Update `APPFLOWY_OUTBOUND_OFF` in
  `.env`, run `docker compose --env-file .env config --quiet`, then run `docker compose up -d`.
- **Swarm** — Recreate the overlay network when you redeploy the stack with the new setting.
- **Helm** — Apply the updated values with `helm upgrade` and verify the cluster's network policies.

To return to online activation, [remove the offline license](LICENSE_QA.md#remove-an-offline-license),
set the deployment switch to `false` and allow access to Billing.

## Activate and verify an offline installation

1. Sign in to Admin. To skip Billing lookups on the setup page, open
   `https://your-host/console/upgrade-plan?outbound_off=true` directly, replacing
   `your-host` with your domain. Keep the network restrictions in place.
2. Select **Install license from text**. Follow the [offline activation steps](LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access)
   to request and install a license for this server.
3. Confirm that **Upgrade Plan** shows **Installed license** with **Outbound connection off**.
4. Review DNS and firewall logs for startup and activation. Run an import and restart
   the server, then check the logs again. Investigate any attempted external connections
   before inviting users. Check browsers and desktop apps separately.

Keep isolation enabled during renewals and restores. To renew, install the new license
text for the same installation ID.

## How the switches work

On a connected server, allow only the destinations your features need. Settings saved
in Admin override environment defaults. They cannot restore access blocked by the
deployment or license. In **Admin → Environment**, use **Reset to default** to undo a change.

Check sign-in services and backups separately. They use their own network settings.

| Feature | Where to configure it | What to allow |
| --- | --- | --- |
| Desktop updates | **Admin → Desktop updates → Enable auto update** | `api.github.com`, `github.com` and GitHub release download hosts |
| Remote images in PDF exports | In **Admin → Environment**, turn on `APPFLOWY_PDF_EXPORT_REMOTE_IMAGES_ENABLED`. | Trusted image hosts linked in your pages |
| [Disposable email domains](USER_ACCESS.md#domain-blocklist) | In **Admin → Environment**, set `APPFLOWY_DISPOSABLE_DOMAINS_URL` to the URL of a trusted list. | Your list source |
| Invitations and notifications | In **Admin → Environment**, turn off `APPFLOWY_MAILER_ENABLED` to stop mail without removing your SMTP settings. | Your configured SMTP host and port |
| Sign-in and recovery emails | Set `GOTRUE_SMTP_HOST` separately. Leave it empty to disable these emails. | Your sign-in mail relay |
| [AI models](MODEL_CONFIG.md) and [AI Meeting](AI_MEETING_CONFIG.md) | **Admin → Settings → AI Settings → Enable AI Features** | Your model and transcription providers |
| [Web search](MODEL_CONFIG.md#6-configure-web-search) | **AI Settings → Tools → Search → Enable web search** | Your search provider and public sites used for web content |
| [Sign-in providers](AUTHENTICATION.md) and [connected apps](CONNECTION.md) | Configure only the providers you use. | Each provider's configured hosts and ports |

### MCP client metadata

With MCP enabled, connecting an AI app, requesting access or approving a connection
can contact the app publisher, even with an offline license. To block these requests,
[turn off MCP in Admin](docker-compose.md#turning-mcp-off-or-on) or enable
[deployment isolation](#choose-the-network-before-starting). Apps that need information
from the publisher may then be unable to connect.
