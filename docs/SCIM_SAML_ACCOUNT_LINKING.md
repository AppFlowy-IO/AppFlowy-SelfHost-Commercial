# Use SAML sign-in with SCIM-provisioned accounts

[Documentation](README.md) / [Authentication](AUTHENTICATION.md) / [SCIM setup](SCIM.md)

SCIM creates the account and grants workspace access. Linking a trusted SAML
provider lets the employee sign in to that account and keep their existing
documents and permissions. Set up linking **before the first SAML test**.

To require SAML for an entire email domain, [set a domain policy](MANAGED_DOMAINS.md)
after testing the link. The policy controls how people sign in. It cannot
merge accounts or give someone access to a workspace.

Check that Cloud, GoTrue and Admin all support SCIM–SAML account linking.
Upgrade all three before enabling it. Older builds may create a separate
account even when the email addresses match.

Also upgrade the Backup service before exporting this schema: older Backup
builds reject its new authentication tables. Full backups retain the trust and
bindings; redacted exports intentionally remove them and need fresh directory
configuration. Do not downgrade GoTrue while linking is active. An older image
may start successfully while silently ignoring the SCIM sign-in requirement.

## In this guide

- [How matching works](#how-matching-works)
- [Set up the trusted connection](#set-up-the-trusted-connection)
- [Verify sign-in and permissions](#verify-sign-in-and-permissions)
- [Repair an existing empty duplicate](#repair-an-existing-empty-duplicate)
- [Troubleshooting](#troubleshooting)

## How matching works

An administrator explicitly connects one SCIM connection to a trusted SAML
provider. This allows the first SAML sign-in to match a provisioned account by
its unique email **within that connection**. It does not enable instance-wide
email matching for every identity provider.

After that match, GoTrue stores the SAML provider and subject against the existing
authentication account. It issues the session for that account's original UUID.
Later sign-ins use the saved binding. SAML does not recreate workspace membership,
change a workspace role, restore a removed share, or lift an administrator's ban.

Once linked, that provider requires an eligible SCIM account. Disabling the
connection or unlinking the provider leaves automatic account creation disabled.
Check eligibility before [requiring SAML for a domain](MANAGED_DOMAINS.md).

A workspace **Owner** can use linked SAML. The **primary owner** cannot use
that workspace as the basis for a linked sign-in. If they need the same
provider, provision them through it in another workspace. Adding a second
connection to the original workspace won’t help.

## Set up the trusted connection

1. **Configure SAML sign-in.** Follow the [Entra SAML guide](Entra_ID_SAML.md) or [SAML settings](docker-compose.md#saml)
   and register the IdP metadata under **Authentication → SAML SSO**. With the
   bundled proxy, use these AppFlowy URLs at the IdP:

   | IdP setting | AppFlowy value |
   | --- | --- |
   | Identifier / Entity ID / Audience | `https://your-domain/gotrue/sso/saml/metadata` |
   | Reply URL / ACS URL | `https://your-domain/gotrue/sso/saml/acs` |

   Configure a stable SAML subject and an email claim that matches the user's
   SCIM `userName`. Keep the provider's signing certificate validation enabled.

2. **Provision a test user.** Follow [SCIM setup](SCIM.md) or the
   [Entra walkthrough](ENTRA_SCIM_AUTO_SYNC.md). Confirm that the user is active,
   has finished provisioning, and belongs to the expected workspace. A user
   waiting for a seat has not received workspace access.

3. **Link the connection.** Open **Authentication → SCIM Provisioning**, find the
   connection, and choose **⋯ → SAML identity linking**. Select the existing SAML
   provider by its issuer. Choose **Review change**, check the consent box, then
   **Confirm change**. Review the requirement to provision users through SCIM.
   Choose only a provider controlled by the same organization as the directory.

   <a href="assets/entra-id-saml/06-admin-scim-saml-trust.png"><img src="assets/entra-id-saml/06-admin-scim-saml-trust.png" alt="Admin SAML identity-linking review and explicit consent controls" width="640"></a>

   *Admin UI example: review the provider issuer and explicitly confirm trust for
   this SCIM connection. This example uses fixture data.*

4. **Test in a fresh browser session.** Sign in through SAML as the provisioned
   test user. Confirm the results below before assigning more people.

The trust is saved through the Admin console. There is no additional environment
switch for account linking. SAML itself still requires its normal GoTrue
configuration. If the console reports that GoTrue lacks support, upgrade GoTrue
before proceeding; restarting an older image does not add the feature.

## Verify sign-in and permissions

Use disposable test identities and record their account IDs before sign-in.
Check the same cases in AppFlowy Web and Desktop.

| Test | Expected result |
| --- | --- |
| Provision through SCIM, then sign in through SAML | Original authentication UUID and Cloud account; no extra user or seat |
| Open an existing document and database | Original workspace, pages, rows, and shares remain available |
| Sign out and sign in again | Same account and saved SAML binding |
| Sign in as someone not provisioned in the trusted connection | Sign-in refused; no new account or workspace |
| Sign in with a disabled or banned account | No access restored by SAML |
| Change a SCIM group or workspace role | Current permissions apply; sign-in does not restore old grants |
| Remove the user from one of two workspaces | Removed workspace is inaccessible; valid access elsewhere remains |
| Deactivate the user's last workspace membership | Removed content access stays denied; normal SCIM account-ban rules apply |
| Retry after a temporary authentication failure | Sign-in can recover without creating a duplicate account |

Check both visible navigation and a direct link to a restricted page. A hidden
sidebar entry alone does not prove that access is denied.

## Repair an existing empty duplicate

Older SAML sign-ins may have created a second GoTrue account with the same email
as a SCIM account. The repair workflow handles only an **authentication-only
orphan**: it must have no Cloud profile or AppFlowy data. It is not a general
account-merge tool.

1. Keep the canonical SCIM account, its workspace memberships, and its content.
2. Configure the trusted SCIM–SAML link described above.
3. Under **Repair an empty duplicate SAML account**, enter **User email** and
   choose **Check accounts**. This preview changes nothing.
4. Review the account IDs, workspace count, Cloud-profile status, and identity
   count. Confirm that the original SCIM account is retained. Stop if the preview
   reports another Cloud profile, data, ambiguous identities, or an ownership conflict.
5. Check the consent box and select **Confirm account repair**. The server checks eligibility again,
   binds the SAML identity to the canonical account, revokes the orphan's
   sessions, and retires its authentication row.
6. Sign out of the old session and start a new SAML sign-in. Verify the original
   account UUID, workspaces, content, role, and restricted-page access.

<a href="assets/entra-id-saml/08-repair-preview.png"><img src="assets/entra-id-saml/08-repair-preview.png" alt="Admin repair preview showing the SCIM account to preserve and an empty duplicate to retire" width="640"></a>

*Admin UI example: review the preserved SCIM account and empty duplicate before
confirming repair. This preview uses fixture data; it is not a live account migration.*

Do not delete the canonical user, recreate the SAML provider, or manually edit
authentication UUIDs. The workflow preserves the existing account and its
permissions; it does not combine content from two populated accounts. If both
accounts contain data or have Cloud profiles, stop and contact support for a
separate migration review.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Account-linking settings unavailable | Upgrade Cloud, GoTrue, and Admin Frontend together to builds containing this feature; check the paid authentication entitlement. |
| First SAML sign-in is refused | Confirm the trusted connection, successful active SCIM provisioning, matching email claim, seat availability, and account status. |
| Same email appears more than once | Run the repair preview. Proceed only for an eligible authentication-only orphan. |
| Repair preview refuses the account | Preserve both accounts and review the reported conflict. Do not bypass the checks with SQL or deletion. |
| User signs in but cannot open a space | Inspect current SCIM membership, workspace role, group grants, and direct shares. Linking does not grant content access. |
| SAML provider creation shows an internal error, then retry reports a duplicate | Upgrade to a Cloud build containing the separate SAML provider-response parsing fix, then refresh the existing provider list. Preserve the provider. This fix alone does not enable account linking. |

For an unresolved failure, collect the failing action, timestamp, request ID, and
sanitized Cloud/GoTrue errors. Keep passwords, private keys, tokens, and complete
SAML assertions out of the report.
