# Connect Microsoft Entra groups to AppFlowy workspaces

[Documentation](README.md) / [SCIM setup](SCIM.md) / [Entra setup](ENTRA_SCIM_AUTO_SYNC.md)

One company can manage several AppFlowy workspaces from one Microsoft Entra tenant. This example uses **four Entra applications**.

- **Three provisioning applications** sync groups to Shared, HR and Executive. Each one uses the SCIM connection and token for its workspace.
- **One sign-in application** lets people use their Microsoft account across all three. Someone whose group is assigned to both Shared and Executive can open both workspaces after signing in once.

| Where | What you configure |
| --- | --- |
| Microsoft Entra ID | Who belongs to each group and which groups each application provisions |
| AppFlowy Admin | Which workspace receives each connection and which workspace role members receive |
| AppFlowy Web | Which spaces people can open or edit after they sign in |

## Contents

| Section | What you will do |
| --- | --- |
| [People and permissions](#people-and-permissions) | See the eight-group example and its intended access |
| [1. Prepare the demo](#1-prepare-the-demo) | Prepare three workspaces and check the prerequisites |
| [2. Connect Entra](#2-connect-entra) | Create connections, assign groups, test credentials and start provisioning |
| [3. Check synchronization](#3-check-synchronization) | Compare the AppFlowy group monitor with the source |
| [Sign in with Microsoft](#sign-in-with-microsoft) | Add a sign-in provider and test one-workspace and two-workspace access |
| [Check workspace members and groups](#check-workspace-members-and-groups) | Inspect the workspace from AppFlowy Web |
| [4. Set space access](#4-set-space-access) | Give editor groups access to specific spaces |
| [5. Verify access](#5-verify-access) | Check editing, viewing and denied direct links |
| [6. Move Charlie to another group](#6-move-charlie-to-another-group) | Change a person's access and keep their account and notes |
| [Current limitations](#current-limitations) | See which permission rules the example can enforce |

The December 2026 recordings use a self-hosted Team instance running Cloud, Worker and Search 0.22.8, Admin 0.22.4 and Web 0.22.5. The space-permission matrix and Charlie's group move were tested separately in October 2026.

Press **Play** beneath a step to watch it here. Each recording has on-screen captions. Select any screenshot to enlarge it.

## People and permissions

<details>
<summary>Group purposes</summary>

| Group name | Details |
| --- | --- |
| `Admin` | Admin |
| `Users` | Every new Demo employee is automatically added to the Users group |
| `Super_Users` | One champion per team with specific Edit rights (notably on databases) |
| `Codir` | Executive Committee (CODIR) managers group |
| `HR` | Business team group for the HR team |
| `W_RH_view` | Individual with View access to the team's dedicated confidential workspace |
| `W_RH_edit` | Individual with Edit access to the team's dedicated confidential workspace |
| `Product` | Business team group for the Product team |

These are the intended directory-group descriptions. AppFlowy does not
add employees automatically because a group is named Users. Database-specific
rights mentioned for Super_Users were not tested in this document example.

</details>

### Workspace roles

| Person | Group | Demo Workspace | HR Workspace | Executive Committee Workspace |
| --- | --- | --- | --- | --- |
| Alice Demo | Users | Member | No membership | No membership |
| Bob Demo Updated | W_RH_view | No membership | Member | No membership |
| Charlie Demo | Super_Users | Member | No membership | No membership |
| Dana Demo | Admin | Owner | No membership | No membership |
| Eve Demo | Codir | Member | No membership | Member |
| Farah Demo | HR | Member | No membership | No membership |
| Grace Demo | W_RH_edit | No membership | Member | No membership |
| Hugo Demo | Product | Member | No membership | No membership |

`Users` is an ordinary directory group: its members receive Demo Workspace
membership. Its name does not automatically enroll employees. HR-only people
belong to `W_RH_view` or `W_RH_edit` and have no separate Demo assignment or invitation.

### Content access

The first five columns are spaces inside **Demo Workspace**. **HR Workspace**
is separate from Demo's **HR** space.

| Group | General | Demo Intelligence | Internal IT | HR | Product | HR Workspace: General + Shared | Executive: General + Shared |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Admin | Edit | Edit | Edit | Edit | Edit | No access | No access |
| Users | View | View | View | View | View | No access | No access |
| Super_Users | Edit | Edit | View | View | View | No access | No access |
| Codir | View | View | View | View | View | No access | Edit |
| HR | View | View | View | Edit | View | No access | No access |
| W_RH_view | No access | No access | No access | No access | No access | View | No access |
| W_RH_edit | No access | No access | No access | No access | No access | Edit | No access |
| Product | View | View | View | View | Edit | No access | No access |

**No access** means this group grants nothing. Another group, invitation or
explicit share can still grant access; it is not a rule that overrides other grants.

### Which role means what?

| Role | Meaning in this example |
| --- | --- |
| Entra application User | Assigned to the application; does not choose AppFlowy permissions |
| AppFlowy workspace Member | Belongs to that workspace; content access still depends on space settings |
| AppFlowy workspace Owner | Can administer that workspace; broader authority than editing content |
| Space member | Receives the access configured for members of that particular space |

Dana administers **Demo Workspace**, not the instance Admin frontend. SCIM can
assign Owner to ordinary users. The workspace's primary owner and instance
administrators remain protected from SCIM management.

<details>
<summary>Requested creation rules — not fully implemented</summary>

| Group | Creation rule |
| --- | --- |
| Admin | With Edit rights, users can create workspaces, spaces and pages |
| Users | With Edit rights, users can create pages but not spaces |
| Super_Users | With Edit rights, users can create pages but not spaces |
| Codir | With Edit rights, users can create pages but not spaces |
| HR | With Edit rights, users can create pages but not spaces |
| W_RH_view | With Edit rights, users can create pages but not spaces |
| W_RH_edit | With Edit rights, users can create spaces and pages |
| Product | With Edit rights, users can create pages but not spaces |

These are requested rules, not completed features. Editing a page, creating a
page, creating a space and creating a workspace are separate permissions.
View-only access does not gain creation rights from the wording “With Edit rights.”
Whole-workspace creation should be restricted to selected people separately.

**This demo does not enforce “edit but cannot create spaces.”** The inspected
clients cannot fully configure these per-person/group creation rules.

</details>

## 1. Prepare the demo

1. In AppFlowy Admin, open **Upgrade Plan** and check the active plan and available seats. The recorded instance had a 50-user Team license. Count a person once across the instance, even when that person joins two workspaces.
2. In AppFlowy Web, use a regular setup owner to create three workspaces. Keep that owner outside the groups you provision. The recordings use **SCIM Walkthrough - Shared**, **SCIM Walkthrough - HR**, and **SCIM Walkthrough - Executive**. The permission tables call these Demo, HR and Executive Committee.
3. In Entra, use an account that can manage the demo applications and groups. Check that the tenant has the Microsoft license needed for group-based application assignment. Microsoft supports group-based assignment with Entra ID P1 or P2. The recorded tenant had P1. [Microsoft’s group-assignment requirements](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal)
4. For the space-access exercise, create the spaces below and put a test page in each one. Open all nine pages as the setup owner before testing other accounts.

| Workspace | Spaces for the access exercise |
| --- | --- |
| Shared | General, Demo Intelligence, Internal IT, HR, Product |
| HR | General, Shared |
| Executive | General, Shared |

For users sourced from Windows Server AD, first choose how AD groups reach your SCIM provider. [Windows AD setup](AD_SCIM_AUTO_SYNC.md)

## 2. Connect Entra

### Create a connection in AppFlowy Admin

1. Open **Authentication → SCIM Provisioning**. Copy the **Tenant URL** from the SCIM Endpoint card.
2. Under **SCIM Connections**, add a connection. Name it after the destination, for example **Entra Walkthrough - Shared**, and select the **Shared** workspace.
3. Choose **Member** as the default workspace role. On **Shared** only, add a group role mapping from **Admin** to **Owner**. This grants administration of the Shared workspace. The HR and Executive connections use the default role for everyone.
4. Create the connection and save its one-time bearer token in a password manager. Repeat for HR and Executive. All three connections can display the same endpoint URL. The token identifies the destination workspace, so keep each token paired with its application.

<a href="assets/scim-demo-walkthrough/admin-role-mapping.png"><img src="assets/scim-demo-walkthrough/admin-role-mapping.png" width="600" alt="Shared connection settings showing the default Member role and the Admin to Owner mapping"></a>

**Connect AppFlowy Admin to Entra provisioning** · [MP4, 23 seconds](assets/scim-demo-walkthrough/connect-provisioning.mp4)

https://github.com/user-attachments/assets/4685e1fc-c229-48db-abc3-09573f2a26c5

### Create the groups and assign them to applications

1. In **Entra ID → Groups**, create a **Security** group with **Assigned** membership. Open **Members** and add the person directly. Repeat for the eight groups in the table. An Entra group named **Users** contains only the people or directory rules you add to it.
2. Open **Entra ID → Enterprise apps → New application → Create your own application**. Enter **AppFlowy SCIM Walkthrough - Shared** and select the **non-gallery** option. Create two more applications for HR and Executive.
3. In each application, open **Users and groups → Add user/group**. Choose the groups in the table, select them and click **Assign**. Check the display names in the resulting assignment list.

| Provisioning application | Groups to assign | Expected workspace groups |
| --- | --- | --- |
| Shared | Admin, Users, Super Users, Codir, HR, Product | 6 |
| HR | W_RH_view, W_RH_edit | 2 |
| Executive | Codir | 1 |

Open a group’s **Overview** to check its [Assigned membership type](assets/scim-demo-walkthrough/entra-assigned-membership.png). In **Members → Direct members**, check the person listed.

**Check an Entra group’s membership type and direct members** · [MP4, 12 seconds](assets/scim-demo-walkthrough/directory-group-membership.mp4)

https://github.com/user-attachments/assets/b6f132ba-1190-4b5b-8b80-e8b1deb70dce

The live directory spells **Super Users** with a space. The October permission example calls it **Super_Users**. Use your directory's exact group name when configuring grants. **Codir** appears in two applications, so eight source groups produce nine workspace groups.

<a href="assets/scim-demo-walkthrough/entra-create.png"><img src="assets/scim-demo-walkthrough/entra-create.png" width="560" alt="Entra non-gallery creation form with a workspace-specific application name"></a>

**Create a provisioning application for one workspace** · [MP4, 10 seconds](assets/scim-demo-walkthrough/create-application.mp4)

https://github.com/user-attachments/assets/d00fe83f-d280-4c0d-b487-d8659b69560b

**Assign groups to the Entra applications** · [MP4, 16 seconds](assets/scim-demo-walkthrough/assign-groups.mp4)

https://github.com/user-attachments/assets/28b2180f-0532-458a-a387-65a93fd57019

<details>
<summary>Compare the three Entra assignment lists</summary>

| Shared | HR | Executive |
| --- | --- | --- |
| <a href="assets/scim-demo-walkthrough/assign-shared.png"><img src="assets/scim-demo-walkthrough/assign-shared.png" width="260" alt="Six selected groups for Shared"></a> | <a href="assets/scim-demo-walkthrough/assign-hr.png"><img src="assets/scim-demo-walkthrough/assign-hr.png" width="230" alt="HR application assignments for W_RH_view and W_RH_edit"></a> | <a href="assets/scim-demo-walkthrough/assign-executive.png"><img src="assets/scim-demo-walkthrough/assign-executive.png" width="200" alt="Executive application assignment for Codir"></a> |

</details>

### Start provisioning

1. In the Shared enterprise application, open **Provisioning** and create a provisioning configuration. For bearer authentication, enter the AppFlowy **Tenant URL** and the Shared connection's token under **Secret token**. The scheduled jobs in this example used the endpoint with the Entra compatibility flag, `https://<your-appflowy-host>/scim/v2?aadOptscim062020`. [Microsoft's SCIM compatibility guidance](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility)
2. Click **Test connection**. Wait for success, then save. If it fails, check the full token and the public HTTPS endpoint before continuing.
3. Under **Mappings**, enable provisioning for both users and groups. Include the group display name and members. Under **Properties**, choose **Sync only assigned users and groups**. [Entra mapping instructions](ENTRA_SCIM_AUTO_SYNC.md)
4. Choose **Start provisioning** for the Shared application. Repeat with the HR token in the HR application and the Executive token in the Executive application. Use each application's **Provisioning logs** to check delivery.

<a href="assets/scim-demo-walkthrough/entra-credentials.png"><img src="assets/scim-demo-walkthrough/entra-credentials.png" width="640" alt="Entra provisioning form with Tenant URL, Secret token and Test connection"></a>

[See the successful connection test](assets/scim-demo-walkthrough/entra-test-success.png)

<a href="assets/scim-demo-walkthrough/entra-scope.png"><img src="assets/scim-demo-walkthrough/entra-scope.png" width="560" alt="Provisioning scope set to Sync only assigned users and groups"></a>

## 3. Check synchronization

In AppFlowy Admin, open **SCIM Provisioning** and click the **SCIM groups** link for each connection. Compare the group name, eligible members and status with Entra. The three scheduled jobs delivered the following baseline before the two sign-in accounts were added.

| Workspace | Received groups | Received people | What to look for |
| --- | --- | --- | --- |
| Shared | 6 | 6 | All six groups show **Synced**, each with one eligible member |
| HR | 2 | 2 | The viewer and editor groups each have one member |
| Executive | 1 | 1 | Codir has one member, who also belongs to Shared |

<a href="assets/scim-demo-walkthrough/synced-shared.png"><img src="assets/scim-demo-walkthrough/synced-shared.png" width="550" alt="Shared group monitor showing six groups, one eligible member each, all Synced"></a>

[View the Executive baseline](assets/scim-demo-walkthrough/synced-executive.png)

**Check the Shared workspace after a new group syncs** · [MP4, 10 seconds](assets/scim-demo-walkthrough/check-sync.mp4)

https://github.com/user-attachments/assets/7da7b1ef-ae30-4206-89d8-1064bdbbc5b4

**Synced** means AppFlowy applied the latest data it received. **Refresh status** reads AppFlowy's current state. **Retry sync** reapplies received data. If an Entra change is missing from the monitor, check the Entra job or use **Provision on demand** for that object. [SCIM troubleshooting](SCIM_OPERATIONS.md)

## Sign in with Microsoft

SCIM gives people accounts, groups and workspace roles. To let them use their Microsoft credentials, configure a sign-in provider as well. This walkthrough uses a separate single-tenant OpenID Connect (OIDC) registration.

1. In **Entra ID → App registrations → New registration**, choose a single-tenant Web application. Set its redirect URI to `https://<your-appflowy-host>/gotrue/callback`.
2. In **Certificates & secrets**, create a client secret and store its value privately. Under **Token configuration**, add the **email** optional claim to the **ID** token and enable the delegated email permission when prompted. The test users' directory email matched the address SCIM provisioned.
3. In AppFlowy Admin, go to **Authentication → OIDC / OAuth → Add provider**. Select **OIDC**, enter a recognizable display name such as **Microsoft Entra Walkthrough**, and choose an identifier such as `entra-walkthrough`. Enter the client ID, secret and tenant-specific issuer, `https://login.microsoftonline.com/<tenant-id>/v2.0`. Use `openid profile email`, save and enable the provider. [AppFlowy OIDC guide](OIDC.md)
4. In the sign-in application's **Enterprise apps → Properties**, set **Assignment required?** to **Yes**. Under **Users and groups**, assign the groups allowed to sign in. Provisioning-application assignments determine the workspaces. This separate sign-in application controls who can authenticate through it.
5. In the sign-in app registration, open **API permissions → Add a permission → Microsoft Graph → Delegated permissions**. Select `openid`, `profile` and `email`, then choose **Add permissions**. Have a tenant administrator review the listed permissions and select **Grant admin consent**. If a user sees **Need admin approval**, complete consent for this app and start sign-in again from AppFlowy. [Microsoft’s admin consent instructions](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/grant-admin-consent)

<a href="assets/scim-demo-walkthrough/oidc-enabled.png"><img src="assets/scim-demo-walkthrough/oidc-enabled.png" width="620" alt="AppFlowy Admin lists Microsoft Entra Walkthrough as an enabled OIDC provider"></a>

**Configure Microsoft sign-in in Entra and AppFlowy Admin** · [MP4, 18 seconds](assets/scim-demo-walkthrough/configure-sign-in.mp4)

https://github.com/user-attachments/assets/259b4e60-9799-4c75-8a76-68771118b6c7

### Test two different people

Use two dedicated users to keep each test independent of the eight-person example. Make each person a direct member of one new security group, then assign that group as shown.

| Test person | Entra security group | Provisioning applications | Sign-in application |
| --- | --- | --- | --- |
| Avery | Walkthrough Dual Access | Shared and Executive | Assigned |
| Robin | Walkthrough HR Only | HR | Assigned |

Provision each group and its member. To see the change immediately, open **Provision on demand**, select the group, select its member, and choose **Provision**. In AppFlowy Admin, Shared reached **7 groups and 7 people**, HR **3 and 3**, and Executive **2 and 2**. That is **10 distinct people across 12 workspace memberships**. Before first sign-in, Avery already belonged to Shared and Executive, and Robin already belonged to HR. [See the HR monitor after Robin’s group arrived](assets/scim-demo-walkthrough/synced-hr.png)

Open AppFlowy Web in a separate browser profile for each person. Choose **More options → Continue with Microsoft Entra Walkthrough**. Follow Microsoft's sign-in and verification prompts, then open the workspace menu in AppFlowy.

<a href="assets/scim-demo-walkthrough/web-sign-in.png"><img src="assets/scim-demo-walkthrough/web-sign-in.png" width="370" alt="Continue with Microsoft Entra Walkthrough in AppFlowy Web"></a>

Both test users completed Microsoft sign-in and MFA enrollment. Each sign-in linked to the existing SCIM account. On this installation, first sign-in also opened a personal **My Workspace**. That workspace belongs to the individual and is additional to the workspaces assigned through SCIM.

| Sign in as | What the workspace menu showed |
| --- | --- |
| Avery | Shared, Executive and a personal workspace |
| Robin | HR and a personal workspace |

**Avery signs in and finds both Shared and Executive** · [MP4, 15 seconds](assets/scim-demo-walkthrough/microsoft-login.mp4)

https://github.com/user-attachments/assets/b15825af-dcd8-4a70-a454-32a63a002dbe

<a href="assets/scim-demo-walkthrough/avery-workspaces.png"><img src="assets/scim-demo-walkthrough/avery-workspaces.png" width="280" alt="Avery’s AppFlowy workspace menu includes Shared, Executive and My Workspace"></a>
<a href="assets/scim-demo-walkthrough/robin-workspaces.png"><img src="assets/scim-demo-walkthrough/robin-workspaces.png" width="280" alt="Robin’s workspace menu includes HR and My Workspace"></a>

**Verify the boundary with a direct link.** Avery opened the Shared **Getting started** page. Opening the same URL in Robin’s signed-in browser showed **No access to this page** and offered **Request access**. [View the denial screen](assets/scim-demo-walkthrough/robin-page-denied.png)

**Robin opens HR and tests a direct link to a Shared page** · [MP4, 15 seconds](assets/scim-demo-walkthrough/hr-only-access.mp4)

https://github.com/user-attachments/assets/a41d09c1-c919-4aac-b18d-4470d5c4b9fa

## Check workspace members and groups

As the setup owner, select a workspace in AppFlowy Web, open the workspace menu and choose **Settings → People**. **Members** lists people and their workspace roles. **Groups** lists the groups received in that workspace. Open a group to inspect its members. For example, Executive’s **Walkthrough Dual Access** group contains Avery, who also appears as a direct member in Entra. [Entra member](assets/scim-demo-walkthrough/entra-avery.png) · [AppFlowy group member](assets/scim-demo-walkthrough/web-group-member.png)

| Workspace | Web Members | Web Groups | Test member verified |
| --- | --- | --- | --- |
| Shared | 8 | 7 | Avery, Member |
| HR | 4 | 3 | Robin, Member |
| Executive | 3 | 2 | Avery, Member |

Each Web member count includes the setup owner. The SCIM monitor counts only people delivered through that connection.

<a href="assets/scim-demo-walkthrough/workspace-members.png"><img src="assets/scim-demo-walkthrough/workspace-members.png" width="680" alt="People tabs and member-role entries from each of the three workspaces"></a>

**Check Members and Groups as a workspace owner** · [MP4, 16 seconds](assets/scim-demo-walkthrough/members-and-groups.mp4)

https://github.com/user-attachments/assets/f7c8213c-80a8-4a9a-88bf-14428d97f29b

<a href="assets/scim-demo-walkthrough/web-executive-group.png"><img src="assets/scim-demo-walkthrough/web-executive-group.png" width="570" alt="Executive workspace People settings with the Groups tab showing Codir and one member"></a>

The Executive screenshot above shows the initial Codir group, before Avery was added.

**Find Avery in the synced Executive group** · [MP4, 10 seconds](assets/scim-demo-walkthrough/workspace-group-member.mp4)

https://github.com/user-attachments/assets/aa13a0f9-0910-4370-b4f8-7045c4e2c3d5

## 4. Set space access

The following space setup and access results come from the October eight-person exercise. In each test space, open **Manage Space → General**, select **Custom**, then set
**Space members → Can edit** and **Everyone else → Can view**. In **Members**, add
these editor groups as ordinary Space members:

| Workspace | Space | Editor groups |
| --- | --- | --- |
| Demo Workspace | General and Demo Intelligence | Admin, Super_Users |
| Demo Workspace | Internal IT | Admin |
| Demo Workspace | HR | Admin, HR |
| Demo Workspace | Product | Admin, Product |
| HR Workspace | General and Shared | W_RH_edit |
| Executive Committee Workspace | General and Shared | Codir |

Do not add viewer groups as Space members: that would give them Edit. Other
members of the same workspace already receive View. People outside that
workspace receive nothing from Everyone else.

For existing spaces, review owners, direct members and page shares first.
Public-to-Custom conversion can leave explicit members. Remove unintended demo
grants; ownership or another grant can otherwise preserve access.

<details>
<summary>See the Custom policy and editor-group assignment</summary>

<a href="assets/scim-demo-expanded/19-web-custom-space-permissions.png">
  <img src="assets/scim-demo-expanded/19-web-custom-space-permissions.png" alt="General uses Custom access with Space members Can edit and everyone else in Demo Workspace Can view" width="720">
</a>

*This policy gives ordinary Space members Edit and other admitted workspace members View.*

<a href="assets/scim-demo-expanded/20-web-super-users-space-grant.png">
  <img src="assets/scim-demo-expanded/20-web-super-users-space-grant.png" alt="Super_Users is assigned as an ordinary Space member in General" width="720">
</a>

*Super_Users receives Edit through the space’s member policy.*

</details>

## 5. Verify access

Test a document in every space as each person: **72 cases — 13 Edit, 23 View
and 36 No access**. Confirm the setup owner can open each target first.

| Expected access | What to check |
| --- | --- |
| Edit | Save a unique note, reload, and confirm it independently from the owner session |
| View | Try input and confirm saved content is unchanged |
| No access | Open the direct page URL and confirm denial without document content |

**October 2026 results.** All 72 Web checks passed, including 13 Edit, 23 View and 36 denied direct links.
Independent saved-content reads confirmed all 13 editor notes were saved and
none of the 23 attempted viewer notes were saved. API checks also confirmed
workspace roles, group membership and configured space grants.

Earlier test notes remain on these pages; use the person/group table for current access.

<details>
<summary>View access and denied direct links: Alice and Bob</summary>

<a href="assets/scim-demo-expanded/10-web-alice-general-view.png">
  <img src="assets/scim-demo-expanded/10-web-alice-general-view.png" alt="Alice views General Notes in Demo Workspace" width="720">
</a>

*Alice can read Demo pages but cannot save edits.*

<a href="assets/scim-demo-expanded/11-web-bob-hr-view.png">
  <img src="assets/scim-demo-expanded/11-web-bob-hr-view.png" alt="Bob views General Notes in HR Workspace" width="720">
</a>

*Bob can read HR Workspace pages.*

<a href="assets/scim-demo-expanded/12-web-bob-demo-denied.png">
  <img src="assets/scim-demo-expanded/12-web-bob-demo-denied.png" alt="Bob receives No access to this page when opening a Demo page directly" width="720">
</a>

*HR membership does not grant Demo access; a direct Demo page link is denied.*

</details>

<details>
<summary>Edit access: Charlie, Farah, Hugo, Grace, Eve and Dana</summary>

<a href="assets/scim-demo-expanded/13-web-charlie-editor.png">
  <img src="assets/scim-demo-expanded/13-web-charlie-editor.png" alt="Charlie opens his saved edit in Demo Intelligence" width="720">
</a>

*Charlie — Super_Users: edits General and Demo Intelligence; views the other Demo spaces.*

<a href="assets/scim-demo-expanded/14-web-farah-hr-space-editor.png">
  <img src="assets/scim-demo-expanded/14-web-farah-hr-space-editor.png" alt="Farah opens her saved edit in the HR space inside Demo Workspace" width="720">
</a>

*Farah — HR: edits Demo’s HR space. This is separate from HR Workspace.*

<a href="assets/scim-demo-expanded/15-web-hugo-product-editor.png">
  <img src="assets/scim-demo-expanded/15-web-hugo-product-editor.png" alt="Hugo opens his saved edit in Product" width="720">
</a>

*Hugo — Product: edits Product and views the other Demo spaces.*

<a href="assets/scim-demo-expanded/16-web-grace-hr-workspace-editor.png">
  <img src="assets/scim-demo-expanded/16-web-grace-hr-workspace-editor.png" alt="Grace opens her saved edit in HR Workspace Shared" width="720">
</a>

*Grace — W_RH_edit: edits both HR Workspace spaces, with no Demo membership.*

<a href="assets/scim-demo-expanded/17-web-eve-executive-editor.png">
  <img src="assets/scim-demo-expanded/17-web-eve-executive-editor.png" alt="Eve opens her saved edit in Executive Committee Workspace" width="720">
</a>

*Eve — Codir: edits Executive pages while remaining a Member; views Demo pages.*

<a href="assets/scim-demo-expanded/18-web-dana-admin-editor.png">
  <img src="assets/scim-demo-expanded/18-web-dana-admin-editor.png" alt="Dana opens her saved edit in Internal IT" width="720">
</a>

*Dana — Admin: edits all five configured Demo spaces. Workspace administration is a separate check.*

</details>

Check administration separately: Dana can administer Demo, ordinary Members
cannot, and none of these people has instance administration. Document editing
does not prove database or creation permissions.

## 6. Move Charlie to another group

Charlie starts in **Super_Users**. Move him to **HR** without deleting his account:

1. In Entra, add Charlie to **HR** and deliver that addition.
2. Confirm his new membership is applied, then remove him from **Super_Users**.
3. Deliver the removal and check AppFlowy's group monitor.
4. Open the same pages as Charlie and compare access below.

In the October run, both changes were delivered with **Entra → Provision on demand**.
The result demonstrates the access change after SCIM delivery; it is not a new
scheduled-cycle timing test.

<details>
<summary>See the source group changes</summary>

<a href="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png">
  <img src="assets/scim-demo-expanded/21-entra-charlie-added-to-hr.png" alt="HR contains Charlie and Farah after Charlie is added" width="720">
</a>

*Add Charlie to HR before removing his old assignment.*

<a href="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png">
  <img src="assets/scim-demo-expanded/22-entra-charlie-removed-from-super-users.png" alt="Super_Users has no members after Charlie is removed" width="720">
</a>

*The source removal leaves Charlie in HR, still assigned to the Demo application.*

</details>

<a href="assets/scim-demo-expanded/23-admin-charlie-move-synced.png">
  <img src="assets/scim-demo-expanded/23-admin-charlie-move-synced.png" alt="AppFlowy shows HR with two members and Super_Users with zero, both Synced" width="720">
</a>

*The received groups match the move: HR has Charlie and Farah; Super_Users is empty.*

| Charlie's access | Before: Super_Users | After: HR |
| --- | --- | --- |
| General and Demo Intelligence | Edit | View |
| HR space inside Demo Workspace | View | Edit |
| Internal IT and Product | View | View |
| HR Workspace and Executive Committee Workspace | No access | No access |

All nine fresh-session checks passed after the move. Charlie kept the same
account and workspace membership. His previous notes remained, and his new HR
edit was saved. No user was deleted or recreated.

<details>
<summary>See Charlie's access after the move</summary>

<a href="assets/scim-demo-expanded/24-web-charlie-after-move-view.png">
  <img src="assets/scim-demo-expanded/24-web-charlie-after-move-view.png" alt="Charlie views Demo Intelligence after losing Super_Users membership" width="720">
</a>

*His earlier note remains. Fresh-session input and saved-content checks confirmed View access.*

<a href="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png">
  <img src="assets/scim-demo-expanded/25-web-charlie-after-move-hr-edit.png" alt="Charlie opens his saved HR note after joining HR" width="720">
</a>

*Charlie can now edit the HR space inside Demo Workspace.*

</details>

**Client limitation:** an already-open editor still allowed local typing after
access was reduced, and that text could remain after reloading the tab. Independent
server reads confirmed the forbidden text was not saved. A fresh isolated session
showed the correct read-only content. Reloading an old tab alone is therefore
not enough to verify that access has refreshed.

To restore the example, add Charlie back to Super_Users and verify delivery
before removing HR. We completed this restoration: Charlie's nine access checks
passed again, all nine workspace groups returned to one member each, and seat
usage stayed at 9/10. His HR note remained after he lost HR editing access.

<details>
<summary>See the restored baseline</summary>

<a href="assets/scim-demo-expanded/26-admin-baseline-restored.png">
  <img src="assets/scim-demo-expanded/26-admin-baseline-restored.png" alt="Demo's six groups are restored to one eligible member each and Synced" width="720">
</a>

*HR returns to Farah only; Super_Users returns to Charlie only. The other groups are unchanged.*

</details>

The [October 11 record](assets/scim-demo/CAPTURE_NOTES.md) separately covers a
scheduled group move, HR viewer/editor changes, workspace offboarding, Owner
role demotion, and group creation, renaming and deletion using Alice and Bob.
Those are earlier results, not additional tests with these eight personas.

## Current limitations

| Requirement | Current limitation |
| --- | --- |
| Different groups get View/Edit while everyone else is denied | Ordinary Space members share one level; this recipe lets other admitted workspace members View |
| Edit pages but forbid space creation, or let only selected groups create spaces | The inspected clients cannot enforce the requested per-person/group creation rules |
| Only selected people create workspaces | Requires implementation |
| Automatic access to all future spaces | Explicit grants do not provide a future-space policy |
| Owner can open every Private space | Workspace Owner has no blanket Private-space bypass |
| No access overrides another group's grant | This example uses absence of a grant, not an overriding deny |
| Immediately refresh a previously open editor after revocation | Old local state can remain editable; the fresh-session and saved-content checks above are required |

Promotion to workspace Owner does not automatically add ownership of existing
Custom spaces. Demotion does not remove separately assigned space ownership.
License activation here is not proof of automatic recovery from an earlier seat
failure. See the [capture notes](assets/scim-demo-expanded/CAPTURE_NOTES.md) for
build provenance and the exact evidence collected.
