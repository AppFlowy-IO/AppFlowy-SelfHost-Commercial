# Monitor Entra provisioning and renew SCIM access automatically

[SCIM setup](SCIM.md) / [Connect Microsoft Entra](ENTRA_SCIM_AUTO_SYNC.md) / Entra operations

This guide targets **AppFlowy Cloud 0.22.12** and **Admin 0.22.6**. Before changing authentication, open **SCIM Provisioning → Microsoft Entra** on the connection and [check which methods Entra offers](SCIM_DEMO.md#renew-scim-access-automatically).

Start with a [working Entra connection](ENTRA_SCIM_AUTO_SYNC.md). Choose either feature or both. Neither changes user sign-in, role mappings or workspace membership.

| Goal | What to configure | What changes |
| --- | --- | --- |
| Check whether Entra is sending changes | [Graph monitor](#1-choose-your-checks) | Cloud reads the provisioning job every five minutes. Optionally compare assignments. |
| Avoid replacing a static SCIM token every 90 days | [Workload identity](#2-prepare-workload-identity) | Entra requests short-lived SCIM access tokens automatically. No Graph permission is required. |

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

## 2. Prepare workload identity

Skip this section if you only want monitoring.

1. In **AppFlowy Admin → SCIM Provisioning**, select **Microsoft Entra** under the connection name. Keep this dialog open.
2. In the enterprise application, open **Provisioning → Connectivity**. Select **Workload Identity Federation** and enter the **Tenant URL** from AppFlowy. If the menu shows only **Bearer authentication** and **OAuth2 client credentials grant**, keep using the [static token](SCIM.md#step-2-create-a-scim-connection). AppFlowy requires a signed assertion for this flow. [See the menu in the demo](SCIM_DEMO.md#renew-scim-access-automatically).
3. Choose **Select workload identity**. Use a dedicated workload application for each connection, including when [two applications share a workspace](SCIM_DEMO.md#7-connect-two-apps-to-one-workspace).
4. Collect the tenant ID from the issuer, audience, subject and authorized party shown by Microsoft. The subject identifies the provisioning service. The authorized party is the provisioning client ID. See [Microsoft’s configuration guide](https://github.com/AzureAD/SCIMReferenceCode/blob/master/Workload-Identity-Federation-for-SCIM-Provisioning.md). Keep your current token securely available for rollback.

Cloud derives the issuer and signing-key address from the tenant ID. This integration uses the public Microsoft cloud. Use the exact audience issued for this workload (`api://<app-id>` or a bare app ID). Cloud removes a trailing `/.default` from the setup value.

## 3. Configure Cloud

Create `/etc/appflowy/scim-entra.json` outside the repository. Allow only the deployment operator and Cloud process to read it. Replace the example values. **Remove the entire `monitor` or `federation` block if unused.** Each connection needs its own entry. Use the connection ID shown in AppFlowy, even when multiple connections share the same workspace.

```json
{
  "connections": [
    {
      "connection_id": "11111111-1111-4111-8111-111111111111",
      "tenant_id": "22222222-2222-4222-8222-222222222222",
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

The [optional Compose overlay](../docker-compose.entra.yml) mounts this file read-only in Cloud. Set `APPFLOWY_SCIM_ENTRA_CONFIG_PATH` in your deployment environment if the host path differs. Apply the same settings on every Cloud replica. Allow outbound HTTPS to `login.microsoftonline.com` and, for monitoring, `graph.microsoft.com`.

```sh
docker compose -f docker-compose.yml -f docker-compose.entra.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.entra.yml up -d --no-deps --force-recreate appflowy_cloud
```

Include both Compose files in subsequent deployments. Recreate Cloud after replacing the file. Cloud reads it at startup. An invalid file disables both extensions for all entries. Existing static tokens keep their original expiry dates.

## 4. Test the connection

For **workload identity**, reopen **Microsoft Entra** in Admin. Once Cloud reports that workload identity is configured, copy these values into Entra.

| Entra field | AppFlowy value |
| --- | --- |
| Client Identifier | SCIM connection ID |
| Token Endpoint | `https://your-host.example/scim/v2/token` |
| Tenant URL | `https://your-host.example/scim/v2` |

Select **Test Connection**, then **Save**. Sync a group with one test member. After more than an hour, add another test member and wait for the next cycle. Verify the new entry in **Provisioning logs** and confirm both members in AppFlowy without entering another token. Each temporary token lasts at most one hour. The **Token expires** column refers to the static token only. Editing, disabling or rotating a connection invalidates previously issued temporary tokens.

For **monitoring**, open **Microsoft Entra** under the same connection. If the latest cycle succeeded, compare **Last successful run** with **Provisioning → Overview → Last cycle completed time** in Entra. Allow about five minutes for Cloud to check again. The **Checked** time tells you when Cloud last read the job. [Watch the comparison in SCIM Lab](SCIM_DEMO.md#monitor-provisioning).

If you enabled **assignment comparison**, move a test user between assigned groups. Wait for the next provisioning cycle and monitor check. Missing and extra membership counts should return to zero. **SCIM groups** shows whether AppFlowy applied the received changes.

## 5. Investigate a warning

| What you see | What to check |
| --- | --- |
| Paused, quarantined, failed or no success for two hours | Review the enterprise application's **Provisioning logs**. Fix delivery in Entra first. |
| **Succeeded** with **No time reported** | Check **Last cycle completed time** in Entra and wait for Cloud’s next check. If the time is still missing, verify the Cloud version and check **SCIM groups** for the expected members. |
| Missing or extra users, groups or memberships | Compare the application's assignments and `externalId` mappings. Missing means expected by Entra but absent from this connection. Extra means present on this connection but absent from Entra assignments. |
| Groups still pending | Check [group status and seat availability](SCIM_OPERATIONS.md#check-sync-status). **Retry sync** reapplies data Cloud already received. |
| Incomplete or stale check | Check Graph consent, the reader secret, job ID and connectivity. The comparison stops at 100 groups, 50,000 total entries or 45 seconds. A result older than ten minutes is stale. |

The monitor reports differences without changing them. Assignment checks cover active source grants and received group relationships. They cannot prove delivery of every profile edit or an intermediate change that was reversed. The Graph reader secret has its own expiry and must be replaced separately.

To roll back, test and save a valid static token in Entra first. If it expired, [rotate it](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token). Then remove the unused configuration and recreate Cloud. To disable both features, omit the overlay from the deployment.
