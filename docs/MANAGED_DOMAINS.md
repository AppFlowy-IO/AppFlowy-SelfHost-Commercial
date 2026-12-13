# Manage sign-in and workspace creation by email domain

[Authentication](AUTHENTICATION.md) · [Microsoft Entra ID](Entra_ID_SAML.md) · [Okta](OKTA_SAML.md) · [SCIM](SCIM.md)

Suppose employees at `example.com` must sign in through Microsoft Entra ID every
eight hours. Contractors at `partners.example.com` should keep their current
sign-in options. Verify **example.com** and apply a policy to that exact domain.
Subdomains have their own settings.

## Before you start

- Use a paid self-hosted plan with authentication features. If you use AppFlowy
  Backup, upgrade it before Cloud so it can restore backups taken after the upgrade.
  Upgrade GoTrue, Cloud, Admin and Web to versions that include managed domains.
  Upgrade **every** replica before enforcing a policy. GoTrue's `/settings` should include
  `managed_domain_policy_version` of at least `1`.
- Keep an instance administrator signed in to the Admin console in another browser.
  Instance administrators are exempt so they can recover access. Workspace Owners
  follow the same rules as other employees.
- For SAML, [configure Entra](Entra_ID_SAML.md) or [Okta](OKTA_SAML.md) first.
  In the provider menu, choose **… → Test SSO login → Test in Browser**. Check
  **SSO Test Result** in Admin. Then sign in to AppFlowy Web as a regular employee
  and confirm the expected workspace opens.
  For SCIM accounts, check [account linking](SCIM_SAML_ACCOUNT_LINKING.md) separately.
  Choosing a provider for a domain doesn't merge accounts or grant membership.

## 1. Verify your domain

1. In AppFlowy Admin, open **Authentication → SAML SSO → Managed domains**.
2. Enter your company email domain, such as `example.com`, and select **Add domain**.
3. At your DNS provider, create a **TXT** record using the exact **Name** and **Value**
   shown in Admin. If your DNS provider appends `example.com` automatically, use
   `_appflowy-verify` for `example.com` or `_appflowy-verify.partners` for
   `partners.example.com`.
4. Select **Verify domain**. If verification fails, check the full record name and
   wait for DNS to update. Removing and adding the domain generates a new value.

Verification alone leaves sign-in and workspace creation unchanged.

## 2. Choose how employees sign in

Select **Edit policy**. Choose the SAML providers to offer and give each a distinct
public name, such as **Microsoft Entra ID** or **Okta**. You can select up to 16.

| What you want | What to choose |
| --- | --- |
| Let employees choose between Entra and Okta | Select both providers and **Any configured method**. In Web, employees choose SSO, enter their work email and select a provider. Other configured sign-in methods remain available. |
| Require Microsoft Entra ID | Choose **Require SAML via Microsoft Entra ID**. Only that provider can sign employees in, including employees who previously used email. |
| Set a session limit or restrict workspace creation without SAML | Leave the provider list empty and use **Any configured method**. |

For providers sharing a domain, enter the domain in the original provider form
only once. Leave that field empty for additional providers and select them here.
Clients that send only the domain use the required provider, or the first
selected provider when none is required.

## 3. Set session and workspace rules

- **Session duration in hours** — Enter `8` for the example. The limit runs from
  sign-in. Refreshing the session doesn't restart the clock. A shorter limit
  imposed by the sign-in provider still applies. Enter 1 to 4,320 hours, or
  leave the field blank to keep the default.
- **Allow only instance administrators to create workspaces for this domain** —
  Turn this on to prevent employees from creating new workspaces, including
  import destinations and automatic personal workspaces. Existing workspaces
  and memberships stay in place. Invite employees or provision them through
  SCIM so they have a workspace to open. This setting doesn't control who can
  create spaces inside a workspace.

Select **Review changes → Apply policy**. Changing the required provider or
session duration signs affected employees out on all devices. Announce the change
before saving. Test again as an employee and as a user from a different domain.

## 4. Sign people out on demand

| Who | Where in AppFlowy Admin |
| --- | --- |
| One active employee in a verified domain | **Users → … → Sign out on all devices** |
| Everyone in one verified domain, except instance administrators | **SAML SSO → Managed domains → Sign out everyone** |

Confirm the action. The next authenticated request needs a new login. An open
document connection can take a few seconds to close. People can sign in again
immediately under the current policy. For permanent offboarding, use
[SCIM deactivation](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion).

## Recover access

If the selected provider stops working, sign in to the Admin console as an
instance administrator. Choose **Any configured method**, review and apply the change.
Clear the provider selection if SAML is disabled. Remove a provider from managed
domains before deleting or disabling it. **Remove domain** removes the policy
and its verification, keeping accounts and workspaces intact. You can use it
even if your license has expired and editing is unavailable. Sessions that
already have an expiration date keep it. Remove enforced policies before
rolling back to an older GoTrue or Cloud.
