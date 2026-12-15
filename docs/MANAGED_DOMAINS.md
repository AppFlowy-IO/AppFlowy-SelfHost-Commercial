# Manage sign-in and workspace creation by email domain

[Authentication](AUTHENTICATION.md) · [Verify a domain](#1-verify-your-domain) · [Set a policy](#2-choose-how-employees-sign-in) · [Test access](#4-test-as-an-employee) · [Sign out](#5-sign-people-out-on-all-devices) · [Recover access](#recover-access)

Suppose employees at `example.com` must use Microsoft Entra ID. You want
AppFlowy sessions to last at most eight hours and only instance administrators
to create workspaces. Contractors at `partners.example.com` can keep their
current settings.

The policy applies across all workspaces to accounts whose email matches
the **exact domain**. It covers workspace Owners and users provisioned through
SCIM. Verify subdomains separately. **Instance administrators are exempt**
so they can recover access.

## Before you start

- Sign in to AppFlowy Admin as an instance administrator on a Seed plan or
  higher. Keep this session open in a separate browser for recovery.
- **Admin 0.22.8** includes these controls. Cloud and GoTrue also need
  managed-domain support. Check the [upgrade requirements](#upgrade-checklist)
  if **Managed domains** is missing or you can't save a policy.
- For SAML, configure [Microsoft Entra ID](Entra_ID_SAML.md) or [Okta](OKTA_SAML.md)
  and assign a test employee to the application. For session or workspace rules
  alone, skip the SAML steps.
- **If SCIM created the account**, [link the trusted SAML provider](SCIM_SAML_ACCOUNT_LINKING.md)
  before any SAML test. An email match alone can leave someone with a separate
  account. A linked provider requires eligible SCIM accounts. Unlinking it
  won’t turn automatic account creation back on.
- For each provider, open **Authentication → SAML SSO** in Admin. Select
  **… → Test SSO login → Test in Browser**. Check **SSO Test Result** and
  keep the result private.

## 1. Verify your domain

1. In AppFlowy Admin, open **Authentication → SAML SSO → Managed domains**.
2. Enter your email domain, such as `example.com`, and select **Add domain**.
3. At your DNS provider, create a **TXT** record. Copy the **Name** and **Value**
   from your own console. The screenshots use sample data.
4. Once the server can read the record, select **Verify domain**. Look for **Verified**.
   Verification alone leaves everyone's access unchanged.

<a href="assets/managed-domains/verify-domain.png"><img src="assets/managed-domains/verify-domain.png" alt="The Managed domains section below SSO Providers shows the TXT name, value and Verify domain button" width="800"></a>

If your DNS provider appends `.example.com`, enter only `_appflowy-verify` as
the name. If verification fails, replace `example.com` in
`dig +short TXT _appflowy-verify.example.com` with your domain. Run it with
the same DNS resolver as Cloud. Check the value and allow time for DNS to
update. Removing and re-adding a domain generates a new value.

## 2. Choose how employees sign in

Open **Edit policy**. Choose up to 16 SAML providers, starting with the default
for older clients. Give each a unique public name of 1–80 characters.

| Goal | Providers | Sign-in method |
| --- | --- | --- |
| Require Microsoft Entra ID | Select Microsoft Entra ID. Other selected providers can't sign employees in. | **Require SAML via Microsoft Entra ID** |
| Offer a choice of Entra or Okta | Select both. Other configured methods, including email, remain available. | **Any configured method** |
| Only limit sessions or workspace creation | Leave the list empty. | **Any configured method** |

When two providers share a domain, enter it under **Allowed Domains** on
just one provider. Select both in **Edit policy**. Each provider needs a
distinct SAML issuer (Entity ID). Reuse the provider if two apps share an issuer.

**Before requiring SAML**, check that affected employees have access to the
application. Test [employee sign-in](#4-test-as-an-employee) and open a known
document. To test both providers, select both and **Any configured method**,
then choose **Review changes → Apply policy**. Use the Web provider chooser
and a test employee for each provider. Each SCIM connection trusts one provider
at a time.

Check any dashboards using [delegated Entra access](DELEGATED_ACCESS.md).
Requiring SAML blocks delegated token exchange for those employees.

## 3. Set session and workspace rules

1. In **Session duration in hours**, enter `8`. Use a whole number from 1 to
   4,320 or leave it blank for the server default. The clock starts at sign-in.
   Refreshing a session doesn't restart it. A shorter provider limit still applies.
2. Invite or [provision](SCIM.md) employees into at least one workspace.
   Select **Allow only instance administrators to create workspaces for this domain**.
   This also prevents automatic personal workspaces and imports into new
   workspaces. People can still accept invitations and use existing workspaces.
   Space permissions inside each workspace stay the same.

<a href="assets/managed-domains/edit-policy.png"><img src="assets/managed-domains/edit-policy.png" alt="Two providers selected, with Microsoft Entra ID required, an eight-hour session limit and restricted workspace creation" width="520"></a>

**Notify employees before saving.** Setting, changing or clearing the required
provider or session duration signs affected employees out on all devices.
Changing only a display name or workspace creation setting keeps sessions open.

Select **Review changes**, check the domain and settings, then select
**Apply policy**. Refresh and confirm the saved settings.

<a href="assets/managed-domains/review-policy.png"><img src="assets/managed-domains/review-policy.png" alt="Review changes lists who must sign in again before you apply the policy" width="520"></a>

<a href="assets/managed-domains/applied-policy.png"><img src="assets/managed-domains/applied-policy.png" alt="Verified domain with Microsoft Entra ID required, an eight-hour session and restricted workspace creation" width="700"></a>

## 4. Test as an employee

In a private window, use a regular employee account. In AppFlowy Web, select
**Continue with SSO**, enter the work email and select **Continue**.

- **Required SAML** takes the employee to the required provider. Email, password
  and other providers can't start a session, even if their buttons are visible.
- **Optional SAML** with multiple providers lets the employee choose one in
  supported Web builds and select **Continue**. Older clients send only the
  domain and use the first selected provider.

**Web preview** — These screens require a Web build with managed-domain support.
The first shows what happens when an employee tries email or password sign-in.
The second shows a different policy with **Any configured method** selected.

| Entra required | Entra and Okta optional |
| --- | --- |
| <a href="assets/managed-domains/web-required-sso.png"><img src="assets/managed-domains/web-required-sso.png" alt="Web prompts the employee to continue with Microsoft Entra ID" width="360"></a> | <a href="assets/managed-domains/web-provider-choice.png"><img src="assets/managed-domains/web-provider-choice.png" alt="The SSO Login dialog lets the employee choose Microsoft Entra ID or Okta" width="360"></a> |

| Check the example policy | Expected result |
| --- | --- |
| Open a familiar document | Same workspace, content and permissions as before. |
| Create a workspace | The employee can't create one. An administrator can still invite them to another workspace. |
| Return after eight hours | AppFlowy needs a new session. Microsoft may sign the employee in automatically. See [Microsoft’s sign-in frequency settings](https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-session-lifetime). |
| Sign in as a contractor at `partners.example.com` | Their usual method still works unless the subdomain has its own policy. |

## 5. Sign people out on all devices

- **One employee** — In **Users**, find an active employee in a verified domain.
  Select **… → Sign out on all devices** and confirm with **Sign out**.
- **One domain** — In **SAML SSO → Managed domains**, select **Sign out everyone**
  beside the correct domain. Check the domain in the dialog before confirming.
  Instance administrators and people on other domains stay signed in.

<a href="assets/managed-domains/user-actions.png"><img src="assets/managed-domains/user-actions.png" alt="The Users menu for Alice with Sign out on all devices above Deactivate" width="800"></a>

| One employee | Everyone in the domain |
| --- | --- |
| <a href="assets/managed-domains/user-signout.png"><img src="assets/managed-domains/user-signout.png" alt="Confirm sign-out for Alice on all devices" width="350"></a> | <a href="assets/managed-domains/domain-signout.png"><img src="assets/managed-domains/domain-signout.png" alt="Confirm sign-out for example.com, with instance administrators exempt" width="350"></a> |

To test safely, sign the same test employee in on two devices and use the
individual action. Both devices need a new session on the next authenticated
request. Open documents can take a few seconds to disconnect. Other employees
stay signed in. If [audit logging](AUDIT.md) is enabled, select **All workspaces**
and look for `auth.domain.user_signed_out` or `auth.domain.signed_out`.

Signing out keeps accounts, memberships and content intact. People can sign
back in immediately. For offboarding, use [SCIM deactivation](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion).

## Recover access

- **Provider unavailable** — As an instance administrator, edit the policy.
  Select **Any configured method**, clear unavailable providers, review and
  apply. Confirm an alternative sign-in works. Remove a provider from every
  managed domain before disabling or deleting it.
- **Save or sign-in interrupted** — Refresh the domain settings before retrying
  a save. If a sign-in overlapped a policy change, start a fresh sign-in.
- **Stop managing a domain** — **Remove domain** clears verification and its
  policy. Accounts and workspaces remain. Existing session deadlines still
  apply. You can remove the domain even if paid access has expired.

## Upgrade checklist

1. [Back up the instance](BACKUP.md). Upgrade Backup before or with Cloud.
   [Match the Backup image](BACKUP.md#choose-the-backup-image) to your Cloud
   release and PostgreSQL major version.
2. Upgrade GoTrue first. The AppFlowy image runs database migrations on
   startup. Check its logs for `GoTrue database migrations complete.` before
   upgrading Cloud.
3. With the bundled proxy, open `https://your-domain/gotrue/settings`. Check
   that `managed_domain_policy_version` is at least `1`. For [SAML](docker-compose.md#saml),
   also check that `saml_enabled` is `true`.
4. Upgrade Cloud and Admin. Check **every replica** before enforcement.
   Open **Authentication → SAML SSO** and confirm that **Managed domains**
   appears. Test a fresh employee sign-in. For the provider chooser and
   required sign-in prompt, also install a Web build with managed-domain support.

Before rolling back to older Cloud or GoTrue builds, remove domain policies
and review the [SCIM account linking requirements](SCIM_SAML_ACCOUNT_LINKING.md).

<details>
<summary>Custom PostgreSQL roles</summary>

The standard deployment handles permissions during migration. If your migration
runner, GoTrue and Cloud use separate database roles, check these grants after
migrations and after restoring a redacted export. Replace the example names
with your existing trusted service roles. If Cloud uses a single role for
normal and administrative requests, it needs both Cloud sets of grants.

```sql
GRANT USAGE ON SCHEMA public TO gotrue_runtime, cloud_runtime, cloud_admin;
GRANT EXECUTE ON FUNCTION public.af_managed_sso_route(text),
  public.af_managed_provider_in_use(uuid),
  public.af_managed_session_policy(uuid, uuid) TO gotrue_runtime;

GRANT EXECUTE ON FUNCTION public.af_managed_workspace_allowed(uuid) TO cloud_runtime;
GRANT SELECT (domain, verified_at, providers, required_provider_id)
  ON public.af_managed_domain TO cloud_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.af_managed_domain TO cloud_admin;
GRANT EXECUTE ON FUNCTION public.af_managed_lock_providers(uuid[]),
  public.af_managed_end_sessions(text, uuid) TO cloud_admin;
```

</details>
