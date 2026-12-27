# Authentication

[Documentation](README.md)

Follow the [authentication guide](https://appflowy.com/docs/Authentication) to set up authentication.

For this repository's environment variables and Docker Compose steps, see [OAuth providers](docker-compose.md#oauth-providers).

To control who can create an account, use the domain blocklist or signup whitelist.
To limit existing accounts and new sign-ins to specific networks, use IP restrictions.
See [Registration and sign-in rules](USER_ACCESS.md) for the Compose setup and examples.

Use the [documentation index](README.md) for deployment and feature guides. For
provisioning, start with [SCIM setup](SCIM.md), then use [SCIM operations](SCIM_OPERATIONS.md)
for roles, user moves, offboarding, and recovery.

## Enterprise identity

These features are configured through the Admin console under **Authentication** and require a Seed plan or higher:

- SAML SSO — sign in through [Microsoft Entra ID](Entra_ID_SAML.md), [Okta](OKTA_SAML.md), or another SAML 2.0 identity provider.
- [Managed domains](MANAGED_DOMAINS.md) — verify a domain, offer or require SAML providers, limit sessions, sign people out and control workspace creation.
- [OIDC / OAuth](OIDC.md) — sign in through any OpenID Connect or OAuth 2.0 identity provider registered at runtime.
- [LDAP](LDAP.md) — sign in with credentials from an LDAP directory such as Active Directory or OpenLDAP, with optional automatic provisioning.
- [SCIM Provisioning](SCIM.md) — provision and deprovision users and groups from the identity provider. SCIM does not sign users in; pair it with SAML, OIDC, or LDAP.

If SCIM creates your accounts, configure [SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md)
**before the first SAML test**. This lets employees sign in to their existing
accounts. Older builds and providers without a trusted connection can create a
separate account even when the email matches.

The SCIM, OIDC, and LDAP guides each include a **Verify the setup** section followed by troubleshooting. Run the verification after configuring the method and again after upgrades.

To see group membership sync in action, use the illustrated
[Authentik auto-sync walkthrough](AUTHENTIK_AUTO_SYNC.md), including videos of member
addition, member removal, and assigning the synced group to a space.

For an on-premises Windows Server directory, follow the
[AD-to-SCIM walkthrough](AD_SCIM_AUTO_SYNC.md), which also distinguishes Microsoft
Entra ID and explains when a separate connector is needed. For Entra as the SCIM
provider, use the [Entra automatic-sync walkthrough](ENTRA_SCIM_AUTO_SYNC.md),
including group moves, workspace-role mappings, and space-permission checks.

### Can one self-hosted AppFlowy instance use three Okta tenants at the same time?

Yes. On the Seed plan or higher, register one sign-in provider per Okta tenant.
All three can be active together using OIDC, SAML, or a mix of both.

- **OIDC.** Under **Authentication → OIDC / OAuth**, add each tenant with its own issuer URL,
  client credentials, and unique identifier. Give each provider a name users will recognize.
  Register the same callback URL, `https://<appflowy-host>/gotrue/callback`, in each Okta OIDC
  application. Users choose their tenant by name, even if the tenants share an email domain. [OIDC setup](OIDC.md)
- **SAML.** Register each tenant's SAML metadata under **Authentication → SAML SSO**. For a shared
  email domain, [verify the domain](MANAGED_DOMAINS.md) and choose the providers to offer.
  In the provider forms, enter that domain only once. Clients without the provider chooser
  use the required provider, or the first one selected if SAML is optional. [Okta SAML setup](OKTA_SAML.md)

If the same email address appears in two tenants, OIDC can link the verified identities to one
AppFlowy account. SAML normally keeps a separate account per provider. The opt-in
[SCIM–SAML trust](SCIM_SAML_ACCOUNT_LINKING.md) can bind an eligible provisioned account to a
trusted provider; matching is limited to the configured directory connection.

For adding and removing users, see [SCIM provisioning with multiple Okta tenants](SCIM.md#can-each-okta-tenant-have-its-own-scim-connection-to-the-same-workspace).

### Example identity provider: Authentik

The guides use [Authentik](https://goauthentik.io/) as the worked example because it offers OIDC, SAML, and SCIM from one self-hosted product. For SAML, create a **SAML Provider** whose **ACS URL** is `https://your-domain/gotrue/sso/saml/acs` and whose **Audience** is `https://your-domain/gotrue/sso/saml/metadata`, assign it to an application, and register the provider's metadata URL in the console under **Authentication → SAML SSO**.

![Authentik SAML provider overview showing the ACS URL, audience, and metadata endpoints](../asset/authentik_saml_provider.png)

The screenshot was taken against a development deployment; yours shows your own hostnames.

## Notes that apply to every method

- **Sign-in methods are additive by default.** To require a specific SAML provider for employees, [verify their email domain and set a sign-in policy](MANAGED_DOMAINS.md). The policy applies to the exact domain across workspaces. Instance administrators are exempt.
- **Sign out without removing access.** You can [end sessions on every device](MANAGED_DOMAINS.md#5-sign-people-out-on-all-devices) for one employee or a verified domain. Users can sign in again and keep their memberships.
- **Account matching.** OIDC and LDAP sign-ins resolve the existing account with the same email, including accounts created by SCIM. With the `deploy.env` default of `GOTRUE_MAILER_AUTOCONFIRM=false`, the OIDC provider must report the email as verified. Otherwise the authentication service creates a separate, unconfirmed account and rejects the sign-in. See [OIDC account matching](OIDC.md#step-3-sign-in). SAML uses a separate account per provider unless [SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md) is available and explicitly configured. Verify that sign-in returns the original provisioned account, its workspaces, and its current permissions.
- **Session validity and workspace access are separate.** SCIM deactivation withdraws that connection’s grant and preserves the account and content. If another connection still grants access, the user keeps their membership. When the last grant ends, AppFlowy removes workspace access, including access through existing document subscriptions. When no other workspace remains, AppFlowy's durable authentication update bans the account, blocking new sign-in and refresh after that update completes. A current JWT can remain cryptographically valid until `GOTRUE_JWT_EXP` (7 days in the template); that does not restore removed workspace permissions. When another workspace remains, its sign-in, refresh, and authorized access remain usable. SCIM is not a blanket global logout. Do not delete an account to move a user or as a logout workaround. See [SCIM lifecycle and offboarding checks](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion). Disabling an OIDC/LDAP provider or a SCIM connection is different from deactivating a SCIM user and does not revoke existing workspace access.
- **Check policies before downgrading to Community.** Paid features remain available during any [signed grace period](LICENSE_QA.md#12-what-happens-when-the-license-expires). When paid access ends, existing [managed domain policies](MANAGED_DOMAINS.md#recover-access) stay in effect. You can still remove a domain or sign people out.
  - The SCIM, OIDC and LDAP pages disappear. SCIM requests to `/Users` and `/Groups` return `403`. Anonymous discovery endpoints still answer.
  - AppFlowy stops advertising paid providers. GoTrue’s own `/gotrue/authorize` and SAML endpoints can still accept bookmarked URLs for enabled providers, subject to domain policies.
  - Track license, SCIM token and provider secret expirations together. Manual SCIM tokens last 90 days and the console warns during the last 14.
- **Secret rotation.** Rotating `GOTRUE_JWT_SECRET` invalidates every issued access token (clients that still hold a refresh token obtain a new access token without signing in again) and, unless `APPFLOWY_LDAP_SECRET_KEY` is set, makes every stored LDAP bind password unreadable. OIDC client secrets are stored by the authentication service, in plaintext unless its `GOTRUE_SECURITY_DB_ENCRYPTION_*` settings are configured, and are unaffected by the rotation. SCIM tokens are stored as hashes and are unaffected. After any rotation, or a database restore onto new secrets, run **Test connection** on every LDAP connection and repeat the OIDC and SCIM verification steps.
- **Multiple replicas.** The LDAP rate limiter and AppFlowy's sign-in provider list cache (30-second TTL) are per `appflowy_cloud` process, and the authentication service caches each OIDC issuer's discovery document per process for an hour. SCIM state is stored in the database and is safe across replicas.
