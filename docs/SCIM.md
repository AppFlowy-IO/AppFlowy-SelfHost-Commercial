# SCIM Provisioning

[Documentation](README.md) / [Authentication](AUTHENTICATION.md)

AppFlowy Self-Hosted implements SCIM 2.0 so that your identity provider (IdP) can create, update, and deactivate users, and synchronize groups, in an AppFlowy workspace. Microsoft Entra ID, Okta, Authentik, and any other SCIM 2.0 client that authenticates with a bearer token are supported.

SCIM provisions accounts; it does not sign users in. Pair it with [OIDC / OAuth](OIDC.md), [LDAP](LDAP.md), or [SAML](OKTA_SAML.md). SAML needs an explicit trusted connection to reuse a SCIM account; see [Sign-in for provisioned users](#sign-in-for-provisioned-users).

For a step-by-step example with screenshots and videos, follow
[Automatic group sync from Authentik](AUTHENTIK_AUTO_SYNC.md). It demonstrates group creation,
renaming and deletion, adding/removing/replacing members, directory display-name
behavior, sync status and **Retry sync**, and assigning a group to a space.

For on-premises Windows Server AD, use
[Automatic Windows AD group sync with SCIM](AD_SCIM_AUTO_SYNC.md). It explains the
connector and AD group changes. For Microsoft Entra ID, use the dedicated
[Entra auto-sync walkthrough](ENTRA_SCIM_AUTO_SYNC.md). On compatible builds, you can [monitor provisioning](ENTRA_SCIM_OPERATIONS.md) or [follow the automatic token renewal demo](SCIM_DEMO.md#renew-scim-access-automatically).

## In this guide

- [Prerequisites](#before-you-begin)
- [Expose the endpoint](#step-1-expose-the-scim-endpoint)
- [Create a connection](#step-2-create-a-scim-connection)
- [Configure provider mappings](#step-3-configure-the-identity-provider)
- [Sign-in for provisioned users](#sign-in-for-provisioned-users)
- [Supported API](#supported-scim-20-surface)
- [Manage connections](#managing-connections)
- [Verify the setup](#verify-the-setup)
- [Troubleshooting](#troubleshooting)

For everyday administration, use [SCIM operations](SCIM_OPERATIONS.md): roles and
permissions, group moves, offboarding, sync status, and seat recovery.

## What SCIM provisioning does

- **Users.** Each connection provisions people into one workspace. [Two connections can share a workspace](SCIM_DEMO.md#7-connect-two-apps-to-one-workspace). When both grant access to the same account, the person has one membership and uses one seat.
- **Groups.** Mirrors IdP groups and their members. A group can be mapped to a workspace role (Owner, Member, or Guest), and every synchronized group is also available as a workspace group when granting access to spaces and pages.
- **External IDs.** Stores the IdP's `externalId` so that users and groups remain matched after a rename.

## Before you begin

- **Run the latest AppFlowy Self-Hosted release** (AppFlowy Cloud and Admin Frontend). See the [release notes](../README.md#release-notes).
- **Hold a Seed plan or higher.** The SCIM page is hidden in the Admin console on the Free Tier. See [Self-Hosted Plans and Pricing](https://appflowy.com/docs/Self-hosted-Plans-and-Pricing).
- **Use a public HTTPS hostname with a certificate the IdP trusts.** Entra ID and Okta call your server from the internet and reject untrusted or self-signed certificates, so replace the development certificate in `docker/nginx/ssl/` first. Set `SCHEME=https` and `FQDN` in `.env`: the stock `.env` builds `APPFLOWY_BASE_URL=${SCHEME}://${FQDN}` from them, and the console derives the Tenant URL from `APPFLOWY_BASE_URL`.
- **Keep at least one licensed seat free.** Every active provisioned user consumes a seat.
- **Configure a sign-in method** (OIDC, SAML, or LDAP) that uses the same email addresses as the IdP.

## Step 1: Expose the SCIM endpoint

The `appflowy_cloud` service serves SCIM at `/scim/v2`. The public edge must route `/scim` to AppFlowy Cloud without rewriting the path.

### Docker Compose (Nginx)

The bundled [`docker/nginx/nginx.conf`](../docker/nginx/nginx.conf) already contains the `location /scim` block below. If you maintain a copied or customized Nginx configuration, add the block as a sibling of the `location /` catch-all and reload Nginx.

```nginx
location /scim {
    # Never redirect a request carrying a bearer credential: by the time
    # a redirect is returned, the credential has already crossed plaintext.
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

```bash
docker compose exec nginx nginx -s reload
```

Without this block, requests to `/scim/v2/*` fall through to the web frontend, and the IdP's connection test receives a `404`, an HTML page, or a `502`. A `proxy_pass` with a trailing slash strips the `/scim/v2` prefix and turns every request into a `404`.

If TLS terminates in front of Nginx (for example at a Cloudflare Tunnel or a load balancer), Nginx sees plain HTTP for every request and the `$scheme` guard rejects the IdP as well. In that topology, enforce HTTPS at the outer edge and remove the guard from your copy of the block.

### Helm and other edges

The bundled Helm chart adds a `/scim` path to the primary TLS Ingress when `ingress.scim.enabled` is `true` (the default). While the route is enabled, the chart fails to render if the Ingress, TLS, or AppFlowy Cloud is disabled. Set `ingress.scim.enabled=false` when SCIM is unused, when the deployment has no TLS, or when the Ingress annotations apply browser or external authentication; in the last case, define a dedicated HTTPS route instead.

For any other edge, add a `/scim` path with `Prefix` semantics to the TLS Ingress that already serves `/api`, pointing at the AppFlowy Cloud service port (default `8000`). The route must:

- terminate TLS and never redirect HTTP to HTTPS for this path;
- keep the request path intact (no rewrite);
- be exempt from any browser-login or external-auth middleware that consumes the `Authorization` header;
- allow request bodies of at least 256 KiB;
- not cache responses or retry `POST` and `PATCH` requests;
- omit query strings from access logs, because SCIM filters contain email addresses.

### Verify the route

Run these commands from a machine outside your network and without `--insecure`, so that a certificate problem appears as an SSL error rather than a routing error.

```bash
# Anonymous discovery: expect HTTP 200 and Content-Type: application/scim+json.
curl --fail-with-body --include \
  -H 'Accept: application/scim+json' \
  https://your-domain/scim/v2/ServiceProviderConfig

# Plain HTTP must be rejected with 403, not redirected. "Connection refused"
# is also acceptable when port 80 is not published.
curl --include http://your-domain/scim/v2/ServiceProviderConfig

# A bad token must reach AppFlowy and come back as a SCIM 401. On a
# self-hosted deployment this also proves the plan is Seed or higher.
# Expect WWW-Authenticate: Bearer realm="scim", error="invalid_token" and a
# JSON body with "schemas":["urn:ietf:params:scim:api:messages:2.0:Error"].
curl --include -H 'Authorization: Bearer not-a-real-token' \
  'https://your-domain/scim/v2/Users?count=1'
```

| Result of the last command | Meaning |
| --- | --- |
| `401` with `WWW-Authenticate: Bearer` and a SCIM error body | Correct. The edge routes `/scim`, and the plan allows SCIM. |
| `403` with `SCIM provisioning requires a paid self-hosted plan` | The deployment is on the Free Tier. |
| `404`, `502`, or an HTML page | The edge does not route `/scim` to AppFlowy Cloud. |
| A JSON body with `code` and `message` fields | The path was rewritten onto `/api`. Remove the rewrite. |
| `SSL certificate problem` | The certificate is not publicly trusted. The IdP will fail in the same way. |

## Step 2: Create a SCIM connection

1. Open the Admin console at `https://your-domain/console` and sign in with the administrator account from `.env` (`GOTRUE_ADMIN_EMAIL` and `GOTRUE_ADMIN_PASSWORD`).
2. In the sidebar, open **Authentication → SCIM Provisioning**. If the entry is missing, the deployment is on the Free Tier.

   ![Authentication menu](../asset/admin_authentication_menu.png)

3. The **SCIM Endpoint** card shows the **Tenant URL**, `https://your-domain/scim/v2`. Copy it for the IdP. If it starts with `http://` or shows the wrong host, correct `SCHEME` and `FQDN` in `.env`, run `docker compose up -d admin_frontend`, and reload the page. Do not edit the value by hand.

   ![SCIM Provisioning page with the Tenant URL card](../asset/scim_page.png)

   The screenshots in this guide were taken on a development deployment, so they show `localhost` URLs where yours shows `https://your-domain`.

4. Click **Add connection** and complete the form.

   | Field | Description |
   | --- | --- |
   | **Name** | Optional label that distinguishes connections, for example `Entra Production`. Up to 255 bytes. |
   | **Workspace** | Choose the workspace people will join. If it already has a connection, check the listed directories and select **Add another directory to this workspace**. |
   | **Default role** | Baseline when no direct SCIM role is accepted: **Member** (default) or **Guest**. Owner is not offered as a default; grant it through a group mapping instead. |
   | **Sync workspace profile names** | Off by default. Apply received names to this workspace's member profiles, without changing personal profiles or other workspaces. |
   | **Accept roles from SCIM** | Off by default. Accept the AppFlowy User extension's Member/Guest role as the baseline; mapped groups can grant stronger roles. |
   | **Group role mappings** | Optional. Map a SCIM group `displayName` (matched case-insensitively) or `externalId` (matched exactly) to Owner, Member, or Guest. A user in several mapped groups receives the strongest role. If a group matches both a display-name mapping and an external-ID mapping, the display-name mapping wins. |

   ![Add SCIM Connection form with a workspace, default role, and one group mapping](../asset/scim_add_connection.png)

5. Click **Create connection**. The **Copy your SCIM token** dialog shows the **Tenant URL** and the **Secret token**, which starts with `scim_` (the token is redacted in the screenshot below; the console displays it in full).

   ![Copy your SCIM token dialog](../asset/scim_token_dialog.png)

> **The static token is shown only once.** If your provider uses it, copy it now and rotate it before it expires in 90 days. AppFlowy stores only a hash. On compatible builds, Entra can [request short-lived tokens](ENTRA_SCIM_OPERATIONS.md#2-choose-a-renewal-method) using a dedicated client secret or workload identity.

The new connection appears in the **SCIM Connections** table with its default role, mapping count, managed-user settings, and status. See [managed names and direct roles](SCIM_OPERATIONS.md#enable-managed-names-and-direct-roles) for the current controls and precedence. The **Token expires** and **Created** columns are further right; scroll the table if the window is narrow.

![SCIM Connections table with one enabled connection](../asset/scim_connections_table.png)

The administrator account and the workspace owner cannot be provisioned through SCIM. Do not include them in the IdP's assignment.

### Can each Okta tenant have its own SCIM connection to the same workspace?

Yes. Create a connection for each tenant and choose the same workspace. Each tenant uses its own secret token and manages its own groups. Only connect directories you trust to manage access to that workspace.

See the [two-connection walkthrough](SCIM_DEMO.md#7-connect-two-apps-to-one-workspace) for an example using two Entra applications. Configure [Okta sign-in](AUTHENTICATION.md#can-one-self-hosted-appflowy-instance-use-three-okta-tenants-at-the-same-time) separately.

## Step 3: Configure the identity provider

Enter these values in the IdP's automatic provisioning settings.

| Setting | Value |
| --- | --- |
| SCIM base URL / Tenant URL | `https://your-domain/scim/v2` |
| Authentication | HTTP header / bearer token |
| Authorization header | `Bearer <secret token>` |
| Unique user identifier | `userName`, set to the user's email address |

Enable creating users, updating user attributes, deactivating users, and pushing groups and group memberships. Scope provisioning to assigned users and groups: synchronizing an entire directory provisions every account against the licensed seat count.

### Attribute mapping

Map only the supported attributes below. Unsupported attributes return a SCIM
error; remove them from the provider mapping. Deploy matching Cloud and Admin
versions before enabling the optional managed-user policies.

| SCIM attribute | Notes |
| --- | --- |
| `userName` | Required sign-in email. Fixed by default. An operator can authorize one directory to [change a sign-in email](SCIM_OPERATIONS.md#change-a-sign-in-email). |
| `displayName` | Stored independently of structured `name`. Optionally applied to this workspace's member profile through **Sync workspace profile names**. |
| `name` | Stores `formatted`, `givenName`, `middleName`, `familyName`, `honorificPrefix`, and `honorificSuffix`. Used as the display-name fallback when workspace name sync is enabled. |
| `active` | `true` requests workspace activation; `false` removes workspace access. License capacity can delay activation. |
| `externalId` | Stable IdP identifier for matching. Required for a sign-in email change. |
| `emails` | Read-only projection of `userName`; `emails.value` can be used in an equality filter. |
| `title`, `locale`, `preferredLanguage`, `userType` | Stored and returned as directory attributes; they do not select workspace permissions. |
| `phoneNumbers` | Stores up to 32 entries with a nonempty `value`, optional `type`, and optional `primary`; at most one entry is primary. |
| Enterprise User extension | Stores `employeeNumber`, `department`, `division`, `organization`, `costCenter`, and `manager.value`. |
| AppFlowy workspace User extension | Optional `role` of `member` or `guest`, accepted only when **Accept roles from SCIM** is enabled. |
| Group `displayName` | The group name, also usable as a role-mapping key. |
| Group `members` | User resource IDs from this connection. Nested groups are not supported. |
| Group `externalId` | Optional stable identifier, also usable as a role-mapping key. |

The Enterprise User extension is
`urn:ietf:params:scim:schemas:extension:enterprise:2.0:User`. Its `manager.value`
must refer to another SCIM User in the same connection; it is not an email address
or an Entra object ID. The response derives `manager.$ref`; supplied read-only
`$ref` and `displayName` fields do not establish a manager relationship.

The new employee/profile string fields are limited to 1,024 UTF-8 bytes each.
These attributes round-trip through SCIM; they do not create an AppFlowy employee
People Directory or change access. `userType` does not map to AppFlowy Guest.

`PUT` replaces the supported profile attributes and clears omitted values,
including an omitted direct role. Use `PATCH` for individual changes. For a complex value, both `add` and
`replace` update the supplied subattributes and preserve omitted siblings.
`remove` or `null` clears the selected attribute or parent object. Phone arrays support whole-array
add/replace/remove and removal filtered by `value eq` or `type eq`; filtered phone
replacement is unsupported.

For the AppFlowy role extension, name-policy behavior, and role precedence, see
[managed names and direct roles](SCIM_OPERATIONS.md#enable-managed-names-and-direct-roles).
Inspect your installed server's discovery output at
`https://your-domain/scim/v2/Schemas` before configuring a provider.

### Microsoft Entra ID

For current portal screenshots, group-assignment requirements, and a lifecycle
verification checklist, see the [Entra walkthrough](ENTRA_SCIM_AUTO_SYNC.md).

1. In **Enterprise applications**, open your AppFlowy application and go to **Provisioning**.
2. Select **New configuration**. In the legacy view, set **Provisioning Mode** to **Automatic** and expand **Admin Credentials**; follow the new-experience link if shown.
3. Choose **Bearer authentication**, enter the **Tenant URL** and **Secret token**, then select **Test connection** and create/save after success. Entra probes `/Users` and `/Groups` with a filter for a random value and expects an empty list. The HTTPS endpoint must be reachable from the provisioning service.
4. Under **Attribute mapping** / **Mappings**, keep `userName` as the matching attribute (mapped from `userPrincipalName` or `mail`, whichever is the AppFlowy sign-in email), map `displayName`, `active`, and `externalId`, and delete unsupported or read-only mappings. Enable Group provisioning with `displayName`, `members`, and `externalId`.
5. Keep **Scope** at **Sync only assigned users and groups**, assign the test users and groups, then **Start provisioning** (or set **Provisioning Status** to **On** in the legacy view). Group-based application assignment requires Entra ID P1/P2 and uses direct memberships.

For Microsoft's SCIM-compatible PATCH behavior, including member removal and
boolean `active` updates, use
`https://your-domain/scim/v2?aadOptscim062020` as the Tenant URL. This flag does not
apply to **Provision on demand**; verify those changes through scheduled
provisioning. See [Microsoft's compatibility guidance](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility).

### Okta

1. In your Okta app integration, open the **Provisioning** tab and click **Configure API Integration**.
2. Enable API integration. Set **SCIM connector base URL** to the Tenant URL, **Unique identifier field for users** to `userName`, and **Authentication Mode** to **HTTP Header** with the secret token. Click **Test API Credentials**, then **Save**.
3. Under **Provisioning → To App**, enable **Create Users**, **Update User Attributes**, and **Deactivate Users**.
4. Assign a single test user first, then the remaining users, and use **Push Groups** to send groups.

### Authentik

1. Create a **SCIM provider** with the Tenant URL (`https://your-domain/scim/v2`, path included) as its URL and the secret token as its token. Use Authentik `2026.5.6` or later, which sends RFC-shaped group member removals.
2. Attach the provider to your application as a **backchannel provider**.
3. Bind a policy or group to the application to select the users to synchronize, and set the provider's group filters to the groups to push.
4. Run a sync from the provider page and confirm that the task finishes without warnings. If Authentik runs on the same host as AppFlowy, its containers must resolve your public hostname over HTTPS and trust your certificate (**Verify SCIM server's certificates** is on by default).

## How provisioning works

- **New users** receive an AppFlowy account and join the connection's workspace at the effective role. An existing account with the same email address is reused rather than duplicated.
- **Seat limits apply.** When activation would exceed licensed capacity, AppFlowy accepts a visible SCIM User record but grants no new access. Admin shows **Waiting for seats**. Apply the upgraded license and activation retries automatically; freeing a seat also allows a background retry. Deactivating or deleting the waiting User cancels the request. See the [illustrated seat-recovery walkthrough](AUTHENTIK_AUTO_SYNC.md#when-your-license-runs-out-of-seats).
- **Deactivating a user** (`active: false`) withdraws that connection's access. If another connection still grants access to the same workspace, the user keeps their membership and AppFlowy recalculates their role. When the last grant ends, AppFlowy removes workspace access and releases any capacity the account no longer needs. If no other workspace remains, a durable authentication update bans the account; after it completes, new sign-ins and session refresh are refused. An existing access token can remain valid until expiry (up to `GOTRUE_JWT_EXP`, 7 days in the template), but cannot restore removed workspace permissions. A user who keeps another workspace is not banned. Reactivation restores membership at the current effective role, using an accepted direct role or the default as the baseline and applying the remaining group mappings. Direct shares and space ownership removed during offboarding are not promised to return. Admin account deletion is a separate workflow; do not use it to move a user between groups.
- **Deleting a user through SCIM** removes that connection’s SCIM record. The same [offboarding rules](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion) apply as for deactivation. The AppFlowy account itself is retained. A later re-provision creates a new SCIM resource ID.
- **Group membership** in a mapped group grants at least the mapped role. Removing a user from a mapped group, renaming or deleting a mapped group, or changing the connection's mappings recomputes the user's role. Unmapped groups do not change roles but remain available as workspace groups for space and page permissions. A background worker applies role changes within a few seconds.
- **Moving between groups** retains the user account and existing documents. Change the two memberships, keep the user in provisioning scope, and verify the old and new space grants. By default, a Member connection default cannot be downgraded by a Guest group mapping. When direct SCIM roles are enabled, an explicit Member/Guest role replaces that baseline; mapped groups can still elevate it. See [Entra roles, group moves, and data retention](ENTRA_SCIM_AUTO_SYNC.md#step-7-understand-the-role-and-permission-mapping).
- **Display names** are stored on the connection's SCIM user record. Enable **Sync workspace profile names** to also apply them to this workspace's member profile. The global personal profile remains independent. See [managed-name behavior](SCIM_OPERATIONS.md#enable-managed-names-and-direct-roles).
- **System administrators** and the workspace owner cannot be managed through SCIM.
- **Email addresses** are trimmed and lowercased before matching.

## Sign-in for provisioned users

SCIM does not authenticate. A provisioned user signs in with the same email address through a configured method:

- **OIDC / OAuth** and **LDAP** resolve the account by email, so the user lands in the SCIM workspace with the provisioned role and no additional seat is consumed.
- **SAML** can use the original SCIM account through opt-in [SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md). An administrator selects the trusted provider on the SCIM connection; the first eligible sign-in matches within that connection, then saves the provider and subject against the original account. This feature is unreleased and requires coordinated Cloud, GoTrue, and Admin Frontend upgrades. Older images and unlinked providers retain separate-provider accounts. Do not rely on the same email alone to join them or delete a provisioned account to fix a duplicate.
- **Continue with email** is available by default. If a [managed domain](MANAGED_DOMAINS.md) requires SAML, employees must use the selected provider.

## Supported SCIM 2.0 surface

| Resource | Operations |
| --- | --- |
| `/Users` | `GET` (list), `POST`, `GET /{id}`, `PUT /{id}`, `PATCH /{id}`, `DELETE /{id}` |
| `/Groups` | `GET` (list), `POST`, `GET /{id}`, `PUT /{id}`, `PATCH /{id}`, `DELETE /{id}` |
| `/ServiceProviderConfig`, `/ResourceTypes`, `/Schemas` | `GET` (anonymous discovery) |

- Filters support one `eq` comparison: `userName`, `externalId`, `name.givenName`, `name.familyName`, or `emails.value` for users; `displayName` for groups. User names/emails compare case-insensitively; `externalId` compares exactly. Other operators return `400 invalidFilter`. Results remain scoped to SCIM-managed users in this connection.
- Lists paginate with `startIndex` and `count` (default 100, maximum 200). Pass `excludedAttributes=members` when listing groups without membership data.
- Request bodies use `Content-Type: application/scim+json` and are limited to 256 KiB.
- `/Bulk`, ETags, and nested groups are not implemented.

On compatible builds, the separate [Entra token endpoint](ENTRA_SCIM_OPERATIONS.md#4-test-the-connection) accepts OAuth requests at `POST /scim/v2/token`. Use the Tenant URL ending in `/scim/v2` for provisioning.

## Managing connections

Use the **Actions** menu on the **SCIM Connections** table.

![Actions menu on a SCIM connection row](../asset/scim_actions_menu.png)

- **Disable / Enable** pauses or resumes incoming provisioning. While disabled, the IdP receives `401`; disabling alone does not revoke existing users' access. Reconciliation of previously accepted changes continues. Disable a connection only before the IdP holds the token or during planned maintenance, because Entra and Okta record the `401` responses as credential failures.
- **Edit connection** changes the label, default role, group mappings, or managed-user policies. Role changes are applied to existing users automatically. Enabling workspace name sync queues existing users; disabling it retains their current name overrides and stops future directory writes.
- **SAML identity linking** (unreleased) connects the directory to a trusted SAML provider and offers a preview before repairing an eligible empty duplicate. It preserves the canonical account and grants no new permissions. See [setup and upgrade requirements](SCIM_SAML_ACCOUNT_LINKING.md).
- **Rotate token** issues a new token and shows it once. The old token stops working immediately, so update the IdP straight away. In Authentik, update the existing provider's token rather than recreating the provider; a recreated provider forgets its remote IDs and attempts to create duplicates.
- **Delete connection** succeeds only after the IdP has deleted every SCIM user and group for the connection and the background role reconciliation for it has finished. Deactivating users is not sufficient. A successful deletion permanently revokes the token.

The date in **Token expires** always applies to the static token.

- With only a static token, **Status** shows **Token expiring soon** during the last 14 days. **Token expired** takes precedence over **Disabled**.
- When Cloud is configured for automatic renewal, **Status** shows **Enabled** or **Disabled**. Static token warnings appear under **Token expires**. To verify renewal, [check a scheduled change after the first hour](SCIM_DEMO.md#verify-renewal-after-an-hour).

## Verify the setup

Work through these checks in order after Step 3. Use a dedicated test identity on your own domain, never an employee's address or the administrator account: the test user consumes a seat while active, and deactivating it blocks that identity's sign-in.

### 1. Token smoke test

Store the token once in a curl configuration file so that it never appears in shell history or process lists, then list users.

```bash
printf 'SCIM token: '; IFS= read -rs SCIM_TOKEN; echo
( umask 077; printf 'header = "Authorization: Bearer %s"\n' "$SCIM_TOKEN" > "$HOME/.scim-curl.cfg" )
unset SCIM_TOKEN

curl -sS --include -K "$HOME/.scim-curl.cfg" -H 'Accept: application/scim+json' \
  'https://your-domain/scim/v2/Users?count=1'
```

Expect `200` with a `ListResponse` whose `totalResults` is `0` on a fresh connection. A `401` means the token was mistyped, rotated, or expired, or the connection is disabled. Delete the file when you have finished:

```bash
rm -f "$HOME/.scim-curl.cfg"
```

### 2. IdP connection test

Run the test in your IdP: **Test Connection** in Entra, **Test API Credentials** in Okta, or a sync in Authentik. Authentik fetches `ServiceProviderConfig` first. Entra sends a filtered `GET /Users` (and `/Groups`) for a random GUID, and Okta sends `GET /Users?startIndex=1&count=2` followed by `GET /Groups?startIndex=1&count=100`; the token smoke test has already exercised that path. An SSL or "unable to connect" error at this stage means the certificate is not publicly trusted or the host is unreachable from the internet, even though the curl checks passed from inside your network.

### 3. Provision one user

Assign the test identity to the application in the IdP and wait for the sync. If the IdP is not ready, simulate it by creating the user directly:

```bash
curl -sS --include -K "$HOME/.scim-curl.cfg" -X POST \
  -H 'Content-Type: application/scim+json' \
  -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"scim-test@your-domain","displayName":"SCIM Test","active":true}' \
  https://your-domain/scim/v2/Users
```

Expect `201 Created`, a `Location` header of `/scim/v2/Users/<id>`, and a body with the lowercased `userName`, `"active":true`, and `emails[0].value` equal to the `userName`. Note the `id`. The lookup that the IdP performs before every create must now find the user:

```bash
curl -sS -K "$HOME/.scim-curl.cfg" \
  'https://your-domain/scim/v2/Users?filter=userName%20eq%20%22scim-test%40your-domain%22'
```

Expect `"totalResults":1`. A user created by the IdP must also be deactivated and deleted through the IdP; a change made with curl is reverted on the IdP's next cycle.

| Create response | Cause |
| --- | --- |
| `409` with `scimType: uniqueness` | The `userName` is already provisioned on this connection. |
| `201`/`200` with `X-AppFlowy-Provisioning-State: waiting_for_seat` | User record accepted; activation waits for capacity. `active` reflects access granted by this connection. It is `false` for a first activation that is still waiting, even if another connection already grants access. |
| `409` with a license message | A non-activation license conflict, or an older server without automatic seat recovery. Check the installed version and license. |
| `403` | The email belongs to a system administrator or to the workspace owner. |
| `400 invalidValue` naming an attribute | The IdP maps an attribute that AppFlowy does not store. |

### 4. Confirm workspace membership

Sign in to AppFlowy Web as an owner of the connection's workspace and open **Settings → People → Members**. The test user is listed with the connection's default role as soon as the `201` is returned. Guests are hidden from this list; for a Guest default, use the **Guests** tab on the **Users** page in the Admin console instead. Only role changes driven by group mappings are applied asynchronously, so if the role looks wrong immediately after a group push, wait a few seconds and reopen the page.

The server log records each provisioned user:

```bash
docker compose logs --since 1h appflowy_cloud | grep -Ei 'SCIM|directory'
```

Expect lines such as `SCIM provisioned user uid=<n> into workspace=<id> as Member`, and none containing `SCIM entitlement check failed`, `SCIM auth: failed to resolve connection by token hash`, or `SCIM internal error`. Nginx access logs are intentionally silent for `/scim`.

### 5. Push one group and a role mapping

Use a group name that no real IdP group will ever have, for example `scim-smoke-test`. In the console, choose **Edit connection** and map `scim-smoke-test` to **Owner** for the duration of the test. Then push the group from the IdP with the test user as its member, or simulate it:

```bash
curl -sS --include -K "$HOME/.scim-curl.cfg" -X POST \
  -H 'Content-Type: application/scim+json' \
  -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:Group"],"displayName":"scim-smoke-test","members":[{"value":"<user id from step 3>"}]}' \
  https://your-domain/scim/v2/Groups
```

Expect `201 Created` and a `Location` header of `/scim/v2/Groups/<id>`. Within a few seconds the member list shows the test user as **Owner**, the log contains `SCIM recalculated role for uid=<n> in workspace=<id> to Owner`, and **Settings → People → Groups** lists the group. A `404` means a member value is not a user of this connection; a value that is not a UUID returns `400 invalidValue`. If the role never changes, either the mapping key does not match (display names match case-insensitively, external IDs exactly) or the reconciliation worker is failing; see the counters under **9. Ongoing checks → Worker health**.

Other owners cannot remove an Owner from the workspace in AppFlowy Web. Only SCIM can demote or remove the test user, which the next steps do.

### 6. Deactivate, reactivate, delete

Unassign the test user in the IdP (Entra and Okta send `active: false`), or simulate it:

```bash
curl -sS --include -K "$HOME/.scim-curl.cfg" -X PATCH \
  -H 'Content-Type: application/scim+json' \
  -d '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"replace","path":"active","value":false}]}' \
  https://your-domain/scim/v2/Users/<user id>
```

Expect `200` with `"active":false`. The member row disappears, the seat is released, and the filtered lookup from step 3 still returns the user with `active:false`, so that the IdP updates it rather than creating a duplicate.

Optionally reactivate with the same request and `"value":true`. Expect `200`, the row back at **Owner** because the group membership was retained, and the seat consumed again. Do this before deleting, because a deleted ID returns `404`.

Finally, delete the user through the IdP, or directly:

```bash
curl -sS --include -K "$HOME/.scim-curl.cfg" -X DELETE https://your-domain/scim/v2/Users/<user id>
```

Expect `204 No Content`. A `GET` of the same ID now returns `404`, and the filtered lookup returns `"totalResults":0`. Repeating the `DELETE` is harmless and returns `404`.

### 7. Clean up

1. Delete the smoke group through the IdP, or run `curl -sS --include -K "$HOME/.scim-curl.cfg" -X DELETE https://your-domain/scim/v2/Groups/<group id>` (expect `204`).
2. Choose **Edit connection** and remove the temporary `scim-smoke-test` mapping.
3. Remove the curl configuration file: `rm -f "$HOME/.scim-curl.cfg"`.
4. The AppFlowy account for the test identity is retained. To remove every trace, open **Users** in the Admin console, search for the email, and choose **Delete User**.

### 8. Confirm sign-in

Provision the test identity again through the IdP, then sign in at `https://your-domain/` through your configured method. For SAML, first configure the [trusted SCIM–SAML link](SCIM_SAML_ACCOUNT_LINKING.md). Confirm the original account ID, expected workspace role, and access to existing pages and databases. Sign-in must not create another user or consume another seat. If an older SAML attempt created an empty duplicate, use the linking guide's repair preview instead of deleting the provisioned account.

### 9. Ongoing checks

- **Group sync status.** In **SCIM Provisioning**, select the **SCIM groups** count beneath
  a connection name. The monitor shows **Synced**, **Pending**, **Retrying**, **Waiting for seats**, or
  **Needs attention**, with applied / eligible member counts. It refreshes every five seconds
  while open and visible. Synced covers the latest data AppFlowy has received, not changes
  still waiting in the IdP. **Last directory change** is not a successful-sync timestamp.
  Status checks are read-only. **Retry sync** explicitly reapplies the group's received
  name and queues membership work; it does not pull unsent changes from the IdP.
  Wait for **Synced** after **Sync requested**. If a missing group is recreated, review
  and reassign its space/page grants. Retry requires an enabled connection.
  This view requires matching Cloud and Admin versions with group monitoring and retry support.
  See the [screenshots, video, and status explanations](AUTHENTIK_AUTO_SYNC.md#watch-group-sync-status-in-admin).
  The [recovery walkthrough](AUTHENTIK_AUTO_SYNC.md#f-recover-a-group-with-retry-sync)
  shows Needs attention → Pending → Synced.
- **Static token expiry.** If your IdP uses a static token, set a reminder 14 days before the date in **Token expires**. After rotation the old token immediately returns `401`. Update the IdP and test the replacement. For Entra OAuth2, follow the [client secret rotation steps](ENTRA_SCIM_OPERATIONS.md#6-rotate-the-client-secret-or-switch-back).
- **Worker health.** The reconciliation worker exports counters that are not reachable through Nginx. Read them from inside the container:

  ```bash
  docker compose exec appflowy_cloud curl -s http://127.0.0.1:8000/metrics | grep '^directory_sync_'
  ```

  After a mapped-group change, `directory_sync_role_reconciliation_attempts_total` and `..._completions_total` grow by the number of affected users, while `..._failures_total` and `directory_sync_worker_errors_total` stay flat.
- **Logs.** Repeat the log check from step 4 after each IdP sync. Repeated warnings containing `will converge from durable retry state` mean the worker is retrying against a failing database, Redis, or GoTrue.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| IdP test returns `401` | Invalid credentials or disabled connection. | Check the connection status. For bearer authentication, check the static token and its expiry. For automatic renewal, [check the Entra settings](ENTRA_SCIM_OPERATIONS.md#5-investigate-a-warning). |
| IdP test returns `403` | The IdP used `http://` instead of `https://`, or the deployment is on the Free Tier. | Use the HTTPS Tenant URL, or upgrade to a Seed plan or higher. |
| IdP test returns `404` or `502` | The edge does not route `/scim` to AppFlowy Cloud. | Add the `/scim` location shown above and reload Nginx. |
| IdP test reports an SSL or connection error | The certificate is not publicly trusted, or the host is not reachable from the internet. | Install a CA-issued certificate and check DNS and firewall rules. |
| `409` when creating a user | Duplicate `userName`, or a license conflict on an older server. | Find the existing User by `userName`; upgrade the server for automatic seat recovery. |
| Admin shows Waiting for seats | An accepted activation needs license capacity. | Apply an upgraded license or free a seat. Background retries use the latest received directory state. |
| `400 invalidFilter` | The IdP used an unsupported filter. | Use one of the [supported equality filters](#supported-scim-20-surface); compound filters are not supported. |
| Provisioning fails on an attribute | The IdP maps an attribute that AppFlowy does not store. | Remove the attribute from the IdP mapping. |
| Users are provisioned but cannot sign in | SCIM does not authenticate. | Configure [OIDC](OIDC.md), [SAML](OKTA_SAML.md), or [LDAP](LDAP.md), and make sure the sign-in email matches `userName`. |
| Group roles are not applied | Groups are not pushed, or the mapping key does not match. | Enable group push in the IdP and check that the mapping uses the exact `externalId` or the group's display name. |
| Console refuses to delete the connection | SCIM users or groups still exist for it, or role reconciliation is still pending. | Have the IdP delete every user and group first (deactivation is not sufficient), then retry once the worker has caught up. |
| SCIM page missing in the Admin console | The deployment is on the Free Tier. | Upgrade to a Seed plan or higher. |
