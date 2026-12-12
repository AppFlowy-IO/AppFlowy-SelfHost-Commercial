# Authentication

[Documentation](README.md)

Follow the [authentication guide](https://appflowy.com/docs/Authentication) to set up authentication.

For this repository's environment variables and Docker Compose steps, see [OAuth providers](docker-compose.md#oauth-providers).

Use the [documentation index](README.md) for deployment and feature guides. For
provisioning, start with [SCIM setup](SCIM.md), then use [SCIM operations](SCIM_OPERATIONS.md)
for roles, user moves, offboarding, and recovery.

## Enterprise identity

These features are configured through the Admin console under **Authentication** and require a Seed plan or higher:

- SAML SSO — sign in through [Microsoft Entra ID](Entra_ID_SAML.md), [Okta](OKTA_SAML.md), or another SAML 2.0 identity provider.
- [OIDC / OAuth](OIDC.md) — sign in through any OpenID Connect or OAuth 2.0 identity provider registered at runtime.
- [LDAP](LDAP.md) — sign in with credentials from an LDAP directory such as Active Directory or OpenLDAP, with optional automatic provisioning.
- [SCIM Provisioning](SCIM.md) — provision and deprovision users and groups from the identity provider. SCIM does not sign users in; pair it with SAML, OIDC, or LDAP.

To use SAML with an existing SCIM account, follow
[SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md). It describes the opt-in
trust, coordinated upgrade requirements, and repair of an empty duplicate account.
The linking feature is unreleased; older images keep the separate-account behavior.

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
- **SAML.** Register each tenant's SAML metadata under **Authentication → SAML SSO**. When users
  start in AppFlowy, their email domain selects the tenant, and each domain can map to only
  one provider. If tenants share a domain, users can launch AppFlowy from the app tile in their
  own Okta dashboard. [Okta SAML setup](OKTA_SAML.md)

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

- **Sign-in methods are additive.** **Continue with email** is always offered on the sign-in page alongside the configured providers, and provisioned accounts can use it. Restricting a deployment to a single sign-in method is not supported; AppFlowy does not expose the authentication service's switch for disabling email sign-in.
- **Account matching.** OIDC and LDAP sign-ins resolve the existing account with the same email, including accounts created by SCIM. For OIDC this holds when the identity provider reports the email as verified or `GOTRUE_MAILER_AUTOCONFIRM=true` (the template default); otherwise the authentication service creates a separate, unconfirmed account and rejects the sign-in. SAML uses a separate account per provider unless [SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md) is available and explicitly configured. Verify that sign-in returns the original provisioned account, its workspaces, and its current permissions.
- **Session validity and workspace access are separate.** SCIM deactivation withdraws that connection’s grant and preserves the account and content. If another connection still grants access, the user keeps their membership. When the last grant ends, AppFlowy removes workspace access, including access through existing document subscriptions. When no other workspace remains, AppFlowy's durable authentication update bans the account, blocking new sign-in and refresh after that update completes. A current JWT can remain cryptographically valid until `GOTRUE_JWT_EXP` (7 days in the template); that does not restore removed workspace permissions. When another workspace remains, its sign-in, refresh, and authorized access remain usable. SCIM is not a blanket global logout. Do not delete an account to move a user or as a logout workaround. See [SCIM lifecycle and offboarding checks](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion). Disabling an OIDC/LDAP provider or a SCIM connection is different from deactivating a SCIM user and does not revoke existing workspace access.
- **A downgrade to Community disables all three at once.** Paid features remain available through any [signed grace period](LICENSE_QA.md#12-what-happens-when-the-license-expires). When paid access ends, the SCIM, OIDC, and LDAP pages disappear from the console, SCIM requests to `/Users` and `/Groups` are refused with `403` (`SCIM provisioning requires a paid self-hosted plan`; the anonymous discovery endpoints keep answering), and AppFlowy stops advertising the providers as soon as the license check reports the downgrade, so they vanish from the sign-in page the next time it loads. The authentication service's own `/gotrue/authorize` and SAML endpoints are not license-aware, so a bookmarked provider URL keeps working until the provider is disabled or deleted. Put the license expiry on the same calendar as the SCIM token (valid for 90 days; the console warns during the last 14) and the IdP client secret expiries.
- **Secret rotation.** Rotating `GOTRUE_JWT_SECRET` invalidates every issued access token (clients that still hold a refresh token obtain a new access token without signing in again) and, unless `APPFLOWY_LDAP_SECRET_KEY` is set, makes every stored LDAP bind password unreadable. OIDC client secrets are stored by the authentication service, in plaintext unless its `GOTRUE_SECURITY_DB_ENCRYPTION_*` settings are configured, and are unaffected by the rotation. SCIM tokens are stored as hashes and are unaffected. After any rotation, or a database restore onto new secrets, run **Test connection** on every LDAP connection and repeat the OIDC and SCIM verification steps.
- **Multiple replicas.** The LDAP rate limiter and AppFlowy's sign-in provider list cache (30-second TTL) are per `appflowy_cloud` process, and the authentication service caches each OIDC issuer's discovery document per process for an hour. SCIM state is stored in the database and is safe across replicas.
