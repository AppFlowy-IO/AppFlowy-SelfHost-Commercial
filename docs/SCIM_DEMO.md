# Connect Microsoft Entra groups to AppFlowy workspaces

[Documentation](README.md) / [SCIM setup](SCIM.md) / [Entra setup](ENTRA_SCIM_AUTO_SYNC.md)

One company can use **one Microsoft Entra tenant** for several AppFlowy workspaces. This walkthrough uses **four Entra applications**.

| Entra application | What it does |
| --- | --- |
| Shared, HR and Executive (three provisioning apps) | Each sends its assigned groups to one AppFlowy workspace through a separate SCIM connection and token. |
| Microsoft sign-in (one app) | People sign in once and can open the workspaces their groups give them access to. |

For example, Avery can open Shared and Executive. Robin can open HR. If Robin follows Avery’s link to a Shared page, AppFlowy shows **No access to this page**.

## Contents

| To do this | Go to |
| --- | --- |
| Set up the three workspaces | [1. Prepare the demo](#1-prepare-the-demo) · [2. Connect Entra](#2-connect-entra) |
| See what Entra sent | [3. Check synchronization](#3-check-synchronization) |
| Test the experience as a user or owner | [Sign in with Microsoft](#sign-in-with-microsoft) · [Check workspace members and groups](#check-workspace-members-and-groups) |
| Give groups different access to pages | [People and permissions](#people-and-permissions) · [4. Set space access](#4-set-space-access) |
| Check that permissions work | [5. Verify access](#5-verify-access) · [6. Move Charlie to another group](#6-move-charlie-to-another-group) |
| Check a limitation or look up a term | [Current limitations](#current-limitations) · [Quick reference](#quick-reference) |

Press **Play** beneath a step. Each video keeps the whole application window in view. Follow the yellow outline and the caption below it. Use the player’s full-screen button for a closer look, or select a screenshot to enlarge it.

## 1. Prepare the demo

For a fresh server, set up AppFlowy at an HTTPS address and activate your license first. [Docker Compose setup](docker-compose.md) · [License activation](LICENSE_INVITE_CODE.md)

1. Sign in to `https://<your-appflowy-host>/console` as the instance administrator. For a new Docker Compose installation, use the account configured by `GOTRUE_ADMIN_EMAIL` and `GOTRUE_ADMIN_PASSWORD` in your `.env` file. Open **Upgrade Plan** and check your seats. The recorded instance had 50. A person in two workspaces uses one user seat.
2. Open AppFlowy Web at `https://<your-appflowy-host>/login` as a separate setup owner. Open the workspace menu at the upper left and choose **Create workspace**. Create **Shared**, **HR** and **Executive**. Keep this owner outside the groups you sync. The recordings prefix each name with **SCIM Walkthrough -**.
3. Open the [Microsoft Entra admin center](https://entra.microsoft.com) with an account that can manage apps and groups. Group assignment requires **Entra ID P1 or P2**. The demo used P1. Microsoft must be able to reach your AppFlowy SCIM address over HTTPS. [Group-assignment requirements](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal)
4. Use ordinary test accounts for the [eight group members](#workspace-roles) and the two [sign-in tests](#test-two-different-people). To create one, open **Entra ID → Users → New user → Create new user**. Enter a sign-in name and display name, save the temporary password privately, then choose **Review + create → Create**. [Microsoft’s user setup guide](https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users)
5. For the page-permission exercise, open each workspace in AppFlowy Web. Use **New page → Create a new space** for any of the [nine spaces](#content-access) you still need. In each space, add a **Document**, give it a recognizable title such as **General Notes**, and save its link for the access tests.

If your users come from on-premises Windows Active Directory, start with the [Windows AD setup guide](AD_SCIM_AUTO_SYNC.md).

## 2. Connect Entra

### Create a connection in AppFlowy Admin

1. Open **Authentication → SCIM Provisioning**. Copy the **Tenant URL**.
2. Under **SCIM Connections**, select **Add connection** and name it **Entra Walkthrough - Shared**. Select the **Shared** workspace and make **Member** the default role.
3. For Shared, add a group role mapping from **Admin** to **Owner**. Save the connection and store its one-time token in a password manager.
4. Repeat for **HR** and **Executive**, keeping **Member** as the default. All three connections use the same Tenant URL. Label each token with its workspace so you can enter it in the matching Entra app.

<a href="assets/scim-demo-walkthrough/admin-role-mapping.png"><img src="assets/scim-demo-walkthrough/admin-role-mapping.png" width="600" alt="Shared connection settings showing the default Member role and the Admin to Owner mapping"></a>

The [connection video](#start-provisioning) shows the AppFlowy steps first, then the matching Entra settings.

### Create the groups and assign them to applications

1. Open **Entra ID → Groups → New group**. Choose **Security** and **Assigned** membership, enter the first [group name](#workspace-roles), and add its test user under **Members**. Select **Create**. Repeat for all eight groups. [See the membership setting](assets/scim-demo-walkthrough/entra-assigned-membership.png)

**Check an Entra group’s membership type and direct members** · [MP4, 24 seconds](assets/scim-demo-walkthrough/directory-group-membership.mp4)

https://github.com/user-attachments/assets/64f73f9c-f63b-415e-a87e-9b00e3ee125a

2. Open **Enterprise apps → New application → Create your own application**. Name the first app **AppFlowy SCIM Walkthrough - Shared** and choose the **non-gallery** option. Create a second app for HR and a third for Executive.

<a href="assets/scim-demo-walkthrough/entra-create.png"><img src="assets/scim-demo-walkthrough/entra-create.png" width="560" alt="Entra non-gallery creation form with a workspace-specific application name"></a>

**Create a provisioning application for one workspace** · [MP4, 18 seconds](assets/scim-demo-walkthrough/create-application.mp4)

https://github.com/user-attachments/assets/48bcaa42-4cba-467d-8d50-1f74d265750d

3. In each app, open **Users and groups → Add user/group**. Select the groups in its row below and click **Assign**.

| Provisioning app | Entra groups to assign |
| --- | --- |
| Shared | Admin, Users, Super Users, Codir, HR, Product |
| HR | W_RH_view, W_RH_edit |
| Executive | Codir |

**Codir** is assigned twice, so eight Entra groups produce nine workspace groups. The December recordings spell **Super Users** with a space. The October permission exercise uses **Super_Users**. Use the name shown in your directory.

**Assign groups to the Entra applications** · [MP4, 25 seconds](assets/scim-demo-walkthrough/assign-groups.mp4)

https://github.com/user-attachments/assets/944f7c94-4523-48df-9d2c-0b27845d47fa

<details>
<summary>Compare the three assignment lists in Entra</summary>

| Shared | HR | Executive |
| --- | --- | --- |
| <a href="assets/scim-demo-walkthrough/assign-shared.png"><img src="assets/scim-demo-walkthrough/assign-shared.png" width="260" alt="Six selected groups for Shared"></a> | <a href="assets/scim-demo-walkthrough/assign-hr.png"><img src="assets/scim-demo-walkthrough/assign-hr.png" width="230" alt="HR application assignments for W_RH_view and W_RH_edit"></a> | <a href="assets/scim-demo-walkthrough/assign-executive.png"><img src="assets/scim-demo-walkthrough/assign-executive.png" width="200" alt="Executive application assignment for Codir"></a> |

</details>

### Start provisioning

1. In the **Shared** enterprise app, open **Provisioning → New configuration** (or **Connect your application**). Choose **Bearer authentication**, enter the **Tenant URL** and paste Shared’s token into **Secret token**. The scheduled demo used `https://<your-appflowy-host>/scim/v2?aadOptscim062020`. [Microsoft’s SCIM compatibility guidance](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility)
2. Click **Test connection**. After it succeeds, save. If it fails, check that Entra can reach the URL and that you copied the whole token. [Successful connection test](assets/scim-demo-walkthrough/entra-test-success.png)
3. Under **Attribute mapping**, enable **Users** and **Groups**. For users, map their stable sign-in email to `userName`. For groups, map `displayName`, `members` and `objectId → externalId`. Under **Properties**, select **Sync only assigned users and groups**. [See the full mapping tables](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope)
4. Click **Start provisioning**. Repeat in the HR and Executive apps with their own tokens. Open **Provisioning logs** in each app to see what it sent.

**Connect AppFlowy Admin to Entra provisioning** · [MP4, 47 seconds](assets/scim-demo-walkthrough/connect-provisioning.mp4)

https://github.com/user-attachments/assets/9ada876d-6821-474c-9e05-ffc80bc1394f

Watch from the beginning for AppFlowy Admin, or skip to **0:26** for the Entra connection test and provisioning settings.

<a href="assets/scim-demo-walkthrough/entra-credentials.png"><img src="assets/scim-demo-walkthrough/entra-credentials.png" width="640" alt="Entra provisioning form with Tenant URL, Secret token and Test connection"></a>

<a href="assets/scim-demo-walkthrough/entra-scope.png"><img src="assets/scim-demo-walkthrough/entra-scope.png" width="560" alt="Provisioning scope set to Sync only assigned users and groups"></a>

## 3. Check synchronization

In **AppFlowy Admin → SCIM Provisioning**, select **SCIM groups** beside a connection. Compare each group’s name and member count with Entra. After the first scheduled sync, every group in this table showed **Synced** and had one eligible member.

| Workspace | Groups | People |
| --- | --- | --- |
| Shared | 6 | 6 |
| HR | 2 | 2 |
| Executive | 1 | 1 |

<a href="assets/scim-demo-walkthrough/synced-shared.png"><img src="assets/scim-demo-walkthrough/synced-shared.png" width="550" alt="Shared group monitor showing six groups, one eligible member each, all Synced"></a>

[See the Executive result](assets/scim-demo-walkthrough/synced-executive.png)

**Check the Shared workspace after a new group syncs** · [MP4, 18 seconds](assets/scim-demo-walkthrough/check-sync.mp4)

https://github.com/user-attachments/assets/ecb9114b-9c77-43d7-beb7-e6d3df202685

If a change is missing, check **Provisioning logs** in Entra. Use **Provision on demand** there to send a change now. If AppFlowy already received the group and shows **Needs attention**, select **Retry sync**, then **Refresh status**. [SCIM troubleshooting](SCIM_OPERATIONS.md)

## Sign in with Microsoft

Use a fourth Entra application for sign-in. The three provisioning apps continue to control workspace membership.

1. In **Entra ID → App registrations → New registration**, create a **single-tenant** app. Choose the **Web** platform and enter `https://<your-appflowy-host>/gotrue/callback` as the **Redirect URI**. Copy its **Application (client) ID** and **Directory (tenant) ID**.
2. Under **Certificates & secrets**, create a client secret and save its **Value** privately. Under **Token configuration**, add the **email** optional claim to the **ID token**. Use the same user email for sign-in and SCIM.
3. In **API permissions → Add a permission → Microsoft Graph → Delegated permissions**, add `openid`, `profile` and `email`. Have an authorized administrator review these permissions and choose **Grant admin consent**. This also resolves the **Need admin approval** prompt for this setup. [Microsoft’s consent instructions](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/grant-admin-consent)
4. Open this same sign-in app under **Enterprise apps → Properties**. Set **Assignment required?** to **Yes**. Under **Users and groups**, assign the groups allowed to sign in. Assign all eight test groups here if you plan to try the full permission table.
5. In **AppFlowy Admin → Authentication → OIDC / OAuth → Add provider**, select **OIDC**. Enter the following values, save and enable the provider. [AppFlowy sign-in guide](OIDC.md)

| AppFlowy field | Value for this example |
| --- | --- |
| Display name / identifier | **Microsoft Entra Walkthrough** / `entra-walkthrough` |
| Client ID / client secret | Application ID and secret **Value** from the sign-in app |
| Issuer | `https://login.microsoftonline.com/<tenant-id>/v2.0` |
| Scopes | `openid profile email` |

<a href="assets/scim-demo-walkthrough/oidc-enabled.png"><img src="assets/scim-demo-walkthrough/oidc-enabled.png" width="620" alt="AppFlowy Admin lists Microsoft Entra Walkthrough as an enabled OIDC provider"></a>

**Configure Microsoft sign-in in Entra and AppFlowy Admin** · [MP4, 30 seconds](assets/scim-demo-walkthrough/configure-sign-in.mp4)

https://github.com/user-attachments/assets/89a610bc-1fd2-466c-b9b9-2271a91fce97

### Test two different people

Add two test users to these new groups. Assign both groups to the **sign-in app**. For **provisioning**, assign each group only to the apps in its row.

| Test user | Entra group | Provisioning apps and expected workspaces |
| --- | --- | --- |
| Avery | Walkthrough Dual Access | Shared and Executive |
| Robin | Walkthrough HR Only | HR only |

1. In each relevant provisioning app, choose **Provision on demand**, select the group and its member, then click **Provision**. Confirm the group and user appear in AppFlowy Admin before signing in. [HR group monitor](assets/scim-demo-walkthrough/synced-hr.png) · [Microsoft’s on-demand instructions](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/provision-on-demand)
2. Use a separate browser profile for each person. In AppFlowy Web, choose **More options → Continue with Microsoft Entra Walkthrough**. Complete Microsoft verification and open the workspace menu. Both people signed in to their existing SCIM accounts. Each also saw a personal **My Workspace**.

<a href="assets/scim-demo-walkthrough/web-sign-in.png"><img src="assets/scim-demo-walkthrough/web-sign-in.png" width="370" alt="Continue with Microsoft Entra Walkthrough in AppFlowy Web"></a>

**Avery signs in and finds both Shared and Executive** · [MP4, 20 seconds](assets/scim-demo-walkthrough/microsoft-login.mp4)

https://github.com/user-attachments/assets/c1d4b2f1-fff7-493a-8d38-288da7a56035

<a href="assets/scim-demo-walkthrough/avery-workspaces.png"><img src="assets/scim-demo-walkthrough/avery-workspaces.png" width="280" alt="Avery’s AppFlowy workspace menu includes Shared, Executive and My Workspace"></a>
<a href="assets/scim-demo-walkthrough/robin-workspaces.png"><img src="assets/scim-demo-walkthrough/robin-workspaces.png" width="280" alt="Robin’s workspace menu includes HR and My Workspace"></a>

3. As Avery, open **Getting started** in Shared and copy the page link. Open it in Robin’s browser. Robin should see **No access to this page** and **Request access**. [See Robin’s result](assets/scim-demo-walkthrough/robin-page-denied.png)

**Robin opens HR and tests a direct link to a Shared page** · [MP4, 21 seconds](assets/scim-demo-walkthrough/hr-only-access.mp4)

https://github.com/user-attachments/assets/08c4bf50-e0cd-43df-b3f0-3602898badca

## Check workspace members and groups

As the setup owner, open **Settings → People** in each workspace. Check **Members** for people and roles, then **Groups** for the synced groups. After Avery and Robin joined, the three connections accounted for **10 people and 12 workspace memberships**.

| Workspace | Synced people | Synced groups | Members in Web, including the setup owner |
| --- | --- | --- | --- |
| Shared | 7 | 7 | 8 |
| HR | 3 | 3 | 4 |
| Executive | 2 | 2 | 3 |

<a href="assets/scim-demo-walkthrough/workspace-members.png"><img src="assets/scim-demo-walkthrough/workspace-members.png" width="680" alt="People tabs and member-role entries from each of the three workspaces"></a>

**Check Members and Groups as a workspace owner** · [MP4, 24 seconds](assets/scim-demo-walkthrough/members-and-groups.mp4)

https://github.com/user-attachments/assets/87879b3f-d9fa-4fac-89f3-9db429192cdd

In Executive, open **Groups → Walkthrough Dual Access**. Avery appears here and under **Direct members** in Entra. The screenshot below shows Executive before Avery’s group arrived. [Avery in Entra](assets/scim-demo-walkthrough/entra-avery.png) · [Avery in AppFlowy](assets/scim-demo-walkthrough/web-group-member.png)

<a href="assets/scim-demo-walkthrough/web-executive-group.png"><img src="assets/scim-demo-walkthrough/web-executive-group.png" width="570" alt="Executive workspace People settings with the Groups tab showing Codir and one member"></a>

**Find Avery in the synced Executive group** · [MP4, 20 seconds](assets/scim-demo-walkthrough/workspace-group-member.mp4)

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

`Users` is a group you manage in Entra. If you automatically add employees to it, configure that rule in Entra. To keep someone HR-only, give them just the HR assignment and check for a separate Shared membership or invitation.

Dana can administer Shared. The instance Admin console is a separate role. AppFlowy protects the original workspace owner and instance administrators from SCIM changes.

### Content access

These are the results for the test pages. The first five columns are spaces inside Shared. HR and Executive each contain **General** and **Shared** spaces.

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

1. As the workspace owner, open a space in AppFlowy Web. Under **Manage Space → General**, choose **Custom**.
2. Set **Space members** to **Can edit** and **Everyone else** to **Can view**.
3. Open **Members**, find each editor group in the table, and choose **Add**. Give it the **Space member** role. Other people in that workspace can already view the space. People outside the workspace receive no access from this setting.

| Workspace | Space | Groups to add as editors |
| --- | --- | --- |
| Shared | General and Demo Intelligence | Admin, Super_Users |
| Shared | Internal IT | Admin |
| Shared | HR | Admin, HR |
| Shared | Product | Admin, Product |
| HR | General and Shared | W_RH_edit |
| Executive | General and Shared | Codir |

For an existing space, check its owners, direct members and page shares first. Existing grants can survive a switch from **Public** to **Custom** and give someone more access than this table shows.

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

Charlie is moving from **Super_Users** to **HR**. Both groups are assigned to Shared. Add the new group first so Charlie keeps his workspace membership throughout the move.

1. Add Charlie to **HR** in Entra. Use **Provision on demand** for the group, then confirm Charlie appears in HR in AppFlowy.
2. Remove Charlie from **Super_Users** in Entra and provision that change. AppFlowy should show **HR** with two members and **Super_Users** with zero, both **Synced**.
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

## Current limitations

| If you need this | What the tested setup allows |
| --- | --- |
| Some groups edit, some groups view, and everyone else is denied in the same space | Ordinary members of a Custom space share one permission level. This example lets editor groups edit and other people in the workspace view. |
| Only selected groups can create spaces or workspaces | The tested clients have no per-group creation control. The requested policy would let Admin create workspaces, spaces and pages, W_RH_edit create spaces and pages, and the other groups create pages wherever they can edit. |
| Admin automatically edits every existing and future space | Grant access on each shared space. Workspace Owner alone gives no blanket access to Private spaces. Promotion and demotion leave explicit ownership of existing Custom spaces in place. |
| A group blocks access granted elsewhere | AppFlowy combines grants. Check other groups, memberships and direct shares when someone can open an unexpected page. |

The December 2026 recordings used Cloud, Worker and Search **0.22.8**, Admin **0.22.4** and Web **0.22.5**. The 72 page checks and Charlie’s move ran separately on an October local build. [October test details](assets/scim-demo-expanded/CAPTURE_NOTES.md)

## Quick reference

### Directory and provisioning

| Term | Meaning in this guide |
| --- | --- |
| Microsoft Entra ID / tenant | Entra ID is Microsoft’s directory of users, groups and apps. A tenant is one organization’s directory. **Single-tenant** limits sign-in to accounts in that directory. |
| Security group / direct member | A set of people you can assign together. With **Assigned** membership, you choose the people. A direct member is added to the group itself. |
| Enterprise app / app registration | In **Enterprise apps**, you assign groups and configure provisioning. In **App registrations**, you configure Microsoft sign-in. The sign-in app appears in both places. **Non-gallery** means you create the app without a preset. |
| SCIM / provisioning | SCIM stands for *System for Cross-domain Identity Management*. Entra uses it to create and update AppFlowy users, groups and memberships. |
| SCIM connection / Tenant URL / secret token | A connection links Entra to one AppFlowy workspace. The Tenant URL is AppFlowy’s web address for SCIM. The secret or bearer token authenticates the connection and selects its workspace. |
| Mappings / provisioning scope | Mappings choose which details Entra sends, such as a group’s name or members. Scope chooses which people and groups it sends. |
| Scheduled sync / Provision on demand | Entra sends changes automatically on a schedule. **Provision on demand** sends the selected user or group now. |
| Synced / Refresh status / Retry sync | **Synced** means the group name and eligible members match the latest data AppFlowy received. **Refresh status** checks that comparison. **Retry sync** reapplies data already received. |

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
| Custom / Space members / Everyone else | In a Custom space you set an access level for people or groups added as space members, and a separate level for other people in that workspace. |
| Seat / P1 or P2 | A seat is capacity for a user on the AppFlowy license. P1 and P2 are Microsoft Entra license plans. |
