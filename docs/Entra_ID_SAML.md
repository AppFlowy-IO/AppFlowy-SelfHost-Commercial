# Sign in with Microsoft Entra ID using SAML

[Documentation](README.md) / [Authentication](AUTHENTICATION.md)

Use Microsoft Entra ID to sign in to self-hosted AppFlowy. SAML authenticates the
user; [SCIM](ENTRA_SCIM_AUTO_SYNC.md) separately manages workspace users and groups.

## In this guide

- [Before you begin](#before-you-begin)
- [Enable SAML on AppFlowy](#step-1-enable-saml-on-appflowy)
- [Configure the Entra application](#step-2-configure-the-entra-application)
- [Add Entra to AppFlowy Admin](#step-3-add-entra-to-appflowy-admin)
- [Connect existing SCIM accounts](#step-4-connect-existing-scim-accounts)
- [Test Web and Desktop sign-in](#step-5-test-web-and-desktop-sign-in)
- [Troubleshooting](#troubleshooting)

## Before you begin

- An AppFlowy plan that includes enterprise authentication and an administrator
  account for the AppFlowy Admin console.
- An Entra work/school tenant and permission to manage the enterprise application,
  such as application ownership or an appropriate application-administrator role.
  Billing permission alone does not grant application configuration permission.
- A public AppFlowy HTTPS hostname with a trusted certificate. Set `SCHEME` and
  `FQDN` correctly in the deployment's root `.env`.
- An Entra test user assigned to the application. Group-based application
  assignment needs an eligible Entra P1/P2 license; see Microsoft's
  [application assignment requirements](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal)
  and the
  [Entra SCIM license checks](ENTRA_SCIM_AUTO_SYNC.md#step-1-check-the-license-and-network-requirements).

Use a disposable test user before opening access to more people. Keep an
independent administrator sign-in available while testing.

## Step 1: Enable SAML on AppFlowy

The commercial template starts with SAML disabled. In the deployment's root
`.env`, configure:

```dotenv
GOTRUE_SAML_ENABLED=true
GOTRUE_SAML_PRIVATE_KEY=<base64-encoded-PKCS1-DER-RSA-private-key>
API_EXTERNAL_URL=https://your-domain/gotrue
```

The private key belongs to AppFlowy's authentication service. It is a standard
Base64 encoding of a PKCS#1 RSA private key in DER format, at least 2048 bits.
It is not the Entra signing certificate or the metadata URL. Keep the same key
across replicas and restarts.

For a new key, these commands use OpenSSL 3 or later and save the result locally:

```bash
umask 077
openssl genrsa -traditional -out appflowy-saml.pem 2048
openssl rsa -in appflowy-saml.pem -traditional -outform DER -out appflowy-saml.der
openssl base64 -A -in appflowy-saml.der -out appflowy-saml-key.txt
```

Copy the value from `appflowy-saml-key.txt` into `GOTRUE_SAML_PRIVATE_KEY` using your
normal secret-management process. Do not send it in chat or include it in screenshots.
Store the key securely; do not generate a replacement on each start.

Apply the environment change:

```bash
docker compose up -d gotrue
```

A container restart alone does not reload changed Compose environment values.
Open `https://your-domain/gotrue/sso/saml/metadata` and confirm that it returns
SAML XML. The AppFlowy authentication container must also be able to reach
Microsoft's metadata endpoint over HTTPS.

## Step 2: Configure the Entra application

1. Open [Microsoft Entra admin center](https://entra.microsoft.com) and switch to
   the tenant that contains your test users.
2. Go to **Entra ID → Enterprise applications**. Open your AppFlowy application,
   or choose **New application → Create your own application → Non-gallery**.
3. Select **Single sign-on → SAML**.

   <a href="assets/entra-id-saml/01-enterprise-app-navigation.png"><img src="assets/entra-id-saml/01-enterprise-app-navigation.png" alt="Single sign-on and Provisioning in an Entra enterprise application's navigation" width="420"></a>

   *Use Single sign-on for SAML; Provisioning separately configures SCIM.*

4. Edit **Basic SAML Configuration**:

   | Entra setting | Value for the standard AppFlowy proxy |
   | --- | --- |
   | Identifier (Entity ID) | `https://your-domain/gotrue/sso/saml/metadata` |
   | Reply URL (Assertion Consumer Service URL) | `https://your-domain/gotrue/sso/saml/acs` |

   These must match your server's public URLs. Keep `/gotrue` when using the
   bundled proxy. A custom proxy may expose GoTrue differently; use its actual
   public metadata and ACS URLs consistently.

   <a href="assets/entra-id-saml/02-basic-saml-configuration.png"><img src="assets/entra-id-saml/02-basic-saml-configuration.png" alt="Example Entity ID and ACS URLs in Entra Basic SAML Configuration" width="720"></a>

   *Example URLs entered in Basic SAML Configuration. Replace the example host
   with your AppFlowy hostname and save your own settings.*

5. Review **Attributes & Claims**:

   | Claim | Recommended setting |
   | --- | --- |
   | Unique User Identifier (Name ID) | Stable `user.objectid` with a persistent Name ID format |
   | Email address | `user.mail` when populated, or the same email-valued source used for SCIM `userName` |
   | Given name / surname | Optional `user.givenname` / `user.surname` |
   | Display name | Optional `user.displayname`, sent as `http://schemas.microsoft.com/identity/claims/displayname` to match AppFlowy's Entra mapping |

   Confirm that the emitted email equals SCIM `userName`. The `mail` field can be
   empty, and a user's UPN can differ from their email. Keep the subject stable;
   configure it before the first sign-in. Preserve an existing bound subject:
   changing it after linking is an identity change, not a profile rename.

   See Microsoft's [SAML claim customization](https://learn.microsoft.com/en-us/entra/identity-platform/saml-claims-customization)
   for the Name ID source and format controls.

   <a href="assets/entra-id-saml/03-attributes-claims.png"><img src="assets/entra-id-saml/03-attributes-claims.png" alt="Entra default claims before applying the recommended Name ID and email settings" width="720"></a>

   *Default claims shown for orientation. This screenshot still uses UPN as Name
   ID; apply the stable subject and email settings above. Its default `name`
   claim is not the optional Microsoft `displayname` claim.*
6. Under **SAML Certificates**, copy **App Federation Metadata Url**. This is
   Microsoft's IdP metadata URL. The AppFlowy URL in the table above is the
   service-provider metadata URL; they have different purposes.

   <a href="assets/entra-id-saml/04-federation-metadata.png"><img src="assets/entra-id-saml/04-federation-metadata.png" alt="App Federation Metadata Url under Entra SAML Certificates" width="720"></a>

   *Copy the application-specific metadata URL. Private certificate and account
   details are replaced with example values in this screenshot.*

7. Under **Users and groups**, assign the test user or an eligible test group.

Microsoft's [SAML setup guide](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/add-application-portal-setup-sso)
explains the corresponding Entra controls.

## Step 3: Add Entra to AppFlowy Admin

1. Open your AppFlowy Admin console and go to **Authentication → SAML SSO**.
2. Add a provider, select **Microsoft Entra ID (Azure AD)**, and enter the
   **App Federation Metadata Url** copied from Entra.
3. Configure the email domains used to select this provider from AppFlowy's SAML
   sign-in form. If another provider already uses the domain, leave the field
   empty and [add both providers to the verified domain](MANAGED_DOMAINS.md).
4. Save and confirm that the provider appears in the list.

<a href="assets/entra-id-saml/05-admin-saml-provider.png"><img src="assets/entra-id-saml/05-admin-saml-provider.png" alt="Add Microsoft Entra ID as a SAML provider in AppFlowy Admin" width="640"></a>

*AppFlowy Admin example: add the Entra metadata URL and allowed domain. Copy the
displayed Entity ID and ACS URL into Entra. The example draft was not saved.*

Keep the same provider when updating metadata or certificates. Recreating it
changes the provider identity associated with existing SAML sign-ins.

If provider creation reports an internal error and a retry reports a duplicate,
check whether your Cloud build includes the SAML provider-response parsing fix.
That issue can occur after GoTrue has already saved the provider. Deploy the fix
and refresh the provider list; a restart of the same image does not change the parser.

## Step 4: Connect existing SCIM accounts

When SCIM creates users before their first SAML sign-in, configure the explicit
[SCIM–SAML account link](SCIM_SAML_ACCOUNT_LINKING.md). It preserves the original
account, workspace membership, content, and permissions. An email match alone
does not connect legacy SAML accounts.

**The account-linking feature is unreleased** and requires coordinated Cloud,
GoTrue, and Admin Frontend builds containing it. The provider-parser fix above
does not add account linking. Follow the linking guide for availability checks,
the trusted provider setting, and preview/confirmation of an eligible empty
duplicate-account repair.

Upgrade the Backup service to a build that recognizes the new authentication
schema before creating redacted exports. Keep the matching GoTrue build while
linking is enabled: an older GoTrue image can start but cannot enforce the new
SCIM sign-in requirement.

<a href="assets/entra-id-saml/06-admin-scim-saml-trust.png"><img src="assets/entra-id-saml/06-admin-scim-saml-trust.png" alt="Review and confirm a trusted SAML provider on a SCIM connection" width="640"></a>

*Admin UI example with fixture data: open the connection's **⋯ → SAML identity
linking**, choose the provider, and explicitly review and confirm the trust.*

## Step 5: Test Web and Desktop sign-in

1. In a fresh AppFlowy Web session, choose SAML SSO and enter the test user's
   email. Complete the Microsoft sign-in.
2. Confirm the original AppFlowy account and the expected workspace. Open an
   existing document and database. Verify the user's current edit or read-only
   permissions.
3. Open a direct link to a page the user cannot access and confirm it is denied.
4. Sign out and repeat in AppFlowy Desktop against the same self-hosted server.
   Complete the browser handoff and confirm the same account, workspaces, and data.
5. For a linked SCIM provider, test an assigned Entra user who has not been
   provisioned. Sign-in must be refused without creating another account or
   workspace. Provision the user, then start a fresh sign-in.

SAML sign-in does not assign workspace roles or group permissions. Test SCIM
group moves and offboarding with the [Entra provisioning guide](ENTRA_SCIM_AUTO_SYNC.md).

## Troubleshooting

| Symptom | Check |
| --- | --- |
| GoTrue does not start after enabling SAML | Check the private key's Base64 and PKCS#1 DER format and GoTrue startup errors. |
| Metadata URL returns HTML, 404, or a proxy error | Check `API_EXTERNAL_URL`, the public hostname, and the `/gotrue/` route. |
| Entra rejects the reply URL or audience | Match Entra's ACS and Entity ID to AppFlowy's public URLs exactly, including `/gotrue`. |
| AppFlowy cannot download Entra metadata | Check outbound HTTPS, DNS, certificate trust, and the application-specific metadata URL. |
| Provider saved but creation/listing fails | Check the separate Cloud response-parser fix above before retrying or recreating a provider. |
| User is not assigned to the application | Add the user under **Users and groups**; verify the tenant and group-assignment license if needed. |
| User signs in to an empty account or cannot find the SCIM workspace | Verify coordinated account-linking support and the trusted SCIM connection. Use the safe repair preview for an existing empty duplicate. |
| A linked provider says the user must be provisioned | Check completed, eligible SCIM provisioning and matching email. SAML does not grant workspace access. |

For support, share the failed action, timestamp, request ID, and sanitized
Cloud/GoTrue error lines. Keep private keys, tokens, passwords, and full SAML
responses out of the report.
