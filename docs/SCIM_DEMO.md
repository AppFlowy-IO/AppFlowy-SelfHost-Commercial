# Connect Microsoft Entra groups to AppFlowy workspaces

[Documentation](README.md) / [SCIM setup](SCIM.md) / [Entra setup](ENTRA_SCIM_AUTO_SYNC.md)

One company can use **one Microsoft Entra tenant** for several AppFlowy workspaces. Steps 1–6 use **four Entra applications**. Steps 7–9 are independent examples with their own test users and apps.

| Entra application | What it does |
| --- | --- |
| Shared, HR and Executive (three provisioning apps) | Each sends its assigned groups to one AppFlowy workspace through a separate SCIM connection and token. |
| Microsoft sign-in (one app) | People sign in to AppFlowy with their Microsoft account through OpenID Connect (OIDC). The same sign-in works across their workspaces. |

For example, Avery can open Shared and Executive. Robin can open HR. If Robin follows Avery’s link to a Shared page, AppFlowy shows **No access to this page**.

## Contents

| To do this | Go to |
| --- | --- |
| Set up the three workspaces | [1. Prepare the demo](#1-prepare-the-demo) · [2. Connect Entra](#2-connect-entra) |
| See what Entra sent | [3. Check synchronization](#3-check-synchronization) |
| Test the experience as a user or owner | [Sign in with Microsoft](#sign-in-with-microsoft) · [Check workspace members and groups](#check-workspace-members-and-groups) |
| Give groups different access to pages | [People and permissions](#people-and-permissions) · [4. Set space access](#4-set-space-access) |
| Check that permissions work | [5. Verify access](#5-verify-access) · [6. Move Charlie to another group](#6-move-charlie-to-another-group) |
| Send two groups from separate apps to one workspace | [7. Connect two apps to one workspace](#7-connect-two-apps-to-one-workspace) |
| Check job health and whether automatic renewal is available | [8. Monitor Entra and renew SCIM access](#8-monitor-entra-and-renew-scim-access) |
| Keep the same account when an email changes | [9. Change a sign-in email](#9-change-a-sign-in-email) |
| Check a limitation or look up a term | [Current limitations](#current-limitations) · [Quick reference](#quick-reference) |

In each video, the yellow outline shows where to click. Select a screenshot to enlarge it.

## 1. Prepare the demo

For a fresh server, set up AppFlowy at a public HTTPS address and activate a **Seed or higher** plan. If you use your own reverse proxy, make sure it forwards `/scim` to AppFlowy Cloud. [Docker Compose setup](docker-compose.md) · [License activation](LICENSE_INVITE_CODE.md) · [SCIM endpoint setup](SCIM.md#step-1-expose-the-scim-endpoint)

1. Sign in to `https://<your-appflowy-host>/console` as the instance administrator. For a new Docker Compose installation, use the account configured by `GOTRUE_ADMIN_EMAIL` and `GOTRUE_ADMIN_PASSWORD` in your `.env` file. Open **Upgrade Plan** and check your seats. The recorded instance had 50. A person in two workspaces uses one user seat.
2. Open AppFlowy Web at `https://<your-appflowy-host>/login` as a separate setup owner. Use the workspace menu at the upper left to create **Shared**, **HR** and **Executive**. The demo owner reused their empty personal workspace for Shared and chose **Create workspace** for the other two. The recordings prefix the three names with **SCIM Walkthrough -**. Keep the setup owner outside the groups you sync.
3. Open the [Microsoft Entra admin center](https://entra.microsoft.com) with permission to manage the test users, groups and apps. [Assigning groups to applications](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal) requires **Entra ID P1 or P2**. The December walkthrough used P1. The October permission tests used P2.
4. Use ordinary test accounts for the [eight group members](#workspace-roles) and the two [sign-in tests](#test-two-different-people). To create one, open **Entra ID → Users → New user → Create new user**. Enter a sign-in name and display name, save the temporary password privately, then choose **Review + create → Create**. [Microsoft’s user setup guide](https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users)
5. For the permission tests, create any missing [spaces](#content-access) in AppFlowy Web with **New page → Create a new space → Custom**. In each space, add a **Document**, give it a recognizable title such as **General Notes**, and save its link. [Step 4](#4-set-space-access) covers existing spaces.

If your users come from on-premises Windows Active Directory, start with the [Windows AD setup guide](AD_SCIM_AUTO_SYNC.md).

## 2. Connect Entra

### Create a connection in AppFlowy Admin

1. Open **Authentication → SCIM Provisioning**. Copy the **Tenant URL**.
2. Under **SCIM Connections**, select **Add connection** and name it **Entra Walkthrough - Shared**. Select the **Shared** workspace and make **Member** the default role.
3. For Shared, add a group role mapping from **Admin** to **Owner**. Choose **Create connection**. Store the token shown in **Copy your SCIM token** before you close the dialog. Rotating it later issues a replacement.
4. Create separate connections for **HR** and **Executive** with **Member** as the default and no group role mappings. All three connections use the same Tenant URL. Label each token with its workspace so you can enter it in the matching Entra app.
5. To keep names in Web up to date with Entra, open **… → Edit connection → Managed users** on each connection and enable [Sync workspace profile names](SCIM_OPERATIONS.md#enable-managed-names-and-direct-roles). This is optional for group sync.

The videos use a static token that expires after 90 days. After setup, [check whether your Entra app offers automatic renewal](#renew-scim-access-automatically).

<a href="assets/scim-demo-walkthrough/admin-role-mapping.png"><img src="assets/scim-demo-walkthrough/admin-role-mapping.png" width="500" alt="Saved Shared connection with Member as the default role and the Admin group mapped to Owner"></a>

The [connection video](#start-provisioning) shows the AppFlowy steps first, then the matching Entra settings.

### Create the groups and assign them to applications

1. Open **Entra ID → Groups → New group**. Choose **Security** and **Assigned** membership. Enter a group name from the assignment table below and add its [test user](#workspace-roles) under **Members**. Select **Create**. Repeat for all eight groups. [See the membership setting](assets/scim-demo-walkthrough/entra-assigned-membership.png)

**Check an Entra group’s membership type and direct members**

https://github.com/user-attachments/assets/64f73f9c-f63b-415e-a87e-9b00e3ee125a

2. Open **Enterprise apps → New application → Create your own application**. Name the first app **AppFlowy SCIM Walkthrough - Shared** and choose the **non-gallery** option. Create a second app for HR and a third for Executive.

<a href="assets/scim-demo-walkthrough/entra-create.png"><img src="assets/scim-demo-walkthrough/entra-create.png" width="560" alt="Entra non-gallery creation form with a workspace-specific application name"></a>

**Create a provisioning application for one workspace**

https://github.com/user-attachments/assets/48bcaa42-4cba-467d-8d50-1f74d265750d

3. In each app, open **Users and groups → Add user/group**. Select the groups in its row below and click **Assign**.

| Provisioning app | Entra groups to assign |
| --- | --- |
| Shared | Admin, Users, Super Users, Codir, HR, Product |
| HR | W_RH_view, W_RH_edit |
| Executive | Codir |

**Codir** is assigned twice, so eight Entra groups produce nine workspace groups. The December recordings spell **Super Users** with a space. The October permission exercise uses **Super_Users**. Use the name shown in your directory.

**Assign groups to the Entra applications**

https://github.com/user-attachments/assets/944f7c94-4523-48df-9d2c-0b27845d47fa

<details>
<summary>Compare the three assignment lists in Entra</summary>

| Shared | HR | Executive |
| --- | --- | --- |
| <a href="assets/scim-demo-walkthrough/assign-shared.png"><img src="assets/scim-demo-walkthrough/assign-shared.png" width="260" alt="Six selected groups for Shared"></a> | <a href="assets/scim-demo-walkthrough/assign-hr.png"><img src="assets/scim-demo-walkthrough/assign-hr.png" width="230" alt="HR application assignments for W_RH_view and W_RH_edit"></a> | <a href="assets/scim-demo-walkthrough/assign-executive.png"><img src="assets/scim-demo-walkthrough/assign-executive.png" width="200" alt="Executive application assignment for Codir"></a> |

</details>

### Start provisioning

1. In the **Shared** enterprise app, open **Provisioning → New configuration** (or **Connect your application**). Choose **Bearer authentication**, enter `https://<your-appflowy-host>/scim/v2?aadOptscim062020` as the **Tenant URL**, and paste Shared’s token into **Secret token**. Entra uses this compatibility flag only for scheduled provisioning. [Microsoft’s SCIM compatibility guidance](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility)
2. Click **Test connection**. After it succeeds, save. If it fails, check that Entra can reach the URL and that you copied the whole token. [Successful connection test](assets/scim-demo-walkthrough/entra-test-success.png)
3. Under **Attribute mapping**, enable **Users** and **Groups**. Keep only the [mappings in these tables](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope), then save.
   - **Users** — For fixed addresses, map the sign-in email (`userPrincipalName` or a populated `mail`) to `userName` with matching precedence **1**. Keep `displayName`, `objectId → externalId` and the default `active` expression. Remove any mapping that writes to `emails`. If addresses can change, follow [step 9](#9-change-a-sign-in-email) before the first sync.
   - **Groups** — Match on `displayName` with precedence **1**. Keep `members` and `objectId → externalId`. Add people directly to each group. Entra skips nested memberships.
4. Under **Properties** (or **Settings → Scope**), choose **Sync only assigned users and groups** and save. Click **Start provisioning**. Repeat in HR and Executive with their respective tokens. In each app, **Provisioning logs** shows what Entra sent.

**Connect AppFlowy Admin to Entra provisioning**

https://github.com/user-attachments/assets/9ada876d-6821-474c-9e05-ffc80bc1394f

The Entra connection test and provisioning settings start at **0:26**.

<a href="assets/scim-demo-walkthrough/entra-credentials.png"><img src="assets/scim-demo-walkthrough/entra-credentials.png" width="640" alt="Entra provisioning form with Tenant URL, Secret token and Test connection"></a>

<a href="assets/scim-demo-walkthrough/entra-scope.png"><img src="assets/scim-demo-walkthrough/entra-scope.png" width="560" alt="Provisioning scope set to Sync only assigned users and groups"></a>

## 3. Check synchronization

In **AppFlowy Admin → Authentication → SCIM Provisioning**, click the **SCIM groups** count under a connection name. **SCIM group sync** shows group names, member counts, status and **Last directory change**. **1 / 1 eligible** and **Synced** mean AppFlowy applied the one eligible membership it received. Only active, non-Guest workspace members count as eligible. Check [People → Groups in Web](#check-workspace-members-and-groups) for individual names.

| Workspace | Groups after the first scheduled sync | Groups after adding Avery and Robin |
| --- | --- | --- |
| Shared | 6 | 7 |
| HR | 2 | 3 |
| Executive | 1 | 2 |

The screenshot shows Shared after Avery’s **Walkthrough Dual Access** group arrived. If you have only completed the steps above, expect six groups. The [sign-in exercise](#test-two-different-people) adds the extra groups.

<a href="assets/scim-demo-walkthrough/synced-shared.png"><img src="assets/scim-demo-walkthrough/synced-shared.png" width="760" alt="Full Shared sync window showing seven groups, all Synced with one eligible member each, and the Last directory change column"></a>

[See HR’s three groups](assets/scim-demo-walkthrough/synced-hr.png) · [See Executive’s two groups](assets/scim-demo-walkthrough/synced-executive.png)

**Check the Shared workspace after a new group syncs**

https://github.com/user-attachments/assets/ecb9114b-9c77-43d7-beb7-e6d3df202685

If a group shows **Synced** but a change is missing, check the app’s **Provisioning logs** in Entra or [check the provisioning job in Admin](#monitor-provisioning). **Refresh status** checks only data AppFlowy has received.

For **Needs attention**, check the difference and choose **Retry sync** on an enabled connection. If the retry recreates a missing group, reassign its space and page permissions. For **Waiting for seats**, free or add a user seat. AppFlowy retries activation automatically. [SCIM troubleshooting](SCIM_OPERATIONS.md#check-sync-status)

## Sign in with Microsoft

Use a fourth Entra application for sign-in. SCIM provisions accounts and memberships. It does not copy Microsoft passwords or enable Microsoft sign-in.

1. In **Entra ID → App registrations → New registration**, create a **single-tenant** app. Choose the **Web** platform and enter `https://<your-appflowy-host>/gotrue/callback` as the **Redirect URI**. Copy its **Application (client) ID** and **Directory (tenant) ID**.
2. Under **Certificates & secrets**, create a client secret and store its **Value** securely. Under **Token configuration → Add optional claim**, choose **ID** and **email**. Check that Microsoft returns an email matching the person’s SCIM `userName`. [The email claim](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference) can be missing or differ from the Microsoft sign-in name.
3. Open **API permissions → Add a permission → Microsoft Graph → Delegated permissions** and add `openid`, `profile` and `email`. If a user sees **Need admin approval**, have an authorized administrator review the requested permissions and grant consent for the tenant. [Microsoft’s consent instructions](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/grant-admin-consent)
4. Open this same sign-in app under **Enterprise apps → Properties**. Set **Assignment required?** to **Yes**. Under **Users and groups**, assign the groups allowed to sign in. Assign all eight test groups here if you plan to try the full permission table.
5. In **AppFlowy Admin → Authentication → OIDC / OAuth → Add provider**, select **OIDC** and enter the values below. After saving, check that **custom:entra-walkthrough** shows **Enabled**. [AppFlowy sign-in guide](OIDC.md)

| AppFlowy field | Value for this example |
| --- | --- |
| Display name / identifier | **Microsoft Entra Walkthrough** / `entra-walkthrough` |
| Client ID / client secret | Application ID and secret **Value** from the sign-in app |
| Issuer | `https://login.microsoftonline.com/<tenant-id>/v2.0` |
| Scopes | `openid profile email` |

The demo’s authentication service accepted email from this trusted sign-in provider. If your instance has `GOTRUE_MAILER_AUTOCONFIRM=false`, the provider must also report `email_verified: true` to link an existing SCIM account. Check with one provisioned user before adding the rest. [How AppFlowy links OIDC sign-ins](OIDC.md#step-3-sign-in)

<a href="assets/scim-demo-walkthrough/oidc-enabled.png"><img src="assets/scim-demo-walkthrough/oidc-enabled.png" width="720" alt="AppFlowy Admin lists Microsoft Entra Walkthrough, its provider identifier and its Enabled status"></a>

**Configure Microsoft sign-in in Entra and AppFlowy Admin**

https://github.com/user-attachments/assets/89a610bc-1fd2-466c-b9b9-2271a91fce97

### Test two different people

Add two test users to these new groups. Assign both groups to the **sign-in app**. For **provisioning**, assign each group only to the apps in its row.

| Test user | Entra group | Provisioning apps and expected workspaces |
| --- | --- | --- |
| Avery | Walkthrough Dual Access | Shared and Executive |
| Robin | Walkthrough HR Only | HR only |

1. In each relevant provisioning app, choose **Provision on demand**, select the group and its member, then click **Provision**. Before signing in, check that the new group shows **Synced** with one eligible member in AppFlowy Admin. [Microsoft’s on-demand instructions](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/provision-on-demand)
2. Use a separate browser profile for each person. In AppFlowy Web, choose **Continue with Microsoft Entra Walkthrough** (under **More options** if needed). Complete Microsoft verification. If prompted, choose a workspace, then open the workspace menu at the upper left. Both people signed in to their existing SCIM accounts. Each also saw a personal **My Workspace**.

<a href="assets/scim-demo-walkthrough/web-sign-in.png"><img src="assets/scim-demo-walkthrough/web-sign-in.png" width="340" alt="AppFlowy Web sign-in form showing Continue with Microsoft Entra Walkthrough below the email and password options"></a>

**Avery signs in and finds both Shared and Executive**

https://github.com/user-attachments/assets/c1d4b2f1-fff7-493a-8d38-288da7a56035

<a href="assets/scim-demo-walkthrough/avery-workspaces.png"><img src="assets/scim-demo-walkthrough/avery-workspaces.png" width="280" alt="Avery’s AppFlowy workspace menu includes Shared, Executive and My Workspace"></a>
<a href="assets/scim-demo-walkthrough/robin-workspaces.png"><img src="assets/scim-demo-walkthrough/robin-workspaces.png" width="280" alt="Robin’s workspace menu includes HR and My Workspace"></a>

3. As Avery, copy the link to a page you can open in Shared. The recording uses **Getting started**. Choose a page that isn’t published or shared with Robin. Open the link in Robin’s browser. Robin should see **No access to this page** and **Request access**. [See Robin’s result](assets/scim-demo-walkthrough/robin-page-denied.png)

**Robin opens HR and tests a direct link to a Shared page**

https://github.com/user-attachments/assets/08c4bf50-e0cd-43df-b3f0-3602898badca

## Check workspace members and groups

As the setup owner, open the workspace menu and choose **Settings → People**. Use **Members** to check names and workspace roles. Use **Groups** to open a synced group and see who belongs to it. After Avery and Robin joined, the three connections accounted for **10 people and 12 workspace memberships**. Eve and Avery each belong to two demo workspaces.

| Workspace | Synced people | Synced groups | Members in Web, including the setup owner |
| --- | --- | --- | --- |
| Shared | 7 | 7 | 8 |
| HR | 3 | 3 | 4 |
| Executive | 2 | 2 | 3 |

<a href="assets/scim-demo-walkthrough/workspace-members.png"><img src="assets/scim-demo-walkthrough/workspace-members.png" width="720" alt="HR workspace People settings showing four members, three groups and Robin’s Member role"></a>

**Check Members and Groups as a workspace owner**

https://github.com/user-attachments/assets/87879b3f-d9fa-4fac-89f3-9db429192cdd

In Executive, open **Groups**. You should see **Codir** and **Walkthrough Dual Access**, each with one member. Click the pencil beside **Walkthrough Dual Access** to find Avery, then compare it with **Direct members** in Entra. [Avery in AppFlowy](assets/scim-demo-walkthrough/web-group-member.png) · [Avery in Entra](assets/scim-demo-walkthrough/entra-avery.png)

<a href="assets/scim-demo-walkthrough/web-executive-group.png"><img src="assets/scim-demo-walkthrough/web-executive-group.png" width="720" alt="Executive workspace Groups tab showing Codir and Walkthrough Dual Access, each with one member"></a>

**Find Avery in the synced Executive group**

https://github.com/user-attachments/assets/f8b189f4-fb2d-4e5e-bec7-98b7d353169f

## People and permissions

The October exercise tested eight users against nine spaces. Its screenshots call Shared **Demo Workspace** and Executive **Executive Committee Workspace**. The **HR space inside Shared** and the separate **HR workspace** have different members. Avery and Robin were added for the December sign-in recordings.

### Workspace roles

| Entra group | Purpose | Test user | Workspace role |
| --- | --- | --- | --- |
| Admin | Administer the shared company workspace | Dana Demo | Owner in Shared |
| Users | General employee access | Alice Demo | Member in Shared |
| Super_Users | Team champions with extra editing rights | Charlie Demo | Member in Shared |
| Codir | Executive committee | Eve Demo | Member in Shared and Executive |
| HR | HR team | Farah Demo | Member in Shared |
| W_RH_view | Read the confidential HR workspace | Bob Demo Updated | Member in HR |
| W_RH_edit | Edit the confidential HR workspace | Grace Demo | Member in HR |
| Product | Product team | Hugo Demo | Member in Shared |

`Users` is the Entra group assigned to Shared for general employee access. You choose its members in Entra. To keep someone HR-only, give them only the HR provisioning assignment and check for a separate Shared membership, invitation or page share.

Dana can administer Shared. Access to the instance Admin console requires a separate role. SCIM can update Dana’s mapped role. AppFlowy protects the workspace’s primary owner account and instance administrators from SCIM changes.

### Content access

The first five access columns are spaces inside Shared. HR and Executive each contain **General** and **Shared** spaces. **Edit** means the person could save a change to the test document. A Space Owner with **Full access** can also do that.

| Group | General | Demo Intelligence | Internal IT | HR space | Product | HR workspace (both spaces) | Executive workspace (both spaces) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Admin | Edit | Edit | Edit | Edit | Edit | No access | No access |
| Users | View | View | View | View | View | No access | No access |
| Super_Users | Edit | Edit | View | View | View | No access | No access |
| Codir | View | View | View | View | View | No access | Edit |
| HR | View | View | View | Edit | View | No access | No access |
| W_RH_view | No access | No access | No access | No access | No access | View | No access |
| W_RH_edit | No access | No access | No access | No access | No access | Edit | No access |
| Product | View | View | View | View | Edit | No access | No access |

**No access** means that group gives the person no access. Another group, an invitation or a direct share can still grant access.

## 4. Set space access

Sync makes a group available in AppFlowy Web. To give it access to content, configure each space as its owner.

1. Open the space menu and choose **Manage Space → General → Custom**. For a new demo space, choose **Custom** when creating it.
2. Set **Space members** to **Can edit** and **Everyone else** to **Can view**. This gives other non-Guest workspace members view access. A Guest needs a separate page share.
3. In **Members**, choose **Add** beside each editor group in the table. Give it the **Space member** role.
4. Check individual grants, especially after converting a Public space to Custom. Conversion adds existing workspace Owners as Space Owners and other non-Guest members as individual Space members. For the demo, remove individual Space member grants for everyone whose access should follow a group, including Charlie. Keep their workspace memberships. Check for direct page shares and Space Owner roles that could still allow editing.

| Workspace | Space | Groups to add as editors |
| --- | --- | --- |
| Shared | General and Demo Intelligence | Admin, Super_Users |
| Shared | Internal IT | Admin |
| Shared | HR | Admin, HR |
| Shared | Product | Admin, Product |
| HR | General and Shared | W_RH_edit |
| Executive | General and Shared | Codir |

<details>
<summary>See the Custom settings and the Super_Users group in General</summary>

<a href="assets/scim-demo-expanded/19-web-custom-space-permissions.png">
  <img src="assets/scim-demo-expanded/19-web-custom-space-permissions.png" alt="General uses Custom access with Space members Can edit and everyone else in Demo Workspace Can view" width="720">
</a>

<a href="assets/scim-demo-expanded/20-web-super-users-space-grant.png">
  <img src="assets/scim-demo-expanded/20-web-super-users-space-grant.png" alt="Super_Users is assigned as an ordinary Space member in General" width="720">
</a>

</details>

## 5. Verify access

Open a test page in each space as each of the eight people. Use the owner’s session to check what was actually saved. All **72 document checks** passed in October 2026.

| Expected access | What to try | Verified |
| --- | --- | --- |
| Edit | Add a note, reload, then find it in the owner’s session. | 13 edits saved |
| View | Try to add a note. Reopen the page as the owner and check that the attempted edit is absent. | 23 read-only pages |
| No access | Open the direct page link. AppFlowy should show an access message and hide the page content. | 36 links denied |

The workspace roles, group memberships and space grants were also checked on the server. These tests covered document editing. Database changes and permission to create spaces are separate.

<details>
<summary>See Alice’s read-only page and Bob’s HR-only access</summary>

<a href="assets/scim-demo-expanded/10-web-alice-general-view.png">
  <img src="assets/scim-demo-expanded/10-web-alice-general-view.png" alt="Alice views General Notes in Demo Workspace" width="720">
</a>

<a href="assets/scim-demo-expanded/11-web-bob-hr-view.png">
  <img src="assets/scim-demo-expanded/11-web-bob-hr-view.png" alt="Bob views General Notes in HR Workspace" width="720">
</a>

<a href="assets/scim-demo-expanded/12-web-bob-demo-denied.png">
  <img src="assets/scim-demo-expanded/12-web-bob-demo-denied.png" alt="Bob receives No access to this page when opening a Demo page directly" width="720">
</a>

</details>

<details>
<summary>See a saved edit for each editor</summary>

**Charlie** edited Demo Intelligence. **Farah** edited the HR space in Shared. **Hugo** edited Product.

<a href="assets/scim-demo-expanded/13-web-charlie-editor.png">
  <img src="assets/scim-demo-expanded/13-web-charlie-editor.png" alt="Charlie opens his saved edit in Demo Intelligence" width="720">
</a>

<a href="assets/scim-demo-expanded/14-web-farah-hr-space-editor.png">
  <img src="assets/scim-demo-expanded/14-web-farah-hr-space-editor.png" alt="Farah opens her saved edit in the HR space inside Demo Workspace" width="720">
</a>

<a href="assets/scim-demo-expanded/15-web-hugo-product-editor.png">
  <img src="assets/scim-demo-expanded/15-web-hugo-product-editor.png" alt="Hugo opens his saved edit in Product" width="720">
</a>

**Grace** edited in the HR workspace. **Eve** edited in Executive as a workspace Member. **Dana** could edit all five Shared spaces.

<a href="assets/scim-demo-expanded/16-web-grace-hr-workspace-editor.png">
  <img src="assets/scim-demo-expanded/16-web-grace-hr-workspace-editor.png" alt="Grace opens her saved edit in HR Workspace Shared" width="720">
</a>

<a href="assets/scim-demo-expanded/17-web-eve-executive-editor.png">
  <img src="assets/scim-demo-expanded/17-web-eve-executive-editor.png" alt="Eve opens her saved edit in Executive Committee Workspace" width="720">
</a>

<a href="assets/scim-demo-expanded/18-web-dana-admin-editor.png">
  <img src="assets/scim-demo-expanded/18-web-dana-admin-editor.png" alt="Dana opens her saved edit in Internal IT" width="720">
</a>

</details>

## 6. Move Charlie to another group

Charlie is moving from **Super_Users** to **HR** within Shared. The HR group grants access to the **HR space in Shared**. The separate HR workspace stays private. Adding HR first keeps Charlie assigned to the app and temporarily grants both groups’ access. Use this order only when that overlap is acceptable.

1. Add Charlie to **HR** in Entra. Let the scheduled job send the change, then confirm Charlie appears in the HR group in AppFlowy. He is still in the Shared workspace.
2. Remove Charlie from **Super_Users** in Entra. After the next scheduled delivery, AppFlowy should show **HR** with two members and **Super_Users** with zero, both **Synced**. The October permission test used **Provision on demand** to deliver these two changes. [Separate scheduled group-move test](ENTRA_SCIM_AUTO_SYNC.md#recorded-result-of-the-scheduled-move)
3. Open a fresh browser session as Charlie and check the same pages.

| Where Charlie opens a page | Before the move | After the move |
| --- | --- | --- |
| General and Demo Intelligence in Shared | Edit | View |
| HR space in Shared | View | Edit |
| Internal IT and Product in Shared | View | View |
| HR and Executive workspaces | No access | No access |

Charlie kept his account, workspace membership and earlier notes. All nine page checks passed. His new HR note saved successfully.

<details>
<summary>See the group change in Entra and AppFlowy Admin</summary>

<a href="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png">
  <img src="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png" alt="HR contains Charlie and Farah after Charlie is added" width="720">
</a>

<a href="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png">
  <img src="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png" alt="Super_Users has no members after Charlie is removed" width="720">
</a>

<a href="assets/scim-demo-expanded/23-admin-charlie-move-synced.png">
  <img src="assets/scim-demo-expanded/23-admin-charlie-move-synced.png" alt="AppFlowy shows HR with two members and Super_Users with zero, both Synced" width="720">
</a>

</details>

<details>
<summary>See Charlie’s old note and his new HR edit</summary>

<a href="assets/scim-demo-expanded/24-web-charlie-after-move-view.png">
  <img src="assets/scim-demo-expanded/24-web-charlie-after-move-view.png" alt="Charlie views Demo Intelligence after losing Super_Users membership" width="720">
</a>

<a href="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png">
  <img src="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png" alt="Charlie opens his saved HR note after joining HR" width="720">
</a>

</details>

**Use a fresh session to test a downgrade.** An already-open editor could still show locally typed text, even after reloading. The owner’s session and server checks confirmed that those edits never saved.

To undo the move, add Charlie back to **Super_Users**, verify delivery, then remove him from **HR**. All nine checks passed again. His HR note remained and seat usage stayed at **9 of 10** in the October test.

<details>
<summary>See the restored memberships</summary>

<a href="assets/scim-demo-expanded/26-admin-baseline-restored.png">
  <img src="assets/scim-demo-expanded/26-admin-baseline-restored.png" alt="Demo's six groups are restored to one eligible member each and Synced" width="720">
</a>

</details>

The [October 11 test record](assets/scim-demo/CAPTURE_NOTES.md) also shows a scheduled group move, group creation, renaming and deletion, HR viewer/editor changes, workspace removal and Owner demotion.

## 7. Connect two apps to one workspace

Staff and Partners manage their own groups but share the **Projects** workspace. Two apps in the same Entra tenant sync **Jamie Projects**. Jamie appears **once** in Projects and belongs to **both** groups.

You can start here after the [prerequisites](#1-prepare-the-demo). You don't need Shared, HR or Executive. We tested this example with Cloud and Worker **0.22.10**, Admin **0.22.5** and Web **0.22.6**. If you're upgrading, [update Cloud and Worker together](SCIM_OPERATIONS.md#upgrade-before-sharing-a-workspace).

| Entra enterprise app | Group assigned to the app | AppFlowy connection | Workspace | Default role |
| --- | --- | --- | --- | --- |
| AppFlowy Projects Staff | Staff Designers | Staff | Projects | Member |
| AppFlowy Projects Partners | Partner Designers | Partners | Projects | Member |

The previews play automatically. Select a preview to download the full-size MP4 and pause or replay any step.

### Prepare the workspace and both apps

1. In AppFlowy Web, open the workspace menu as the setup owner. Choose **Create workspace** and name it **Projects**.
2. In Entra, use one ordinary test user for Jamie. Under **Groups → New group**, create the two **Security** groups in the table. Choose **Assigned** and add Jamie directly to both.
3. Go to **Enterprise apps → New application → Create your own application**. Choose the non-gallery option and create each app. In each one, open **Users and groups → Add user/group**, select just its group and choose **Assign**.

[![Create Projects, add Jamie to both Entra groups and assign each group to its own enterprise app](assets/scim-demo-projects/projects-workspace-and-apps.webp)](assets/scim-demo-projects/projects-workspace-and-apps.mp4?raw=1)

### Add the second connection in Admin

1. In **AppFlowy Admin → Authentication → SCIM Provisioning**, copy the **Tenant URL**. Select **Add connection**, name it **Staff**, choose **Projects** and keep **Member** as the default role.
2. Scroll down to **Create connection**. Copy the one-time **Secret token** and store it securely under **Staff**.
3. Choose **Add connection** again. Enter **Partners** and select **Projects** again. Check that **Already connected to** lists **Staff**. Select **Add another directory to this workspace**, keep **Member** and create the connection. Save this token separately under **Partners**.
4. To display Jamie’s directory name in Web, open each connection’s **… → Edit connection → Managed users**, turn on **Sync workspace profile names** and save. If the names differ, the oldest eligible connection with a nonempty name takes precedence.

**Use the same Tenant URL and a different token for each app.** The token tells AppFlowy which connection is sending a change. If the list of existing connections changes while you're setting up Partners, refresh and review it again.

[![Choose Projects for both connections, confirm Staff and turn on profile names](assets/scim-demo-projects/projects-add-connections.webp)](assets/scim-demo-projects/projects-add-connections.mp4?raw=1)

<details>
<summary>Check the confirmation and the two saved connections</summary>

| Confirm the second directory | Both rows point to Projects |
| --- | --- |
| <a href="assets/scim-demo-projects/admin-confirm-partners.png"><img src="assets/scim-demo-projects/admin-confirm-partners.png" width="430" alt="Add another directory to this workspace selected for Partners with Staff already connected"></a> | <a href="assets/scim-demo-projects/admin-connections.png"><img src="assets/scim-demo-projects/admin-connections.png" width="430" alt="Partners and Staff both enabled for Projects with the Member role"></a> |

</details>

### Start both syncs in Entra

Follow these steps first in **AppFlowy Projects Staff**, then in **AppFlowy Projects Partners**.

1. Open **Provisioning → New configuration**. Select **Bearer authentication**. Enter the Tenant URL with the [Entra compatibility flag](#start-provisioning), for example `https://<your-appflowy-host>/scim/v2?aadOptscim062020`. Check the token label before pasting it into **Secret token**. Select **Test connection**, then **Create** after it succeeds. A valid token for the other connection can also pass this test.
2. In **Properties**, confirm **Sync only assigned users and groups**. Under **Attribute mapping**, check **Users** and **Groups** against the [mapping tables](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope). Both apps must send the same stable sign-in email as `userName`. We used `userPrincipalName` for Jamie and mapped `objectId` to `externalId`.
3. Save the mappings. In **Overview**, select **Start provisioning → Yes**. Refresh until **Initial sync completed** appears. Each app should report **1 user** and **1 group**.

[![Test the connection, limit the scope, check both mappings and start provisioning](assets/scim-demo-projects/projects-start-sync.webp)](assets/scim-demo-projects/projects-start-sync.mp4?raw=1)

### Check the result in Admin and Web

1. In **SCIM Provisioning**, open the **1 SCIM group** link for each connection. Staff should show **Staff Designers** and Partners should show **Partner Designers**. Both showed **Synced** and **1 / 1 eligible**.
2. In AppFlowy Web, open **Projects → Settings → People → Members**. The list showed the setup owner and a single **Member** entry for Jamie. The two assignments use one AppFlowy user seat.
3. Open **Groups**. Use the pencil beside each group to check that Jamie appears in both. The labels `Staff #1` and `Partners #2` identify the source of each group. Your numbers may differ.

[![Check each connection in Admin, then find Jamie once under Members and in both groups in Web](assets/scim-demo-projects/projects-verify-sync.webp)](assets/scim-demo-projects/projects-verify-sync.mp4?raw=1)

<details>
<summary>Compare the results in Entra, Admin and Web</summary>

| Entra and Admin | Staff | Partners |
| --- | --- | --- |
| Entra overview | <a href="assets/scim-demo-projects/entra-staff.png"><img src="assets/scim-demo-projects/entra-staff.png" width="360" alt="Staff initial sync completed with one user and one group"></a> | <a href="assets/scim-demo-projects/entra-partners.png"><img src="assets/scim-demo-projects/entra-partners.png" width="360" alt="Partners initial sync completed with one user and one group"></a> |
| Admin group sync | <a href="assets/scim-demo-projects/admin-staff.png"><img src="assets/scim-demo-projects/admin-staff.png" width="360" alt="Staff Designers synced to Projects with one eligible member"></a> | <a href="assets/scim-demo-projects/admin-partners.png"><img src="assets/scim-demo-projects/admin-partners.png" width="360" alt="Partner Designers synced to Projects with one eligible member"></a> |

| Web · Members | Web · Groups |
| --- | --- |
| <a href="assets/scim-demo-projects/projects-members.png"><img src="assets/scim-demo-projects/projects-members.png" width="430" alt="Projects has the setup owner and one Member entry for Jamie Projects"></a> | <a href="assets/scim-demo-projects/projects-groups.png"><img src="assets/scim-demo-projects/projects-groups.png" width="430" alt="Two groups with different connection labels and one member each"></a> |

</details>

If both groups appear under one connection, check that each Entra app has its own token. If one group is missing, check that app’s **Provisioning logs** before using [Retry sync](SCIM_OPERATIONS.md#check-sync-status).

### Give each group its own space

1. As the Projects owner, use **New page → Create a new space** to create **Staff Studio** and **Partner Studio**. For each, choose **Custom**, set **Space members** to **Can edit** and **Everyone else in Projects** to **No access**.
2. In **Staff Studio → Manage Space → Members**, search for `Designers`. [Check the connection label](assets/scim-demo-projects/group-picker.png) and choose **Add** beside `Staff Designers (Staff #1)`. Keep **Space member** as the role.
3. In **Partner Studio**, repeat with `Partner Designers (Partners #2)`. We verified both grants in Web as the workspace owner.

[![Set Custom permissions and add the matching group to each space](assets/scim-demo-projects/projects-space-access.webp)](assets/scim-demo-projects/projects-space-access.mp4?raw=1)

To test as Jamie, allow Jamie to use your [sign-in app](#sign-in-with-microsoft) and try editing a document in each space. With both grants, Jamie should be able to edit both.

If you move someone between directories, **confirm the destination has synced first**. Removing one assignment withdraws its group grants. AppFlowy recalculates the role from the remaining grants and any manual role limit. [Workspace offboarding](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion) starts when the last connection withdraws access.

## 8. Monitor Entra and renew SCIM access

**Monitoring** tells you whether Entra ran the provisioning job. **Automatic renewal** lets Entra request short-lived SCIM tokens. You can use either feature independently. Neither changes how people sign in.

We tested job monitoring with a pre-release build of **Cloud 0.22.12** and **Admin 0.22.6**. Check that your Cloud build supports [Entra monitoring](ENTRA_SCIM_OPERATIONS.md). In **AppFlowy Admin → Authentication → SCIM Provisioning**, look for **Microsoft Entra** under the connection name.

For a separate test, create a workspace called **SCIM Lab**. Follow [step 2](#2-connect-entra) with one connection named **SCIM Lab** and one enterprise app named **AppFlowy SCIM Lab**. Assign only **SCIM Lab Editors**, a group with one direct member other than the workspace owner. Set the scope and mappings, then stop before **Start provisioning**. If you’re monitoring an existing job, leave it running.

### Monitor provisioning

1. In the enterprise app, open **Provisioning → Overview**. Copy **Service principal object id** and **Job ID**. These identify the job Cloud will check.
2. Under **App registrations**, create a separate single-tenant app for the reader. In **API permissions → Add a permission → Microsoft Graph → Application permissions**, select **Synchronization.Read.All**. Choose **Add permissions** and grant admin consent. This gives the reader tenant-wide read access to provisioning jobs. The demo checks only SCIM Lab.

[![Grant the Graph reader permission to check job health](assets/scim-demo-lab/scim-lab-graph-reader.webp)](assets/scim-demo-lab/scim-lab-graph-reader.mp4?raw=1)

3. In the reader app, open **Certificates & secrets → New client secret**. Store the **Value** in a secret manager and note its expiry. Ask your operator to [configure Cloud](ENTRA_SCIM_OPERATIONS.md#3-configure-cloud) with the SCIM Lab connection ID, tenant ID and `monitor` settings. Use the reader’s client ID and secret and the two job identifiers. Set `compare_assignments` to `false` and omit `federation` for this test.
4. In AppFlowy Admin, select **Microsoft Entra** under **SCIM Lab**. If the job is **Paused**, open **Provisioning → Overview** in Entra and select **Start provisioning**. Once a cycle succeeds, select **Refresh** and note **Last cycle completed time**.
5. Cloud checks Microsoft Graph about every five minutes. After the next check, reopen **Microsoft Entra** in AppFlowy Admin. Look for **Active** and **Succeeded**. Compare **Last successful run** with the same successful cycle in Entra, allowing for time zones. In the video, both show **9:55:11 PM**.

[![Start provisioning, compare the latest successful run in Entra and Admin, then check the group in AppFlowy Web](assets/scim-demo-lab/scim-lab-job-health.webp)](assets/scim-demo-lab/scim-lab-job-health.mp4?raw=1)

6. In Admin, close the panel and select **1 SCIM group**. **SCIM Lab Editors** should show **Synced** and **1 / 1 eligible**. **Last directory change** can be earlier than the last run if the group stayed the same.
7. In **AppFlowy Web → Settings → People → Groups**, confirm that **SCIM Lab Editors** has one member. The **Members** tab shows two people because it also counts the workspace owner.

A successful job alone cannot confirm that every assignment arrived. If a person is missing, check **Provisioning logs** in Entra. [Assignment comparison](ENTRA_SCIM_OPERATIONS.md#1-choose-your-checks) is optional and requires additional permissions. **Retry sync** only reapplies data AppFlowy already received.

### Renew SCIM access automatically

Open the enterprise app’s **Provisioning → Connectivity → Select authentication method**. Look for **Workload Identity Federation**.

[![Check the renewal settings in Admin and the available authentication methods in Entra](assets/scim-demo-lab/scim-lab-renewal-check.webp)](assets/scim-demo-lab/scim-lab-renewal-check.mp4?raw=1)

**If the option is missing**, keep **Bearer authentication** and [rotate the static token before it expires](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token). SCIM Lab offered only Bearer and OAuth2 client credentials. The video shows this check. **We could not verify automatic renewal in this app.**

**If the option is available**, follow these steps.

1. Select **Workload Identity Federation** and [prepare a dedicated workload identity](ENTRA_SCIM_OPERATIONS.md#2-prepare-workload-identity) for this connection. Keep the current static token available for rollback.
2. Ask the operator to [add the `federation` block](ENTRA_SCIM_OPERATIONS.md#3-configure-cloud) and recreate Cloud. In AppFlowy Admin, reopen **Microsoft Entra** and check **Automatic token renewal**.
3. Copy **Client identifier**, **Token endpoint** and **Tenant URL** into Entra. Select **Test connection** and save only after the test succeeds.
4. Sync a test group and confirm it in AppFlowy. Wait more than one hour, add a second test member in Entra and [check that the change arrives](ENTRA_SCIM_OPERATIONS.md#4-test-the-connection) without replacing a token. Temporary tokens last at most one hour.

Automatic renewal covers temporary SCIM access tokens only. **Token expires** in Admin refers to the static token. If you use Graph monitoring, replace the reader’s client secret separately before it expires.

## 9. Change a sign-in email

Taylor Reed becomes Taylor Chen. Entra uses Taylor’s **Object ID** to find the same AppFlowy account after the address changes. Changing **Display name** alone leaves the email unchanged.

We tested a same-domain change on a pre-release build of **0.22.15** with **Admin and Web 0.22.6**. Email changes are **off by default**. The new address applies across all of the person’s workspaces. Check the [server requirements](SCIM_OPERATIONS.md#change-a-sign-in-email) before starting.

### Prepare one test account

1. Create a workspace and a [SCIM connection](#create-a-connection-in-appflowy-admin), both called **Email Change Lab**. Use **Member** as the default role. Under **… → Edit connection → Managed users**, turn on **Sync workspace profile names** so Web also shows the new name. Leave **Accept roles from SCIM** off and save.
2. In Entra, create **Taylor Reed** with the sign-in address `taylor.reed.demo@<your-test-domain>`. Add Taylor directly to a new security group called **Email Change Editors**. Use a fresh account without admin privileges, workspace ownership or a separate sign-in identity such as OIDC.
3. Create one non-gallery enterprise app called **AppFlowy Email Change**. Assign only that group. [Test and save the connection](#start-provisioning) and choose **Sync only assigned users and groups**. Leave provisioning stopped until you finish the **ID matching** steps below.
4. Ask the server operator to allow this connection to change sign-in emails for the test domain. Only grant this permission to a directory you trust to manage those addresses.

<details>
<summary>Server setup for this one-connection example</summary>

Upgrade Backup first if you use it, then GoTrue and Cloud, in that order. GoTrue and Cloud must support SCIM email changes and share a PostgreSQL database. Wait for all replicas and migrations to finish **before** enabling the rule.

In **AppFlowy Admin → SCIM Provisioning**, copy the ID directly below **Email Change Lab** in the **Name** column. The **Workspace** column shows a different ID.

Save this example as `docker-compose.email.yml` beside `docker-compose.yml`. Replace the sample connection ID and domain. For a domain change, list both exact domains. If you already have email rules, add an entry to the existing list instead.

```yaml
services:
  appflowy_cloud:
    environment:
      APPFLOWY_SCIM_EMAIL_CHANGE_RULES: >-
        [{"connection_id":"11111111-1111-4111-8111-111111111111","domains":["example.org"]}]
```

On Linux, append `:docker-compose.email.yml` to the existing `COMPOSE_FILE` value in `.env`. Keep any Backup and version overrides. From the deployment directory, run the following commands.

```sh
docker compose config --quiet
docker compose up -d --no-deps appflowy_cloud
```

With this connection’s token, the SCIM User schema should show `userName` as `readWrite`. This confirms Cloud loaded the rule. Public discovery still shows `immutable`. Test an actual update to verify the full setup.

If several connections manage the same person, [configure the related connections](SCIM_OPERATIONS.md#2-allow-the-change-on-cloud) before proceeding.

</details>

### Match by ID before the first sync

For an existing account, first verify that the SCIM user’s `externalId` already matches the Entra user’s **Object ID**. Stop if it is missing or different.

In the new app, open **Provisioning → Attribute mapping → Users**. Keep these four mappings. Remove any mapping that writes to `emails`.

| Entra source | AppFlowy field | Setting |
| --- | --- | --- |
| `objectId` | `externalId` | Match on this field only, with precedence **1**. |
| `userPrincipalName` | `userName` | Choose **Always** and clear **Match objects using this attribute**. |
| `displayName` | `displayName` | Choose **Always**. |
| Entra’s default `IsSoftDeleted` expression | `active` | Keep the default expression for offboarding. |

If `userName` already has priority **1**, give `externalId` priority **2** temporarily. Select **Apply**, clear matching on `userName` and apply again. Set `externalId` to **1**, then **Apply → Save → Yes**.

[![Set up a permanent matching ID in Entra and start the first sync](assets/scim-demo-email/match-by-object-id.webp)](assets/scim-demo-email/match-by-object-id.mp4?raw=1)

<a href="assets/scim-demo-email/user-mappings.png"><img src="assets/scim-demo-email/user-mappings.png" width="640" alt="Final Entra user mappings with matching precedence 1 only on externalId"></a>

Under **Groups**, keep the [group mappings from step 2](#start-provisioning) with **displayName** as the match. Select **Overview → Start provisioning**. Wait for the first sync, then open **AppFlowy Web → Settings → People**. Check that Taylor Reed appears once and belongs to **Email Change Editors**.

### Change the address and verify the result

1. In **Entra ID → Users**, open Taylor Reed and select **Edit properties → Identity**. Change **Display name** to **Taylor Chen** and **User principal name** from `taylor.reed.demo` to `taylor.chen.demo` on your test domain. Select **Save**.
2. In the enterprise app, open **Provisioning → Provision on demand**. Select Taylor Chen and click **Provision**.
3. Open **Perform action → Modified attributes**. Look for **was updated** and a change to `userName`. If a scheduled sync ran first, find the update in **Provisioning logs**. If Entra tries to create a user, pause provisioning and check the matching rule and stored `externalId` before retrying.
4. As the workspace owner, refresh **AppFlowy Web → Settings → People**. Under **Members**, check the new address and the **Member** role. Under **Groups**, select the pencil beside **Email Change Editors** and check that Taylor Chen is still its only member.

[![Change Taylor’s sign-in email, provision on demand and check the existing membership in AppFlowy Web](assets/scim-demo-email/change-sign-in-email.webp)](assets/scim-demo-email/change-sign-in-email.mp4?raw=1)

Entra updated the existing account. AppFlowy, GoTrue and SCIM each had one record at the new address and none at the old address. The account IDs, role and group membership stayed the same. In **AppFlowy Admin → SCIM Provisioning**, selecting **1 SCIM group** beside **Email Change Lab** still showed **Synced**.

<a href="assets/scim-demo-email/group-sync.png"><img src="assets/scim-demo-email/group-sync.png" width="640" alt="AppFlowy Admin shows Email Change Editors synced with one eligible member after the email change"></a>

We verified the change as the workspace owner. **We did not sign in as Taylor after the change.** Before rolling out, have the person sign in with the new address and open an existing page. For linked SAML accounts, keep the same subject ID and send the updated email claim.

Existing sessions can no longer refresh and old recovery links stop working. Access tokens already issued can remain valid until they expire.

## Current limitations

| If you need this | What the tested setup allows |
| --- | --- |
| Change a sign-in email on any account | [Step 9](#9-change-a-sign-in-email) requires an authorized connection and a stable ID. Protected administrators, primary owners of managed workspaces and accounts with an independent sign-in identity are excluded. Never delete and recreate a user to change their email. |
| Some groups edit, some groups view, and everyone else is denied in the same space | Ordinary members of a Custom space share one permission level. This example lets the editor groups edit and other non-Guest workspace members view. |
| Only selected groups can create spaces or workspaces | The tested clients cannot reserve workspace creation for Admin or space creation for Admin and W_RH_edit. The View and Edit checks above cover existing documents. |
| Admin automatically edits every existing and future space | Creating a Custom space gives current workspace Owners explicit Space Owner access. Later promotions and demotions leave those grants unchanged. Check each space separately. Workspace Owners have no automatic access to Private spaces. |
| A group blocks access granted elsewhere | Leaving a group removes the access provided by that group. Other memberships or direct page shares can still give access. |

The Shared, HR and Executive recordings and the December 11, 2026 membership checks used Cloud, Worker and Search **0.22.8**, Admin **0.22.4** and Web **0.22.5**. The 72 document-permission checks and Charlie’s move ran on a separate October local build. [October test details](assets/scim-demo-expanded/CAPTURE_NOTES.md)

## Quick reference

### Directory and provisioning

| Term | Meaning in this guide |
| --- | --- |
| Microsoft Entra ID / tenant | Entra ID is Microsoft’s directory of users, groups and apps. A tenant is one organization’s directory. **Single-tenant** limits sign-in to accounts in that directory. |
| Security group / direct member | A set of people you can assign together. With **Assigned** membership, you choose the people. A direct member is added to the group itself. |
| Enterprise app / app registration | In **Enterprise apps**, you assign groups and configure provisioning. In **App registrations**, you configure Microsoft sign-in. The sign-in app appears in both places. **Non-gallery** means you create the app without a preset. |
| SCIM / provisioning | SCIM stands for *System for Cross-domain Identity Management*. Entra uses it to create and update AppFlowy users, groups and memberships. |
| SCIM connection / Tenant URL / secret token | Each connection targets one workspace. Several connections can target the same workspace. The Tenant URL is the server’s SCIM address. The secret token identifies and authenticates the connection. |
| Mappings / provisioning scope | Mappings choose which details Entra sends, such as a group’s name or members. Scope chooses which people and groups it sends. |
| Object ID / `externalId` | An Object ID identifies an Entra account for its lifetime in that tenant. In step 9, Entra sends this ID as `externalId` and uses it to match the account. |
| User principal name (UPN) / `userName` | A UPN is a Microsoft sign-in name. In step 9 we map it to `userName`, the AppFlowy sign-in email. |
| Scheduled sync / Provision on demand | Entra sends changes automatically on a schedule. **Provision on demand** sends the selected user or group now. |
| Synced / Refresh status / Retry sync | **Synced** means the group name and eligible members match the latest data AppFlowy received. **Refresh status** checks that comparison. **Retry sync** reapplies data already received. |
| Microsoft Graph / provisioning job | Microsoft Graph lets Cloud read the status of the task that sends changes from Entra. With extra permissions, Cloud can compare assigned users, groups and direct memberships. |
| Workload identity | An identity the Entra provisioning service uses to request temporary access to one SCIM connection. |

### Microsoft sign-in

| Term | Meaning in this guide |
| --- | --- |
| OIDC / OAuth | OpenID Connect (OIDC) uses OAuth to let Microsoft verify who is signing in. In AppFlowy’s **OIDC / OAuth** menu, this demo uses **OIDC**. |
| Client ID / client secret | The ID identifies the sign-in app. The secret proves to Microsoft that AppFlowy is using that registration. Entra gives you a **Value** to copy. |
| Redirect URI / issuer | The redirect URI is where Microsoft sends the browser back to AppFlowy. The issuer is the Microsoft address for the tenant that verifies the sign-in. |
| ID token / claim | The ID token is Microsoft’s signed confirmation of who signed in. A claim is a detail it contains, such as the person’s email. |
| Scopes / delegated permissions / admin consent | Scopes such as `openid`, `profile` and `email` say what the sign-in app requests for a user. Entra lists these under **Microsoft Graph → Delegated permissions**. Admin consent approves the requested permissions for the organization. |
| MFA | Multifactor authentication, an extra identity check during sign-in, such as a prompt in Microsoft Authenticator. |

### Which role means what?

| Term | Meaning in AppFlowy |
| --- | --- |
| Workspace / space | A workspace has its own members and roles. A space groups pages inside that workspace and can have its own access settings. |
| Entra application User / AppFlowy workspace role | An Entra app assignment puts a person in scope. In AppFlowy, a **Member** belongs to the workspace and an **Owner** can administer it. An **instance administrator** manages the self-hosted installation. |
| Group role mapping | A rule in AppFlowy Admin that gives a synced group a workspace role, such as Admin → Owner in Shared. |
| Custom / Space members / Everyone else | In a Custom space, one setting applies to all ordinary space members, including people added through groups. **Everyone else** applies to other non-Guest workspace members. Space owners have **Full access**. |
| Seat / P1 or P2 | A seat is capacity for a user on the AppFlowy license. P1 and P2 are Microsoft Entra license plans. |
