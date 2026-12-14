# Connect Microsoft Entra groups to AppFlowy workspaces

[Documentation](README.md) / [SCIM setup](SCIM.md) / [Entra setup](ENTRA_SCIM_AUTO_SYNC.md)

Avery needs access to **Shared** and **Executive**. Robin needs **HR** only. You’ll set up their access, sign in as each person and check that Robin can’t open Avery’s Shared page, even with a direct link.

One Microsoft Entra tenant manages all three workspaces. This example uses **three apps for provisioning** and **one for sign-in**.

| Where you work | What you set up |
| --- | --- |
| Microsoft Entra | Choose which groups each app sends to AppFlowy. A separate sign-in app verifies each person’s identity. |
| AppFlowy Admin | Connect each provisioning app to a workspace and choose workspace roles. |
| AppFlowy Web | Check who joined, then choose which groups can edit each space. |

## Contents

| What you want to do | Where to start |
| --- | --- |
| Sync groups to three workspaces | [1. Prepare the demo](#1-prepare-the-demo) · [2. Connect Entra](#2-connect-entra) · [3. Check synchronization](#3-check-synchronization) |
| Test sign-in and membership | [Sign in with Microsoft](#sign-in-with-microsoft) · [Check workspace members and groups](#check-workspace-members-and-groups) |
| Set and test permissions | [Permission table](#people-and-permissions) · [4. Set space access](#4-set-space-access) · [5. Verify access](#5-verify-access) · [6. Move Charlie to another group](#6-move-charlie-to-another-group) |
| Try a separate example | [7. Connect two apps to one workspace](#7-connect-two-apps-to-one-workspace) · [8. Monitor sync](#8-monitor-entra-and-renew-scim-access) or [renew SCIM access](#renew-scim-access-automatically) · [9. Change a sign-in email](#9-change-a-sign-in-email) |
| Look something up | [Current limitations](#current-limitations) · [Quick reference](#quick-reference) |

Yellow outlines highlight what to select or check. The recordings hide private values and skip waiting time. Select a screenshot to enlarge it or an animated preview to open the full MP4.

## 1. Prepare the demo

### Before you start

- **AppFlowy** — Use a [public HTTPS installation](docker-compose.md) with a [Seed or higher plan](LICENSE_INVITE_CODE.md). A custom reverse proxy must [forward `/scim` to Cloud](SCIM.md#step-1-expose-the-scim-endpoint).
- **Microsoft Entra** — Use a [work or school tenant](https://entra.microsoft.com) where you can manage users, groups and apps. [Group assignments](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal) require Entra ID P1 or P2. [Assign licenses to the test users](ENTRA_SCIM_AUTO_SYNC.md#step-1-check-the-license-and-network-requirements). For on-premises directories, see [Windows AD setup](AD_SCIM_AUTO_SYNC.md).
- **Two AppFlowy accounts** — Use an instance administrator for the [Admin console](SCIM.md#step-2-create-a-scim-connection) and a separate account to own the demo workspaces in Web. Keep both outside the groups you sync.

Steps 7–9 are independent. You can skip the three-workspace setup if you only want to try [two apps in one workspace](#7-connect-two-apps-to-one-workspace), [monitoring](#8-monitor-entra-and-renew-scim-access) or [email changes](#9-change-a-sign-in-email).

### Create the three workspaces

1. As the setup owner, sign in to AppFlowy Web at `https://<your-appflowy-host>/login`. Use **Sign up here** if you need a new account and registration is open. From the workspace menu at the upper left, choose **Create workspace**. Create **Shared**, **HR** and **Executive**. The videos use the prefix **SCIM Walkthrough -**.
2. As the administrator, sign in at `https://<your-appflowy-host>/console` and open **Upgrade Plan**. On a new Compose installation, use the admin account configured by `GOTRUE_ADMIN_EMAIL` and `GOTRUE_ADMIN_PASSWORD` in `.env`.
3. Check that you have **eight available user seats** for the groups below, plus **two more** for Avery and Robin. A person in two workspaces uses one seat.

### Workspace roles

Start with one test user per group. In Entra, choose **Users → New user → Create new user**. Enter a sign-in name and display name, store the temporary password privately and select **Review + create → Create**. [Microsoft’s user setup guide](https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users)

| Entra group | Direct member | Expected AppFlowy role |
| --- | --- | --- |
| Admin | Dana Demo | Owner in Shared |
| Users | Alice Demo | Member in Shared |
| Super Users | Charlie Demo | Member in Shared |
| Codir | Eve Demo | Member in Shared and Executive |
| HR | Farah Demo | Member in Shared |
| W_RH_view | Bob Demo Updated | Member in HR |
| W_RH_edit | Grace Demo | Member in HR |
| Product | Hugo Demo | Member in Shared |

**Users** is an ordinary Entra group. You choose who joins it. Keep HR-only users out of every group assigned to Shared. Also check for existing Shared memberships, invitations and direct page shares.

## 2. Connect Entra

### Create a connection in AppFlowy Admin

1. Open **Authentication → SCIM Provisioning**. Copy the **Tenant URL**. All three apps use this URL.
2. Choose **Add connection**. Name it **Entra Walkthrough - Shared**, select **Shared** and keep **Member** as the default.
3. Under **Group role mappings**, select **Add mapping**. Enter `Admin` and change the mapping’s role to **Owner**. Leave the default role as **Member**.
4. Select **Create connection**. Copy the token before closing the dialog and store it securely under **Shared**.
5. Repeat for **HR** and **Executive**. Keep **Member**, leave the group role mappings empty and save each workspace’s token separately.

Once the Admin group syncs, Dana can administer Shared. Access to the instance Admin console requires a separate role. The workspace’s primary owner and instance administrators are protected from SCIM changes.

**Check the saved mapping.** The [connection video](#start-provisioning) shows the blank row at **0:21**. Your saved Shared connection should look like this.

<a href="assets/scim-demo-walkthrough/admin-role-mapping.png"><img src="assets/scim-demo-walkthrough/admin-role-mapping.png" width="500" alt="Saved Shared connection with Member as the default role and the Admin group mapped to Owner"></a>

The recordings leave **Sync workspace profile names** off for these three connections. If you want Web to follow Entra display names, enable it under [Edit connection → Managed users](SCIM_OPERATIONS.md#enable-managed-names-and-direct-roles).

### Create the groups and assign them to applications

1. In **Entra ID → Groups → New group**, choose **Security** and [Assigned membership](assets/scim-demo-walkthrough/entra-assigned-membership.png). Enter a group name from the [user table](#workspace-roles). Under **Members**, add the person directly and select **Create**. Repeat for all eight groups. Nested groups don’t count.

**How to check a direct member** — The video uses Avery’s group from the [sign-in exercise](#test-two-different-people). Use the same steps for the eight groups above.

https://github.com/user-attachments/assets/64f73f9c-f63b-415e-a87e-9b00e3ee125a

2. In **Enterprise apps → New application → Create your own application**, name the first app **AppFlowy SCIM Walkthrough - Shared**. Choose the non-gallery option and select **Create**. Repeat for HR and Executive.

<a href="assets/scim-demo-walkthrough/entra-create.png"><img src="assets/scim-demo-walkthrough/entra-create.png" width="560" alt="Entra non-gallery creation form with a workspace-specific application name"></a>

**Create the Shared provisioning app**

https://github.com/user-attachments/assets/48bcaa42-4cba-467d-8d50-1f74d265750d

3. In each app, choose **Users and groups → Add user/group**. Select the groups in the matching row and choose **Assign**.

| Provisioning app | Entra groups to assign |
| --- | --- |
| Shared | Admin, Users, Super Users, Codir, HR, Product |
| HR | W_RH_view, W_RH_edit |
| Executive | Codir |

**Assign Codir to Executive** — Repeat for Shared so Eve gets both workspaces. The **User** label in Entra describes the app assignment. AppFlowy sets Eve’s workspace role.

https://github.com/user-attachments/assets/944f7c94-4523-48df-9d2c-0b27845d47fa

<details>
<summary>Compare the three assignment lists in Entra</summary>

| Shared | HR | Executive |
| --- | --- | --- |
| <a href="assets/scim-demo-walkthrough/assign-shared.png"><img src="assets/scim-demo-walkthrough/assign-shared.png" width="260" alt="Six selected groups for Shared"></a> | <a href="assets/scim-demo-walkthrough/assign-hr.png"><img src="assets/scim-demo-walkthrough/assign-hr.png" width="230" alt="HR application assignments for W_RH_view and W_RH_edit"></a> | <a href="assets/scim-demo-walkthrough/assign-executive.png"><img src="assets/scim-demo-walkthrough/assign-executive.png" width="200" alt="Executive application assignment for Codir"></a> |

</details>

### Start provisioning

Start with the **Shared** enterprise app. Repeat for HR and Executive using each app’s own token.

1. Open **Provisioning → New configuration** (or **Connect your application**) and choose **Bearer authentication**.
2. Paste the AppFlowy **Tenant URL** and append `?aadOptscim062020`. For example, use `https://<your-appflowy-host>/scim/v2?aadOptscim062020`. Microsoft applies this [compatibility setting](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility) to scheduled syncs only.
3. Paste the matching **Secret token**. Select **Test connection**. After a [successful test](assets/scim-demo-walkthrough/entra-test-success.png), choose **Create** or **Save**.
4. Under **Attribute mapping**, enable **Users** and **Groups**. Keep only the [mappings below](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope) and save.
5. Under **Properties → Provisioning scope**, select **Sync only assigned users and groups** and save. In **Overview**, select **Start provisioning → Yes**.

| Tab | Match with precedence 1 | Other mappings to keep |
| --- | --- | --- |
| Users | Map the sign-in email to `userName`. Use `userPrincipalName` or a populated `mail`. | `displayName`, `objectId → externalId` and the default `active` expression |
| Groups | `displayName → displayName` | `members` and `objectId → externalId` |

Remove any mapping that writes to `emails`. Use the same sign-in address in every app for a given person. This exercise uses fixed addresses. [Step 9](#9-change-a-sign-in-email) uses a separate account and a different matching rule.

**Connect AppFlowy Admin to Entra** — At **0:26**, the video switches to Shared in Entra. At **0:30**, it tests the connection. At **0:39**, it uses Executive to show the scope and start button. Repeat the full sequence for each app.

https://github.com/user-attachments/assets/9ada876d-6821-474c-9e05-ffc80bc1394f

<a href="assets/scim-demo-walkthrough/entra-credentials.png"><img src="assets/scim-demo-walkthrough/entra-credentials.png" width="640" alt="Entra provisioning form with Tenant URL, Secret token and Test connection"></a>

<a href="assets/scim-demo-walkthrough/entra-scope.png"><img src="assets/scim-demo-walkthrough/entra-scope.png" width="560" alt="Provisioning scope set to Sync only assigned users and groups"></a>

Static tokens expire after 90 days. [Rotate them before expiry](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token) or [switch to automatic renewal](#renew-scim-access-automatically). Rotating a static token immediately invalidates its previous value.

## 3. Check synchronization

In **AppFlowy Admin → Authentication → SCIM Provisioning**, select the **SCIM groups** count under each connection name. After the first sync, look for **Synced** and **1 / 1 eligible** on each group. Only active workspace Owners and Members count toward eligibility.

| Workspace | Groups after the first scheduled sync | Groups after adding Avery and Robin |
| --- | --- | --- |
| Shared | 6 | 7 |
| HR | 2 | 3 |
| Executive | 1 | 2 |

**Why does the video show seven groups in Shared?** It opens on the original six and then shows **Walkthrough Dual Access** after Avery joins. You’ll add that group in the [sign-in exercise](#test-two-different-people).

https://github.com/user-attachments/assets/ecb9114b-9c77-43d7-beb7-e6d3df202685

<a href="assets/scim-demo-walkthrough/synced-shared.png"><img src="assets/scim-demo-walkthrough/synced-shared.png" width="760" alt="Full Shared sync window showing seven groups, all Synced with one eligible member each, and the Last directory change column"></a>

[See HR’s three groups](assets/scim-demo-walkthrough/synced-hr.png) · [See Executive’s two groups](assets/scim-demo-walkthrough/synced-executive.png)

| What you see | What to do |
| --- | --- |
| A group or person is missing | Check **Provisioning logs** in the matching Entra app. **Synced** means AppFlowy applied the data it received. Entra may still have changes to send. |
| Needs attention | Select **Refresh status** to compare the groups again. On an enabled connection, **Retry sync** reapplies the data AppFlowy received. If it recreates a missing group, reassign that group’s space and page permissions. |
| Waiting for seats | Add or free a user seat. AppFlowy retries activation automatically. [Troubleshoot sync](SCIM_OPERATIONS.md#check-sync-status) |

## Sign in with Microsoft

SCIM creates accounts and manages memberships. It never copies passwords.
The sign-in videos use a separate Microsoft app with OpenID Connect (OIDC).

**If your company requires SAML**, skip the OIDC steps below. [Set up Entra SAML](Entra_ID_SAML.md),
[link the provisioned accounts](SCIM_SAML_ACCOUNT_LINKING.md) and test sign-in before
[requiring SAML for the domain](MANAGED_DOMAINS.md). Continue with
[the two test users](#test-two-different-people), using your SAML application
for sign-in.

### Register the sign-in app in Entra

1. Open **App registrations → New registration**. Name the app **AppFlowy Walkthrough Sign-in** and choose **Single tenant**. Set the **Web** redirect URI to `https://<your-appflowy-host>/gotrue/callback`. Select **Register**.
2. Copy the **Application (client) ID** and **Directory (tenant) ID** from **Overview**. Under **Certificates & secrets**, create a client secret. Store its **Value** securely and note the expiry date.
3. Under **Token configuration → Add optional claim**, select **ID** and **email**. In **API permissions → Add a permission → Microsoft Graph → Delegated permissions**, add `openid`, `profile` and `email`. If Entra prompts for approval, [request admin consent](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/grant-admin-consent).
4. Open the same app in **Enterprise apps → Properties**. Set **Assignment required?** to **Yes** and save. You’ll assign the sign-in groups below.

### Add the provider in AppFlowy Admin

Open **Authentication → OIDC / OAuth → Add provider**. Select **OIDC**, enter the values below and choose **Create provider**. Check that `custom:entra-walkthrough` shows **Enabled**. [OIDC setup guide](OIDC.md)

| AppFlowy field | Value for this example |
| --- | --- |
| Display name / identifier | **Microsoft Entra Walkthrough** / `entra-walkthrough` |
| Client ID / client secret | Application ID and secret **Value** from the sign-in app |
| Issuer | `https://login.microsoftonline.com/<tenant-id>/v2.0` |
| Scopes | `openid profile email` |

**Check the email before enabling wider access.** Microsoft’s [email claim](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference) can be missing or differ from the sign-in name. It must match the SCIM `userName` to link the existing account. Use a trusted provider. With `GOTRUE_MAILER_AUTOCONFIRM=false`, it must also return `email_verified: true`. [How AppFlowy links OIDC accounts](OIDC.md#step-3-sign-in)

<a href="assets/scim-demo-walkthrough/oidc-enabled.png"><img src="assets/scim-demo-walkthrough/oidc-enabled.png" width="720" alt="AppFlowy Admin lists Microsoft Entra Walkthrough, its provider identifier and its Enabled status"></a>

**Register the app and check the provider** — At **0:13** the video switches to AppFlowy Admin. Complete the secret, permissions and assignment settings in Entra before you test sign-in.

https://github.com/user-attachments/assets/89a610bc-1fd2-466c-b9b9-2271a91fce97

### Test two different people

Create two more test accounts and groups. Add each person directly to their group. Under **Enterprise apps → Users and groups**, assign each group to the provisioning apps shown below. Assign **both groups** to the sign-in app.

| Test user | Entra group | Provisioning apps and expected workspaces |
| --- | --- | --- |
| Avery | Walkthrough Dual Access | Shared and Executive |
| Robin | Walkthrough HR Only | HR only |

1. In each provisioning app, select [Provision on demand](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/provision-on-demand), choose the new group and its member, then select **Provision**. Wait for the group to show **Synced** with one eligible member in Admin.
2. Open AppFlowy Web in a separate browser profile. Choose **Continue with Microsoft Entra Walkthrough** (under **More options** if needed) for the OIDC demo, or **Continue with SSO** for SAML. Sign in as Avery. Open the workspace menu at the upper left.

<a href="assets/scim-demo-walkthrough/web-sign-in.png"><img src="assets/scim-demo-walkthrough/web-sign-in.png" width="340" alt="AppFlowy Web sign-in form showing Continue with Microsoft Entra Walkthrough below the email and password options"></a>

**Avery can choose Shared and Executive.** The video ends with **My Workspace** selected. That’s Avery’s personal workspace. If the domain already restricts workspace creation when a new employee joins, AppFlowy skips creating this personal workspace.

https://github.com/user-attachments/assets/c1d4b2f1-fff7-493a-8d38-288da7a56035

<a href="assets/scim-demo-walkthrough/avery-workspaces.png"><img src="assets/scim-demo-walkthrough/avery-workspaces.png" width="280" alt="Avery’s AppFlowy workspace menu includes Shared, Executive and My Workspace"></a>

3. Choose **Shared**. Copy the link to a page Avery can open, such as **Getting started**. Use a page that isn’t published or shared with Robin.
4. In another browser profile, sign in as Robin. Check that **HR** is the only company workspace. Open HR, then paste the Shared page link in the same browser profile.

<a href="assets/scim-demo-walkthrough/robin-workspaces.png"><img src="assets/scim-demo-walkthrough/robin-workspaces.png" width="280" alt="Robin’s workspace menu includes HR and My Workspace"></a>

**Robin can open HR, but the Shared link is blocked.** At **0:13**, AppFlowy shows [No access to this page](assets/scim-demo-walkthrough/robin-page-denied.png). Robin can request access without seeing the page content.

https://github.com/user-attachments/assets/08c4bf50-e0cd-43df-b3f0-3602898badca

## Check workspace members and groups

As the setup owner, switch to each workspace in Web and open **Settings → People**. Use **Members** to check roles and **Groups** to check who belongs to each group.

After Avery and Robin join, expect **10 people and 12 synced memberships**. Eve and Avery each belong to two company workspaces. The owner appears separately in all three.

| Workspace | Synced people | Synced groups | Members in Web, including the setup owner |
| --- | --- | --- | --- |
| Shared | 7 | 7 | 8 |
| HR | 3 | 3 | 4 |
| Executive | 2 | 2 | 3 |

<a href="assets/scim-demo-walkthrough/workspace-members.png"><img src="assets/scim-demo-walkthrough/workspace-members.png" width="720" alt="HR workspace People settings showing four members, three groups and Robin’s Member role"></a>

**Check Robin’s role and the Executive groups.** At **0:12**, HR lists `scim-demo-robin` as a Member. At **0:16**, the clip shows Executive before Avery joined, when **Codir** was its only group. The next clip shows both groups.

https://github.com/user-attachments/assets/87879b3f-d9fa-4fac-89f3-9db429192cdd

In Executive, open **Groups** and select the pencil beside **Walkthrough Dual Access**. Compare it with **Direct members** in Entra. The same person appears as [scim-demo-avery in Web](assets/scim-demo-walkthrough/web-group-member.png) and [Avery Walkthrough in Entra](assets/scim-demo-walkthrough/entra-avery.png) because workspace name sync was off. Check the sign-in email if the names differ.

<a href="assets/scim-demo-walkthrough/web-executive-group.png"><img src="assets/scim-demo-walkthrough/web-executive-group.png" width="720" alt="Executive workspace Groups tab showing Codir and Walkthrough Dual Access, each with one member"></a>

**Find Avery in Web and Entra**

https://github.com/user-attachments/assets/f8b189f4-fb2d-4e5e-bec7-98b7d353169f

## People and permissions

Use the [eight original test users](#workspace-roles) for this exercise. Farah’s **HR group** can edit the **HR space inside Shared**. Of these eight people, only Bob and Grace can open the separate **HR workspace**.

The October screenshots call Shared **Demo Workspace**, Executive **Executive Committee Workspace** and Super Users **Super_Users**. Keep the group you already created.

### Content access

The first five spaces belong to Shared. HR and Executive each have two spaces, **General** and **Shared**. Each cell describes what the test user can do on a document in that space.

| Group | General | Demo Intelligence | Internal IT | HR space | Product | HR workspace (both spaces) | Executive workspace (both spaces) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Admin | Edit | Edit | Edit | Edit | Edit | No access | No access |
| Users | View | View | View | View | View | No access | No access |
| Super Users | Edit | Edit | View | View | View | No access | No access |
| Codir | View | View | View | View | View | No access | Edit |
| HR | View | View | View | Edit | View | No access | No access |
| W_RH_view | No access | No access | No access | No access | No access | View | No access |
| W_RH_edit | No access | No access | No access | No access | No access | Edit | No access |
| Product | View | View | View | View | Edit | No access | No access |

**No access** assumes no other group or direct share grants access. **Edit** means the user can save document changes. Space Owners also have **Full access** to manage their space.

## 4. Set space access

In this example, **everyone in the workspace except Guests can view** the test documents. Add only the editor groups to each Custom space. All ordinary Space members share one permission level.

1. As the workspace owner in Web, use **New page → Create a new space → Custom** for any space missing from the table below. For an existing demo space, choose **Manage Space → General → Custom**.
2. Set **Space members** to **Can edit** and **Everyone else** to **Can view**. Save the settings.
3. Open **Manage Space → Members**. Select **Add** beside each editor group and keep **Space member** as its role.
4. Create a test document in each space, give it a recognizable title and copy its link. You’ll use the same nine links to check access.

| Workspace | Space | Groups to add as editors |
| --- | --- | --- |
| Shared | General and Demo Intelligence | Admin, Super Users |
| Shared | Internal IT | Admin |
| Shared | HR | Admin, HR |
| Shared | Product | Admin, Product |
| HR | General and Shared | W_RH_edit |
| Executive | General and Shared | Codir |

**Converting a Public space?** AppFlowy adds current workspace Owners as Space Owners and other non-Guest members as individual Space members. That can give viewers edit access. In the demo space, remove individual Space member entries for the test users so their access follows the table. Keep their workspace memberships. For Charlie’s move in step 6, also check for direct page shares or Space Owner access.

<details>
<summary>See the Custom settings and the Super Users group in General</summary>

<a href="assets/scim-demo-expanded/19-web-custom-space-permissions.png">
  <img src="assets/scim-demo-expanded/19-web-custom-space-permissions.png" alt="General uses Custom access with Space members Can edit and everyone else in Demo Workspace Can view" width="720">
</a>

<a href="assets/scim-demo-expanded/20-web-super-users-space-grant.png">
  <img src="assets/scim-demo-expanded/20-web-super-users-space-grant.png" alt="Super Users is assigned as an ordinary Space member in General" width="720">
</a>

</details>

## 5. Verify access

In the Microsoft sign-in app, assign the eight original groups under **Users and groups**. Sign in as each test user in a separate browser profile. Keep the owner’s session open to check which edits actually save.

For a quick check, open **General** in Shared as **Alice**, **Charlie** and **Bob**. Alice should be able to read it, Charlie should be able to edit it, and Bob should see an access message.

For the full test, open all nine links as each of the eight users. The [October test](assets/scim-demo-expanded/CAPTURE_NOTES.md) used existing AppFlowy sessions and verified these 72 document checks. The Microsoft sign-in recordings above cover Avery and Robin.

| Expected access | What to try | Verified |
| --- | --- | --- |
| Edit | Add a note, reload, then find it in the owner’s session. | 13 edits saved |
| View | Try to add a note. Reopen the page as the owner and check that the attempted edit is absent. | 23 read-only pages |
| No access | Open the direct page link. AppFlowy should show an access message and hide the page content. | 36 links denied |

The screenshots contain older notes by Alice and Bob. Look for the named editor’s new note and confirm it in the owner’s session. These checks cover existing documents only.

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

Move Charlie from **Super Users** to **HR** without deleting his account. He stays in Shared and gains editing rights in its HR space. He still can’t open the separate HR workspace.

1. In Entra, add Charlie to **HR**. Wait for **Shared → Settings → People → Groups → HR** in AppFlowy Web to list Charlie. Until the move finishes, he has both groups’ access. Use this order only if that overlap is acceptable.
2. Remove Charlie from **Super Users** in Entra. After sync, check **SCIM groups** under Shared in Admin. Both groups should show **Synced**, with two members in HR and zero in Super Users.
3. Open a fresh session as Charlie and check the same nine links. Confirm saved changes as the owner. An open editor can temporarily show text that the server didn’t save.

| Where Charlie opens a page | Before the move | After the move |
| --- | --- | --- |
| General and Demo Intelligence in Shared | Edit | View |
| HR space in Shared | View | Edit |
| Internal IT and Product in Shared | View | View |
| HR and Executive workspaces | No access | No access |

Charlie kept his account, membership and earlier notes. His new HR note saved successfully. The October exercise used **Provision on demand**. You can also [wait for scheduled sync](ENTRA_SCIM_AUTO_SYNC.md#recorded-result-of-the-scheduled-move) after each change.

<details>
<summary>See the group change in Entra and AppFlowy Admin</summary>

<a href="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png">
  <img src="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png" alt="HR contains Charlie and Farah after Charlie is added" width="720">
</a>

<a href="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png">
  <img src="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png" alt="Super Users has no members after Charlie is removed" width="720">
</a>

<a href="assets/scim-demo-expanded/23-admin-charlie-move-synced.png">
  <img src="assets/scim-demo-expanded/23-admin-charlie-move-synced.png" alt="AppFlowy shows HR with two members and Super Users with zero, both Synced" width="720">
</a>

</details>

<details>
<summary>See Charlie’s old note and his new HR edit</summary>

<a href="assets/scim-demo-expanded/24-web-charlie-after-move-view.png">
  <img src="assets/scim-demo-expanded/24-web-charlie-after-move-view.png" alt="Charlie views Demo Intelligence after losing Super Users membership" width="720">
</a>

<a href="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png">
  <img src="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png" alt="Charlie opens his saved HR note after joining HR" width="720">
</a>

</details>

To undo the move, add Charlie back to **Super Users**, confirm the change in Web, then remove him from **HR**. All nine checks passed again. Charlie’s HR note remained and seat usage stayed the same.

<details>
<summary>See the restored memberships</summary>

<a href="assets/scim-demo-expanded/26-admin-baseline-restored.png">
  <img src="assets/scim-demo-expanded/26-admin-baseline-restored.png" alt="Demo's six groups are restored to one eligible member each and Synced" width="720">
</a>

</details>

The [October 11 test record](assets/scim-demo/CAPTURE_NOTES.md) covers group creation, renaming and deletion, HR role changes, workspace removal and Owner demotion.

## 7. Connect two apps to one workspace

Staff and Partners each manage a group. Both groups include **Jamie Projects**. After both apps sync, expect **one entry for Jamie in Members** and **two groups**. Jamie uses one user seat.

Start with the [prerequisites](#before-you-start). You only need the **Projects** workspace for this example. We used Cloud and Worker **0.22.10**, Admin **0.22.5** and Web **0.22.6**. [Upgrade guidance for existing installations](SCIM_OPERATIONS.md#upgrade-before-sharing-a-workspace)

| Entra enterprise app | Group assigned to the app | AppFlowy connection | Workspace | Default role |
| --- | --- | --- | --- | --- |
| AppFlowy Projects Staff | Staff Designers | Staff | Projects | Member |
| AppFlowy Projects Partners | Partner Designers | Partners | Projects | Member |

### Prepare the workspace and both apps

1. In AppFlowy Web, open the workspace menu as the setup owner. Select **Create workspace** and name it **Projects**.
2. Create one ordinary Entra test user for Jamie. Under **Groups → New group**, create both **Security** groups in the table. Choose **Assigned** and add Jamie directly to both.
3. Go to **Enterprise apps → New application → Create your own application**. Create both non-gallery apps. In each app, open **Users and groups → Add user/group**, select only its group and choose **Assign**.

[![Create Projects, add Jamie to both Entra groups and assign each group to its own enterprise app](assets/scim-demo-projects/projects-workspace-and-apps.webp)](assets/scim-demo-projects/projects-workspace-and-apps.mp4?raw=1)

### Add the second connection in Admin

1. In **AppFlowy Admin → Authentication → SCIM Provisioning**, copy the **Tenant URL**. Select **Add connection**, enter **Staff**, choose **Projects** and keep **Member** as the default.
2. Scroll down to **Create connection**. Store the one-time **Secret token** securely under **Staff**.
3. Select **Add connection** again. Enter **Partners** and choose **Projects**. Confirm that **Already connected to** lists **Staff**. Check **Add another directory to this workspace**, keep **Member** and create the connection. Save this token separately under **Partners**.
4. To show Jamie’s name as in the video, open **… → Edit connection → Managed users** on each connection. Enable **Sync workspace profile names** and save. If the names differ, the oldest eligible connection with a nonempty name takes precedence.

**Use the same Tenant URL and a different token for each app.** The token identifies the connection. If the list of existing connections changes during setup, refresh and review it again.

[![Choose Projects for both connections, confirm Staff and turn on profile names](assets/scim-demo-projects/projects-add-connections.webp)](assets/scim-demo-projects/projects-add-connections.mp4?raw=1)

<details>
<summary>Check the confirmation and the two saved connections</summary>

| Confirm the second directory | Both rows point to Projects |
| --- | --- |
| <a href="assets/scim-demo-projects/admin-confirm-partners.png"><img src="assets/scim-demo-projects/admin-confirm-partners.png" width="430" alt="Add another directory to this workspace selected for Partners with Staff already connected"></a> | <a href="assets/scim-demo-projects/admin-connections.png"><img src="assets/scim-demo-projects/admin-connections.png" width="430" alt="Partners and Staff both enabled for Projects with the Member role"></a> |

</details>

### Start both syncs in Entra

Set up **AppFlowy Projects Staff** first, then **AppFlowy Projects Partners**.

1. Open **Provisioning → New configuration**. Select **Bearer authentication** and use the [Tenant URL from step 2](#start-provisioning), including `?aadOptscim062020`. Paste the matching token into **Secret token**. Choose **Test connection**, then **Create** after it succeeds.
2. In **Properties**, confirm **Sync only assigned users and groups**. Under **Attribute mapping**, check the [four user mappings and three group mappings](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope) shown at **0:31** and **0:36**. Use the same sign-in email for Jamie in both apps. Map `userPrincipalName` to `userName` and `objectId` to `externalId`.
3. Save the mappings. In **Overview**, choose **Start provisioning → Yes**. Wait for **Initial sync completed**. Each app should report **1 user** and **1 group**.

[![Test the connection, limit the scope, check both mappings and start provisioning](assets/scim-demo-projects/projects-start-sync.webp)](assets/scim-demo-projects/projects-start-sync.mp4?raw=1)

### Check the result in Admin and Web

**Test connection** can succeed with a token for the wrong workspace or connection. Verify the group under each connection before granting access.

1. In **SCIM Provisioning**, select **1 SCIM group** under each name. Staff should show **Staff Designers** and Partners should show **Partner Designers**. Both showed **Synced** and **1 / 1 eligible**.
2. Open **Projects → Settings → People → Members** in Web. You should see the setup owner and one **Member** entry for Jamie.
3. Open **Groups**. Select the pencil beside each group to find Jamie in both. The labels `Staff #1` and `Partners #2` identify each group’s source. Your numbers may differ.

At **0:26**, Jamie appears once in **Members**. At **0:31**, **Groups** shows both sources. The two studios in the sidebar are part of the next exercise.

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

If both groups appear under one connection, check each app’s token. If a group is missing, check the app’s **Provisioning logs** before using [Retry sync](SCIM_OPERATIONS.md#check-sync-status).

### Give each group its own space

1. As the Projects owner, use **New page → Create a new space** to create **Staff Studio** and **Partner Studio**. For each, choose **Custom**, set **Space members** to **Can edit** and **Everyone else in Projects** to **No access**.
2. In **Staff Studio → Manage Space → Members**, search for `Designers`. [Check the connection label](assets/scim-demo-projects/group-picker.png) and choose **Add** beside `Staff Designers (Staff #1)`. Keep **Space member** as the role.
3. In **Partner Studio**, repeat with `Partner Designers (Partners #2)`. We verified both grants in Web as the workspace owner.

[![Set Custom permissions and add the matching group to each space](assets/scim-demo-projects/projects-space-access.webp)](assets/scim-demo-projects/projects-space-access.mp4?raw=1)

To test as Jamie, create a document in each studio as the owner. Assign Jamie to your [sign-in app](#sign-in-with-microsoft), sign in as Jamie and try editing both documents. Jamie belongs to both groups, so both edits should save. The video shows the owner’s setup.

When moving someone between directories, **confirm the destination has synced first**. Once the removal syncs, the person loses the old assignment’s group access. AppFlowy recalculates their role from remaining grants and any manual role limit. [Workspace offboarding](SCIM_OPERATIONS.md#distinguish-removal-deactivation-and-deletion) starts when the last connection withdraws access.

## 8. Monitor Entra and renew SCIM access

Choose either exercise. [Monitoring](#monitor-provisioning) lets you see when Entra last ran a sync. [Automatic renewal](#renew-scim-access-automatically) lets Entra keep syncing without a new static token every 90 days. Neither changes how people sign in.

### Monitor provisioning

We tested monitoring on a pre-release build of **Cloud 0.22.12** with **Admin 0.22.6**. Check that your Cloud build supports [Entra monitoring](ENTRA_SCIM_OPERATIONS.md). In **AppFlowy Admin → Authentication → SCIM Provisioning**, look for **Microsoft Entra** under the connection name.

- **Existing connection** — Keep the current job settings. Use your own connection, group names and expected member counts below.
- **New test** — Create a workspace and one Member connection named **SCIM Lab**. Create one non-gallery enterprise app named **AppFlowy SCIM Lab**. Assign only **SCIM Lab Editors**, a security group with one direct member other than the owner. Follow [step 2](#start-provisioning) through the scope and mappings. Stop before **Start provisioning**.

1. In the provisioning app, open **Provisioning → Overview**. Copy **Service principal object id** and **Job ID**.
2. Under **App registrations**, register a separate single-tenant app to read job status. The video calls it **AppFlowy SCIM Lab Reader**. In **Overview**, copy its **Directory (tenant) ID** and **Application (client) ID**.
3. Open **API permissions → Add a permission → Microsoft Graph → Application permissions**. Select **Synchronization.Read.All** and **Add permissions**. Have an authorized administrator grant consent. Look for the green **Granted** status.

This permission lets the reader view provisioning jobs across the tenant. We configured Cloud to check only SCIM Lab.

[![Grant the Graph reader permission to check job health](assets/scim-demo-lab/scim-lab-graph-reader.webp)](assets/scim-demo-lab/scim-lab-graph-reader.mp4?raw=1)

4. In the reader app, choose **Certificates & secrets → New client secret**. Store the **Value** securely and note its expiry.
5. Ask your operator to [configure Cloud](ENTRA_SCIM_OPERATIONS.md#3-configure-cloud) with the connection ID, tenant ID, reader credentials and job identifiers. For a new job-only test, keep just the `monitor` block with `compare_assignments` set to `false`.
6. For **the new lab only**, open **Provisioning → Overview → Start provisioning → Yes** in Entra. When a cycle succeeds, select **Refresh** and note **Last cycle completed time**.

**Compare the same successful cycle.** Cloud checks Graph about every five minutes. In Admin, reopen **Microsoft Entra** and look for **Active** and **Succeeded**. In the video, Entra at **0:21** and Admin at **0:30** both show **9:55:11 PM**. Allow for time zones.

[![Start provisioning, compare the latest successful run in Entra and Admin, then check the group in AppFlowy Web](assets/scim-demo-lab/scim-lab-job-health.webp)](assets/scim-demo-lab/scim-lab-job-health.mp4?raw=1)

| Where to check | Expected result in SCIM Lab |
| --- | --- |
| Entra → Provisioning → Overview | One user and one group |
| AppFlowy Admin → SCIM Lab → 1 SCIM group | **SCIM Lab Editors** shows **Synced** and **1 / 1 eligible** |
| AppFlowy Web → Settings → People | One person in the group and two in **Members**, including the owner |

A successful cycle doesn’t prove that every assignment arrived. **Last directory change** can be earlier if the group stayed the same. For a missing person, check **Provisioning logs** in Entra. [Assignment comparison](ENTRA_SCIM_OPERATIONS.md#1-choose-your-checks) is optional and requires extra permissions.

### Renew SCIM access automatically

With **OAuth2 client credentials grant**, Entra uses a dedicated secret to request short-lived access tokens from AppFlowy. It requests new tokens as needed. You still [rotate the client secret](ENTRA_SCIM_OPERATIONS.md#6-rotate-the-client-secret-or-switch-back) yourself.

We tested this with **Cloud 0.22.17** (pre-release), **Admin 0.22.7** and **Web 0.22.6**. You can skip the monitoring setup above. If you already have a working connection, follow the [switching instructions](ENTRA_SCIM_OPERATIONS.md#4-test-the-connection) instead of creating a lab.

#### Connect a new app

1. Create a **Renewal Lab** workspace. In **AppFlowy Admin → SCIM Provisioning → Add connection**, enter **Renewal Lab** and select that workspace. Keep **Member**, leave group role mappings empty and click **Create connection**. Store the one-time static token privately for fallback.
2. Have your operator [generate a dedicated secret](ENTRA_SCIM_OPERATIONS.md#oauth2-client-credentials-grant) and [configure Cloud](ENTRA_SCIM_OPERATIONS.md#3-configure-cloud) with its hash. In **AppFlowy Admin → SCIM Provisioning**, select **Microsoft Entra** under **Renewal Lab**. Check that **OAuth2 client credentials grant** says **Configured in Cloud**.
3. In Entra, create a [non-gallery enterprise app](ENTRA_SCIM_AUTO_SYNC.md#step-2-create-a-dedicated-enterprise-application) called **AppFlowy Renewal Lab**. Open **Provisioning → New configuration** and choose **OAuth2 client credentials grant**.

| Entra field | What to enter |
| --- | --- |
| Tenant URL | Copy **Tenant URL** from Admin and append `?aadOptscim062020` once. |
| OAuth token endpoint | Copy **Token endpoint** exactly. It ends in `/scim/v2/token`. |
| Client identifier | Copy **Client identifier** from Admin. This is the SCIM connection ID. |
| Client secret | Enter the original secret from step 2. Keep the hash in Cloud. |
| How credentials are sent | Keep **Header** selected. |
| Scope | Leave blank. Choose who syncs separately under **Provisioning scope**. |

Select **Test connection**. When Entra confirms success, select **Create**. Leave provisioning stopped until you finish the next steps.

[![Find the OAuth settings in Admin, enter them in Entra and test the connection](assets/scim-demo-lab/renewal-setup.webp)](assets/scim-demo-lab/renewal-setup.mp4?raw=1)

<details>
<summary>Compare the Cloud setting and the Entra connection test</summary>

| AppFlowy Admin | Microsoft Entra |
| --- | --- |
| <a href="assets/scim-demo-lab/renewal-cloud.png"><img src="assets/scim-demo-lab/renewal-cloud.png" width="410" alt="OAuth2 client credentials grant shows Configured in Cloud"></a> | <a href="assets/scim-demo-lab/renewal-connection.png"><img src="assets/scim-demo-lab/renewal-connection.png" width="410" alt="Entra reports a successful test with Header selected and Scope empty"></a> |

</details>

#### Start with one member

1. In Entra, confirm **Overview → Properties → Sync only assigned users and groups**. Under **Attribute mapping**, save the [four user mappings and three group mappings](ENTRA_SCIM_AUTO_SYNC.md#step-4-limit-mappings-and-assignment-scope).
2. Create an **Assigned** security group called **Renewal Lab Members** with one direct test member. In the app, open **Users and groups → Add user/group**, select only that group and choose **Assign**.
3. Choose **Overview → Start provisioning → Yes**. After the first cycle, open **1 SCIM group** under **Renewal Lab** in AppFlowy Admin. Look for **Synced** and **1 / 1 eligible**.

[![Check scope and mappings, assign the group and verify the first member in Admin and Web](assets/scim-demo-lab/renewal-start.webp)](assets/scim-demo-lab/renewal-start.mp4?raw=1)

#### Verify renewal after an hour

Note the first sync time, then wait **more than one hour**. In **Entra ID → Groups → Renewal Lab Members → Members**, select **Add members** and add a second test user. Wait for the next scheduled sync. Leave the credentials unchanged and skip **Test connection** and **Provision on demand**.

**Entra delivered the second membership change 72 minutes after the first sync.** No one entered another token. Cloud recorded one more successful token request during that interval.

| Where we checked | First sync | After automatic renewal |
| --- | --- | --- |
| Entra → Provisioning logs | Group update succeeded at 2:01 PM | Group update succeeded at 3:13 PM |
| AppFlowy Admin → Renewal Lab → 1 SCIM group | 1 / 1 eligible, Synced | 2 / 2 eligible, Synced |
| AppFlowy Web → Settings → People → Groups → Renewal Lab Members | 1 member | 2 members |

[![Add a second member after the first hour and check the scheduled update in Entra, Admin and Web](assets/scim-demo-lab/scim-lab-renewal-check.webp)](assets/scim-demo-lab/scim-lab-renewal-check.mp4?raw=1)

If Web still shows one member, close and reopen the group. **Members** counts the workspace owner too, so this workspace has three people. If Admin still shows one, [check the provisioning logs](ENTRA_SCIM_OPERATIONS.md#5-investigate-a-warning). The **Token expires** date in Admin applies only to the static token.

If your app offers [Workload Identity Federation](ENTRA_SCIM_OPERATIONS.md#workload-identity-federation), you can use it instead of a shared secret. You can also keep [Bearer authentication](ENTRA_SCIM_AUTO_SYNC.md#step-10-recover-after-rotating-the-scim-token) and rotate the static token manually.

## 9. Change a sign-in email

Taylor Reed changes their name to Taylor Chen. You’ll update Taylor’s sign-in email and check that the same account keeps its role and group. Changing a display name alone leaves the email unchanged.

**Use a fresh account for this example.** The change applies across all of Taylor’s workspaces. An account with a separate sign-in identity, including an existing OIDC login from the earlier exercise, is ineligible.

We tested a same-domain change on a pre-release build of **0.22.15** with **Admin and Web 0.22.6**. Email changes are **off by default**. Check the [server requirements](SCIM_OPERATIONS.md#change-a-sign-in-email) first.

### Prepare one test account

1. In Web, create **Email Change Lab**. In Admin, [create one connection](#create-a-connection-in-appflowy-admin) with the same name and workspace. Use **Member** as the default with no group role mappings.
2. Open **… → Edit connection → Managed users**. Turn on **Sync workspace profile names** so Web shows the new name too. Leave **Accept roles from SCIM** off and save.
3. In Entra, create a regular user called **Taylor Reed** with `taylor.reed.demo@<your-test-domain>`. Add Taylor directly to a new security group called **Email Change Editors**.
4. Create one non-gallery enterprise app named **AppFlowy Email Change**. Assign only that group. [Test and save the connection](#start-provisioning) using the lab token. Set **Sync only assigned users and groups**. **Leave provisioning stopped** until you finish the mappings below.
5. Ask the server operator to authorize this connection for your test domain. Give this permission only to a directory you trust to manage those addresses.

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

A name or email can change. Taylor’s Entra **Object ID** stays the same. Use it to find the existing SCIM account after the address changes.

For an existing SCIM user, verify that `externalId` already matches the Entra user’s **Object ID** before changing the matching rule. Stop if it is missing or different.

In the new app, open **Provisioning → Attribute mapping → Users**. Keep these four mappings. Remove any mapping that writes to `emails`.

| Entra source | AppFlowy field | Setting |
| --- | --- | --- |
| `objectId` | `externalId` | Match on this field only, with precedence **1**. |
| `userPrincipalName` | `userName` | Choose **Always** and clear **Match objects using this attribute**. |
| `displayName` | `displayName` | Choose **Always**. |
| Entra’s default `IsSoftDeleted` expression | `active` | Keep the default expression for offboarding. |

If `userName` already has priority **1**, follow the sequence in the video.

1. Edit `externalId`. Replace `mailNickname` with `objectId` if needed. Enable matching, set priority **2** temporarily and select **Apply**.
2. Edit `userName`. Keep **Always**, clear **Match objects using this attribute** and select **Apply**.
3. Edit `externalId` again. Change its priority to **1** and select **Apply**. At **0:39**, only `externalId` has a matching priority. Choose **Save → Yes**.

[![Set up a permanent matching ID in Entra and start the first sync](assets/scim-demo-email/match-by-object-id.webp)](assets/scim-demo-email/match-by-object-id.mp4?raw=1)

<a href="assets/scim-demo-email/user-mappings.png"><img src="assets/scim-demo-email/user-mappings.png" width="640" alt="Final Entra user mappings with matching precedence 1 only on externalId"></a>

Under **Groups**, keep the [group mappings from step 2](#start-provisioning) with `displayName` as the match. Select **Overview → Start provisioning → Yes**. Wait for the first sync. In **AppFlowy Web → Settings → People**, confirm that Taylor Reed appears once and belongs to **Email Change Editors**.

### Change the address and verify the result

1. In **Entra ID → Users**, open Taylor Reed and choose **Edit properties → Identity**. Set **Display name** to **Taylor Chen**. Change **User principal name** from `taylor.reed.demo` to `taylor.chen.demo` on the same domain. Save.
2. In **AppFlowy Email Change → Provisioning → Provision on demand**, choose Taylor Chen and select **Provision**.
3. Open **Perform action → Modified attributes**. Look for **was updated** and a change to `userName`. If a scheduled sync ran first, find the update in **Provisioning logs**.
4. As the workspace owner, refresh **Settings → People** in Web. Check the new address and **Member** role. In **Groups**, select the pencil beside **Email Change Editors** and check that Taylor Chen is still the only member.

**If Entra tries to create another user**, pause provisioning and check the matching rule and stored `externalId`. Keep the existing account intact.

[![Change Taylor’s sign-in email, provision on demand and check the existing membership in AppFlowy Web](assets/scim-demo-email/change-sign-in-email.webp)](assets/scim-demo-email/change-sign-in-email.mp4?raw=1)

**What we verified** — Entra updated Taylor’s existing account. At **0:41**, Web shows the new address and the same role. At **0:50**, Taylor is still in the group. In Admin, **Email Change Editors** stayed **Synced**.

<a href="assets/scim-demo-email/group-sync.png"><img src="assets/scim-demo-email/group-sync.png" width="640" alt="AppFlowy Admin shows Email Change Editors synced with one eligible member after the email change"></a>

Server checks found one record at the new address and none at the old address in AppFlowy, GoTrue and SCIM. The account IDs stayed the same.

**Before rollout**, ask the person to sign in with the new address and open an existing page. We checked the result as the owner and didn’t sign in as Taylor. For [linked SAML accounts](SCIM_SAML_ACCOUNT_LINKING.md), keep the same subject ID and send the new email claim.

Existing sessions can no longer refresh and old recovery links stop working. Access tokens already issued can remain valid until they expire.

## Current limitations

| Can I… | What to expect |
| --- | --- |
| Give one group View, another Edit and everyone else No access in one Custom space? | Ordinary Space members share one permission level. In [step 4](#4-set-space-access), other workspace Members can view. In [step 7](#give-each-group-its-own-space), other Members have no access through the space settings. |
| Let only selected groups create spaces or workspaces? | Group-specific creation rules are unavailable. [Managed domains](MANAGED_DOMAINS.md) can restrict new workspaces to instance administrators for a verified email domain. This leaves space creation inside a workspace unchanged. |
| Give Admin edit access to every space? | Check each space. New Custom spaces give current workspace Owners explicit Space Owner access. Later promotions and demotions leave those grants unchanged. Workspace Owners have no automatic access to Private spaces. |
| Block access by removing someone from a group? | The person loses that group’s access when the removal syncs. Another group or direct share can still grant access. |
| Change any user’s sign-in email? | [Step 9](#9-change-a-sign-in-email) requires an authorized connection and a stable ID. Protected administrators, primary owners of managed workspaces and accounts with independent sign-in identities are excluded. |

<details>
<summary>Builds used for the three-workspace example</summary>

The December 11, 2026 membership checks and sign-in recordings used Entra ID P1, Cloud, Worker and Search **0.22.8**, Admin **0.22.4** and Web **0.22.5**. The [October permission tests and Charlie’s move](assets/scim-demo-expanded/CAPTURE_NOTES.md) used Entra ID P2 and a separate local build.

</details>

## Quick reference

### Directory and provisioning

| Term | Meaning in this guide |
| --- | --- |
| Microsoft Entra ID / tenant | Entra ID stores users, groups and applications. A tenant is one organization’s directory. A single-tenant app accepts accounts from that directory. |
| Security group / direct member | A security group lets you assign people together. With **Assigned** membership, you choose the members. Direct members belong to the group itself. |
| Enterprise app / app registration | Use **Enterprise apps** to assign groups and set up provisioning. Use **App registrations** to configure Microsoft sign-in or create a Graph reader. A non-gallery app starts without a preset. |
| SCIM / provisioning | SCIM stands for *System for Cross-domain Identity Management*. Entra uses it to create and update AppFlowy users, groups and memberships. |
| Connection / Tenant URL / secret token | A connection targets one workspace. Several connections can target the same workspace. The Tenant URL is the server’s SCIM address. A static token authenticates one connection. |
| Mappings / scope | Mappings choose the fields Entra sends. Scope chooses which people and groups it sends. |
| Object ID / `externalId` | Entra’s ID for an account stays the same for its lifetime in that tenant. In step 9, Entra sends that ID as `externalId` to match the account. |
| User principal name (UPN) / `userName` | A UPN is a Microsoft sign-in name. In step 9, we map it to `userName`, the AppFlowy sign-in email. |
| Scheduled sync / Provision on demand | Entra sends changes on a schedule. **Provision on demand** lets you run a check for a selected person or group immediately. |
| Synced / Refresh status / Retry sync | **Synced** means the group name and eligible members match the latest data AppFlowy received. **Refresh status** checks the match. **Retry sync** reapplies the received data. |
| Microsoft Graph / provisioning job | Graph lets Cloud read the status of Entra’s sync job. With extra permissions, Cloud can compare assigned users, groups and direct memberships. |
| OAuth2 client credentials grant | Entra presents a SCIM connection ID and a dedicated secret to AppFlowy’s token endpoint. It receives a bearer token valid for up to one hour. |
| Workload identity | An identity the Entra provisioning service uses to request temporary access to one SCIM connection. |

### Microsoft sign-in

| Term | Meaning in this guide |
| --- | --- |
| OIDC / OAuth | OpenID Connect (OIDC) uses OAuth to let Microsoft verify who is signing in. This demo uses **OIDC** in AppFlowy’s **OIDC / OAuth** menu. |
| Client ID / client secret | The ID identifies a registered app. The secret proves the app’s identity. For a new secret, copy the **Value**. |
| Redirect URI / issuer | The redirect URI is where Microsoft sends the browser after sign-in. The issuer identifies the tenant that verified the person. |
| ID token / claim | An ID token is Microsoft’s signed confirmation of who signed in. A claim is a detail it contains, such as an email address. |
| Scopes / delegated permissions / admin consent | Scopes describe the information the app requests for a user. Entra lists them under **Delegated permissions**. Admin consent approves permissions for the organization. |
| GoTrue / SAML | GoTrue handles AppFlowy sign-in. SAML is another way to sign in with a company account. This demo uses OIDC for Microsoft sign-in. |

### Which role means what?

| Term | Meaning in AppFlowy |
| --- | --- |
| Workspace / space | A workspace has its own members and roles. A space groups pages within a workspace and has its own access settings. |
| Entra app assignment / workspace role | An assignment puts a person in scope for that app. In AppFlowy, a **Member** belongs to a workspace and an **Owner** can administer it. An **instance administrator** manages the installation. |
| Group role mapping | An Admin rule that gives a synced group a workspace role, such as Admin → Owner in Shared. |
| Custom / Space members / Everyone else | In a Custom space, one setting applies to ordinary Space members, including people added through groups. **Everyone else** applies to other non-Guest workspace members. Space Owners have **Full access**. |
| Seat / P1 or P2 | AppFlowy counts seats for user accounts. P1 and P2 are Microsoft Entra license plans. |
