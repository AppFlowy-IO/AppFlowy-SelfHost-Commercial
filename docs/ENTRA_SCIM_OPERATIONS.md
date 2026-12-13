# Monitor Entra provisioning and renew SCIM access automatically

[SCIM setup](SCIM.md) / [Connect Microsoft Entra](ENTRA_SCIM_AUTO_SYNC.md) / Entra operations

Use an existing [Entra connection](ENTRA_SCIM_AUTO_SYNC.md) or follow the [Renewal Lab walkthrough](SCIM_DEMO.md#renew-scim-access-automatically) to start with a new one. Monitoring and token renewal work independently. Neither changes how employees sign in or which workspaces they can access.

| Goal | What to configure | What changes |
| --- | --- | --- |
| Check whether Entra is sending changes | [Graph monitor](#1-choose-your-checks) | Cloud reads the provisioning job every five minutes. Optionally compare assignments. |
| Renew access using a secret | [OAuth2 client credentials grant](#oauth2-client-credentials-grant) | Entra uses a dedicated secret to request short-lived SCIM tokens. You manage the secret. |
| Renew access without a shared secret | [Workload Identity Federation](#workload-identity-federation) | Entra uses a signed assertion to request short-lived SCIM tokens. |

**Check your builds first.** We tested job monitoring with a pre-release build of Cloud 0.22.12 and Admin 0.22.6. For OAuth2 client credentials we used a pre-release build of **Cloud 0.22.17** and **Admin 0.22.7**. Upgrade every Cloud replica and Admin before adding `client_credentials`. Older Cloud builds can reject the entire configuration file. Check for **OAuth2 client credentials grant** in **AppFlowy Admin → SCIM Provisioning → Microsoft Entra**.

## 1. Choose your checks

Skip this section if you only want automatic renewal.

1. In **Entra ID → Enterprise applications**, open the provisioning application. Under **Provisioning → Overview**, copy **Service principal object id** into `service_principal_id`.
2. Copy **Job ID** from the same screen into `job_id`. If the portal hides it, [list the jobs in Graph](https://learn.microsoft.com/en-us/graph/api/synchronization-synchronization-list-jobs?view=graph-rest-1.0) with `GET /v1.0/servicePrincipals/{object-id}/synchronization/jobs`. Choose the job that provisions this connection.
3. Under **App registrations**, create a separate reader. Copy its **Directory (tenant) ID** and **Application (client) ID**. Create a client secret and store its value in your secret manager.
4. Add the following Microsoft Graph **application** permissions and grant admin consent. Start with the job check alone.

| Check | Permission |
| --- | --- |
| [Job status](https://learn.microsoft.com/en-us/graph/api/synchronization-synchronizationjob-get?view=graph-rest-1.0) and last successful run | `Synchronization.Read.All` |
| Optional [application assignments](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list-approleassignedto?view=graph-rest-1.0) and [direct group members](https://learn.microsoft.com/en-us/graph/api/group-list-members?view=graph-rest-1.0) | Also grant `Application.Read.All` and `GroupMember.ReadBasic.All`. Hidden memberships require `Member.Read.Hidden`. |

Set `compare_assignments` to `true` only if the app syncs **assigned users and groups**, both user and group mappings send Entra object IDs as `externalId`, and there are no extra scoping filters. Nested groups are not expanded. Custom filters, disabled accounts and changes awaiting a sync can explain differences.

## 2. Choose a renewal method

Skip this section if you only want monitoring. In the enterprise app, open **Provisioning → New configuration** for a new app or **Provisioning → Connectivity** for an existing one. Check **Select authentication method**. Neither renewal method needs Microsoft Graph permissions. When switching from Bearer authentication, keep a working static token available for rollback.

If neither method is available, keep **Bearer authentication** and [rotate the static token](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token) before it expires.

### OAuth2 client credentials grant

1. Use a password manager to generate and store a unique secret for each SCIM connection. Generate **32 random bytes encoded as 64 lowercase hexadecimal characters**. Keep this secret separate from your static token, Graph reader and sign-in app credentials.
2. In a private terminal, run the following command with Python 3. Paste the secret at the hidden prompt. The command prints only the SHA-256 hash of the 64 characters, with no newline included in the hash.

```sh
python3 - <<'PY'
from getpass import getpass
from hashlib import sha256
import re

secret = getpass("SCIM client secret: ")
if not re.fullmatch(r"[0-9a-f]{64}", secret):
    raise SystemExit("Expected 64 lowercase hexadecimal characters.")
print(sha256(secret.encode("ascii")).hexdigest())
PY
```

3. Put the **hash** in `client_credentials.secret_sha256` in [Cloud’s configuration](#3-configure-cloud). Keep the **original secret** in your password manager for [Entra’s Client Secret field](#4-test-the-connection). Reusing the same hash across connections invalidates the configuration.

<a id="2-prepare-workload-identity"></a>

### Workload Identity Federation

1. In **AppFlowy Admin → SCIM Provisioning**, select **Microsoft Entra** under the connection name. Keep this dialog open.
2. In Entra, select **Workload Identity Federation** and enter the **Tenant URL** from AppFlowy.
3. Choose **Select workload identity**. Use a dedicated workload application for each connection, including when [two applications share a workspace](SCIM_DEMO.md#7-connect-two-apps-to-one-workspace).
4. Copy the tenant ID from the issuer. Record the audience, subject and authorized party from [Microsoft’s workload identity setup](https://github.com/AzureAD/SCIMReferenceCode/blob/master/Workload-Identity-Federation-for-SCIM-Provisioning.md). The subject identifies the provisioning service principal. Use Microsoft’s provisioning client ID for `authorized_party`. The Graph reader has its own client ID.

Cloud derives the issuer and signing-key address from the tenant ID. This integration uses the public Microsoft cloud. Use the exact audience issued for this workload (`api://<app-id>` or a bare app ID). Cloud removes a trailing `/.default` from the setup value.

## 3. Configure Cloud

In **AppFlowy Admin → SCIM Provisioning**, copy the ID under the connection’s **Name**. The **Workspace** column shows a different ID. Each connection needs its own entry, even when two connections share a workspace.

Create `/etc/appflowy/scim-entra.json` outside the repository. Allow only the deployment operator and Cloud process to read it. If you already have a file, update the existing entry for this connection. Keep `connection_id` and the **Tenant ID** from **Entra ID → Overview** in every entry.

For **OAuth2 client credentials only**, replace both IDs and the hash below. When adding this connection to an existing file, append just its entry to `connections`. Preserve the other entries.

```json
{
  "connections": [
    {
      "connection_id": "11111111-1111-4111-8111-111111111111",
      "tenant_id": "22222222-2222-4222-8222-222222222222",
      "client_credentials": {
        "secret_sha256": "REPLACE_WITH_THE_64_CHARACTER_SHA256_HASH"
      }
    }
  ]
}
```

<details>
<summary>Configuration with monitoring or Workload Identity Federation</summary>

Keep the two IDs and at least one of the three blocks in each entry. For job monitoring alone, keep only `monitor`. Its `client_secret` belongs to the Graph reader. For federation, keep `federation`. Remove all unused blocks and replace the example values.

```json
{
  "connections": [
    {
      "connection_id": "11111111-1111-4111-8111-111111111111",
      "tenant_id": "22222222-2222-4222-8222-222222222222",
      "client_credentials": {
        "secret_sha256": "REPLACE_WITH_THE_64_CHARACTER_SHA256_HASH"
      },
      "monitor": {
        "client_id": "33333333-3333-4333-8333-333333333333",
        "client_secret": "REPLACE_WITH_GRAPH_READER_SECRET",
        "service_principal_id": "44444444-4444-4444-8444-444444444444",
        "job_id": "REPLACE_WITH_PROVISIONING_JOB_ID",
        "compare_assignments": false
      },
      "federation": {
        "audience": "api://55555555-5555-4555-8555-555555555555",
        "subject": "REPLACE_WITH_MICROSOFT_SUBJECT",
        "authorized_party": "66666666-6666-4666-8666-666666666666"
      }
    }
  ]
}
```

</details>

The [optional Compose overlay](../docker-compose.entra.yml) mounts this file read-only in Cloud. Set `APPFLOWY_SCIM_ENTRA_CONFIG_PATH` in your deployment environment if the host path differs. Apply the same settings on every Cloud replica. For monitoring or federation, allow outbound HTTPS to `login.microsoftonline.com`. Monitoring also needs `graph.microsoft.com`.

On Linux, append `:docker-compose.entra.yml` to the existing `COMPOSE_FILE` value in `.env`. Preserve the Backup expression and any version overrides. If your deployment uses explicit `-f` flags, add `-f docker-compose.entra.yml` after your usual files on every run.

For the `.env` setup, run these commands from the deployment directory.

```sh
docker compose config --quiet
docker compose up -d --no-deps --force-recreate appflowy_cloud
```

Cloud reads the file at startup. Recreate Cloud after replacing it. An invalid file disables monitoring and automatic renewal for **all** entries. Existing static tokens keep their original expiry dates.

## 4. Test the connection

For **automatic renewal**, open **Microsoft Entra** under the connection name in AppFlowy Admin. Confirm that your method shows **Configured in Cloud**. This means Cloud loaded the configuration. Check delivery separately.

In Entra, select the same method under **Provisioning → New configuration** or **Connectivity**. Use the values for this connection.

| Entra field | What to enter |
| --- | --- |
| Tenant URL | `https://your-host.example/scim/v2?aadOptscim062020`. Add the [compatibility flag](ENTRA_SCIM_AUTO_SYNC.md#step-3-connect-the-appflowy-scim-endpoint) only here. |
| OAuth token endpoint | `https://your-host.example/scim/v2/token` |
| Client identifier | The SCIM connection ID shown in Admin |
| Client secret (OAuth2 client credentials) | The original 64 characters from your password manager |
| How credentials are sent (OAuth2 client credentials) | **Header** |
| Scope (OAuth2 client credentials) | Leave blank. |

1. Select **Test connection**. Choose **Create** or **Save** after it succeeds. For an existing app, keep its scope, assignments and mappings. Use an approved test group for the verification.
2. For a new app, [set the scope and mappings](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope), assign one test group and choose **Overview → Start provisioning**. Confirm the first member in AppFlowy.
3. Wait more than one hour after the first sync. Add a second direct member and let Entra run the next scheduled cycle. Leave the credentials unchanged. [Compare Entra, Admin and Web](SCIM_DEMO.md#verify-renewal-after-an-hour).

**Optional operator check.** Compare the number of successful `POST /scim/v2/token` requests before and after the second sync. In [Renewal Lab](SCIM_DEMO.md#verify-renewal-after-an-hour), the count rose from 2 to 3 while the group grew from one member to two. This counter covers all connections on a Cloud instance. Check the app’s provisioning logs and member list alongside it. Avoid logging request bodies or authorization headers.

Each access token lasts at most one hour. **Token expires** in Admin applies to the static token. Editing, disabling or rotating a connection invalidates previously issued temporary tokens.

For **monitoring**, open **Microsoft Entra** under the same connection. If the latest cycle succeeded, compare **Last successful run** with **Provisioning → Overview → Last cycle completed time** in Entra. Allow about five minutes for Cloud to check again. **Checked** shows when Cloud last attempted the check. [Watch the comparison in SCIM Lab](SCIM_DEMO.md#monitor-provisioning).

If you enabled **assignment comparison**, move a test user between assigned groups. Wait for the next provisioning cycle and monitor check. Missing and extra membership counts should return to zero. **SCIM groups** shows whether AppFlowy applied the received changes.

## 5. Investigate a warning

| What you see | What to check |
| --- | --- |
| No renewal settings in Admin | Check the Cloud and Admin builds. If Admin reports a configuration error, check the JSON, remove unused blocks and check for duplicate connection IDs or secret hashes. Recreate Cloud after fixing the file. |
| OAuth2 connection test fails | Verify the connection ID, HTTPS token endpoint and **Configured in Cloud** status. Check that Entra holds the original secret and that Cloud has the hash of that exact text. |
| Paused, quarantined, failed or no success for two hours | Review the enterprise application's **Provisioning logs**. Fix delivery in Entra first. |
| **Succeeded** with **No time reported** | Check **Last cycle completed time** in Entra and wait for Cloud’s next check. If the time is still missing, verify the Cloud version and check **SCIM groups** for the expected members. |
| Missing or extra users, groups or memberships | Compare the application's assignments and `externalId` mappings. Missing means expected by Entra but absent from this connection. Extra means present on this connection but absent from Entra assignments. |
| Groups still pending | Check [group status and seat availability](SCIM_OPERATIONS.md#check-sync-status). **Retry sync** reapplies data Cloud already received. |
| Incomplete or stale check | Check Graph consent, the reader secret, job ID and connectivity. The comparison stops at 100 groups, 50,000 total entries or 45 seconds. A result older than ten minutes is stale. |

The monitor reports differences without changing them. Assignment checks cover active source grants and received group relationships. They cannot prove delivery of every profile edit or an intermediate change that was reversed. The Graph reader secret has its own expiry and must be replaced separately.

## 6. Rotate the client secret or switch back

**Rotate a client secret.** Entra renews access tokens automatically. You still manage the shared secret. Plan a short maintenance window, [generate a new secret and hash](#oauth2-client-credentials-grant), replace `secret_sha256` and recreate every Cloud replica. This invalidates access tokens issued with the previous secret. Enter the new secret in Entra, test and save. **Rotate token** in AppFlowy replaces the static token and leaves the client secret unchanged.

**Switch back to Bearer authentication.** Test and save a valid static token in Entra first. If it expired, [rotate it](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token). Remove the unused renewal block, keep any monitoring settings and recreate Cloud. Remove a connection’s entry if it has no blocks left. If you no longer use the file for any connection, remove the Entra overlay from your Compose files and recreate Cloud.
