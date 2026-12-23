# Control who can register and sign in

[Documentation](README.md) · [Docker Compose](docker-compose.md) · [Authentication](AUTHENTICATION.md)

Open **Admin → Users → Settings** at `https://<your-host>/console`. These controls apply to
the whole installation. Choose a rule based on whether the person already has an account.

| Your goal | Control | Effect on existing accounts |
| --- | --- | --- |
| Stop new accounts from specific email domains | [Domain blocklist](#domain-blocklist) | Existing users keep access. |
| Allow new accounts only from approved domains or email addresses | [Signup whitelist](#signup-whitelist) | Removing an address does not sign the user out. |
| Limit sign-in and ongoing access to office or VPN networks | [IP restrictions](#ip-restrictions) | Applies to everyone, including administrators and active sessions. |

**The domain blocklist takes priority over the signup whitelist.** IP restrictions are
independent. A whitelisted email cannot sign in from an excluded network. An allowed IP
does not grant an account or access to a workspace.

> [!IMPORTANT]
> Check your [Compose files](../docker-compose.yml) and [image versions](RELEASE_IMAGES.md)
> before enabling a rule. Older Compose files may pass only `GOTRUE_DISABLE_SIGNUP` to
> GoTrue and omit the pre-signup hook variables. Adding lines to `.env` alone cannot fix
> that. IP restrictions require compatible Cloud and Admin images and the optional
> [IP access overlay](../docker-compose.ip-access.yml) or equivalent proxy configuration.

## Registration rules

### Configure GoTrue once

Both email rules use the same GoTrue hook when creating an account with an email address.
The hook is off by default in this Compose setup. If your installation currently blocks
all signups, keep public registration closed at the proxy while configuring and testing the
rules. Switching off the global ban before configuring the rules could open registration.

1. Start with a working [Compose installation](docker-compose.md). Let Cloud finish its
   database migrations so that `public.check_signup_whitelist` exists. Check for an existing
   custom before-user-created hook before changing the target.
2. In the existing `.env` beside `docker-compose.yml`, set the following values.

   ```dotenv
   GOTRUE_DISABLE_SIGNUP=false
   GOTRUE_HOOK_BEFORE_USER_CREATED_ENABLED=true
   GOTRUE_HOOK_BEFORE_USER_CREATED_URI=pg-functions:///public/check_signup_whitelist
   ```

3. From the repository root, validate the configuration and apply it to GoTrue.

   ```sh
   docker compose config --quiet
   docker compose up -d gotrue
   ```

4. Prepare the lists under **Account registration**, then turn on the rules you need.
   Changes to lists and switches take effect without a container restart. Turning a rule
   off keeps its saved entries.

### Domain blocklist

Select **Manage** beside **Domain blocklist**, enter a domain such as `blocked.example.org`,
and select **Add domain**. Turn the switch on. The domain must match exactly, ignoring
case. Enter each subdomain separately and omit `@`, URLs and wildcards.

For an optional bulk import, set `APPFLOWY_DISPOSABLE_DOMAINS_URL` to a trusted list in
**Admin → Environment → Signup**, then select **Import community list**. Self-hosted
installations have no default download source. Importing replaces previously synced
entries and keeps manual entries. It does not change the switch. See
[Outbound connections](OUTBOUND_CONNECTIONS.md).

Existing active accounts at a blocked domain keep their sign-in access and can still
receive invitations. Invitations that would create a new account can be rejected.
Publishing spam detection is a separate setting.

### Signup whitelist

Select **Manage** beside **Signup whitelist**. Add an exact domain under **Domain Whitelist**
or a full email address under **Email Whitelist**. Turn on the switch after preparing
the list. An empty enabled whitelist rejects all new email registrations through the hook.

`SIGNUP_WHITELIST_ENABLED` supplies Cloud's initial default. A saved Admin setting takes
priority. This variable cannot activate the GoTrue hook. Setting `GOTRUE_DISABLE_SIGNUP=true`
blocks self-registration before the whitelist is checked, even for approved addresses.

### Test registration

Use fresh addresses on a test installation. For example, block `blocked.example.org`,
allow `example.org`, and approve `lee@partner.example` and `jo@blocked.example.org`
individually. With both switches on and the hook configured, expect these results on
an allowed network.

| New email address | Result | Reason |
| --- | --- | --- |
| `alex@example.org` | Allowed | The domain is approved. |
| `lee@partner.example` | Allowed | The full address is approved. |
| `sam@partner.example` | Rejected | Only Lee's address is approved. |
| `alex@sub.example.org` | Rejected | A parent domain does not approve subdomains. |
| `jo@blocked.example.org` | Rejected | The domain block takes priority over individual approval. |

### Resolve a signup warning

An **On** switch shows the saved rule. Admin checks the running GoTrue configuration
when either email rule is enabled. The screenshot shows sample data with both switches
on and the hook off.

![Admin warning with Copy settings and Check again beside the missing GoTrue configuration](assets/user-access/registration-warning.png)

| What Admin reports | What to do |
| --- | --- |
| Hook off or wrong target | Use **Copy settings**, update the GoTrue variables in `.env`, run `docker compose up -d gotrue`, then select **Check again**. |
| All signups disabled | Keep the global ban if intentional. For selective registration, [configure GoTrue](#configure-gotrue-once) first. |
| Could not verify the hook | Check GoTrue availability and confirm every replica uses the same settings. Older versions omit hook status. Upgrade or verify the configuration directly. |

A successful check confirms which hook GoTrue is configured to call. Test both an approved
and a rejected registration to verify database permissions and rule enforcement.

## IP restrictions

IP restrictions are off by default. Enable them to limit sign-in, token refresh,
authenticated API access and live collaboration to selected addresses.
Anonymous public pages remain available. The bundled
proxy also checks requests to GoTrue, Admin and MCP, including new signups.

### Prepare the ingress

1. Upgrade **all** Cloud and Admin instances to images that support the IP restrictions page
   and the Cloud `/internal/ip-access` endpoint. Check your actual image revisions first.
   Older images cannot enforce this policy and may make sign-in unavailable with the overlay.
2. Keep GoTrue, Admin, Cloud and MCP ports private. Make sure the bundled Nginx sees the
   public client IP as `$remote_addr`. If another load balancer terminates connections, restrict
   [real IP processing](https://nginx.org/en/docs/http/ngx_http_realip_module.html) to its
   exact source networks and make it overwrite client forwarding headers. A shared NAT or
   load-balancer address can make all clients appear to be one user.
3. Add `:docker-compose.ip-access.yml` to the end of the existing `COMPOSE_FILE` in `.env`.
   With the standard Backup settings and `COMPOSE_PATH_SEPARATOR=:`, the line becomes

   ```dotenv
   COMPOSE_FILE=docker-compose.yml${APPFLOWY_BACKUP_PROFILE:+:docker-compose.backup.yml}:docker-compose.ip-access.yml
   ```

   The [overlay](../docker-compose.ip-access.yml) isolates forwarded IPs on an internal
   subnet shared only by Cloud, Nginx and Admin. If `172.31.254.0/28` conflicts with an existing
   route, set `APPFLOWY_IP_ACCESS_PROXY_SUBNET` to an unused private subnet. Keep client
   addresses in Admin. This variable identifies the trusted proxies.
4. From the Compose root, run `docker compose config --quiet`, then `docker compose up -d`.
   Confirm `docker compose exec nginx nginx -t` succeeds. Leave this overlay in place during
   upgrades and restarts.

### Set and verify the allowed networks

1. Under **Signed-in access**, select **Manage** beside **IP restrictions**. Check
   **Your current IP** from two networks with different public addresses. If both show the
   same proxy address or the IP is unknown, fix forwarding before continuing.
2. Use **Add my IP** and include a stable recovery network for administrators. Include the
   egress addresses of any SCIM or MCP clients that need access.
3. Enter one IPv4 or IPv6 address or CIDR network per line, up to 128 entries. Use a
   network prefix of /8 or longer for IPv4 and /32 or longer for IPv6. The addresses below
   are examples. Replace them with your own.

   ![Sample IP editor with the current IP, an IPv4 address and two CIDR networks](assets/user-access/ip-restrictions.png)

4. Select **Save list**, turn on **IP restrictions** and confirm. Cloud rejects changes
   that would block the administrator making the change. If another administrator changed
   the policy, reload the settings and review the latest list before saving.
5. Keep an administrator session on an allowed network. From a second network outside the
   list, check that a fresh sign-in and an existing authenticated request are denied.
   Confirm that live collaboration disconnects and a public page still opens anonymously.

The saving Cloud instance reloads the policy immediately. Other instances poll every two
seconds. Existing HTTP sessions are checked on their next request. Open collaboration
connections close when the policy refreshes. Returning to an allowed network restores
access for a still-valid session. If Cloud cannot read the policy, authenticated access
pauses until the next successful read.

### Restore access

From an allowed network, turn **IP restrictions** off and confirm **before** removing
the overlay or downgrading. The saved list remains available. If all administrators lose
access, restore the trusted VPN or proxy path first. If that is impossible, isolate the
installation and have a database administrator back up the `authenticated_ip_access`
row in `af_system_config` before clearing that specific setting. Clearing it disables
restrictions and removes the saved list. Reconfigure and verify the policy before
reopening access.

### Other ingress configurations

The overlay is for Docker Compose. For other ingress configurations, including Helm and Swarm,
implement the same checks before enabling the policy. Set Cloud's
`APPFLOWY_IP_ACCESS_TRUSTED_PROXY_CIDRS` to the immediate trusted proxy addresses only. Replace
`X-Forwarded-For` with one verified IP on every Cloud request, including WebSocket upgrades.
On the private Admin service set `APPFLOWY_ADMIN_TRUST_PROXY_IP=true` only behind a proxy that
overwrites `X-Real-IP`. Include Admin's internal source address among Cloud's trusted peers.

For GoTrue, Admin, MCP and other protected routes outside Cloud, see the bundled
[Nginx subrequest](../docker/nginx/ip-access/upstream.conf) and
[access check](../docker/nginx/ip-access/check.conf). The proxy makes an uncached internal
`GET /internal/ip-access` with just the verified IP, without forwarding credentials or a body.
Cloud returns 204 on admission, 403 on denial and 503 if the decision is unavailable.
[Nginx auth_request](https://nginx.org/en/docs/http/ngx_http_auth_request_module.html)
only proceeds on success. Do not expose a direct route around this check.
