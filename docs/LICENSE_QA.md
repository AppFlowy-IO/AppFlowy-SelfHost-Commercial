# License Q&A

[Documentation](README.md)

A license raises the limits of a self-hosted AppFlowy server and turns on the features of your
plan. This page answers common questions about activating a license, moving a licensed server,
renewal, and seats.

## Contents

**The basics**

1. [Do I need a license?](#1-do-i-need-a-license)
2. [What does a license include?](#2-what-does-a-license-include)

**Activate a license**

3. [How do I activate a license?](#3-how-do-i-activate-a-license)
4. [What happens during activation?](#4-what-happens-during-activation)
5. [Can I activate a license without internet access?](#5-can-i-activate-a-license-without-internet-access)

**Moving and restoring a licensed server**

6. [Is the license tied to one machine?](#6-is-the-license-tied-to-one-machine)
7. [Does the license survive a new host or another availability zone?](#7-does-the-license-survive-a-new-host-or-another-availability-zone)
8. [Does the license survive a restore?](#8-does-the-license-survive-a-restore)
9. [I run several Cloud replicas. Is that several installations?](#9-i-run-several-cloud-replicas-is-that-several-installations)
10. [Can I use one license on a second server, such as staging?](#10-can-i-use-one-license-on-a-second-server-such-as-staging)
11. [What if I have to change the server address, the bucket or the JWT secret?](#11-what-if-i-have-to-change-the-server-address-the-bucket-or-the-jwt-secret)

**Renewal and expiry**

12. [What happens when the license expires?](#12-what-happens-when-the-license-expires)
13. [How do I apply a renewal or a seat change right away?](#13-how-do-i-apply-a-renewal-or-a-seat-change-right-away)

**Seats**

14. [Who uses a seat?](#14-who-uses-a-seat)
15. [What happens when all seats are taken?](#15-what-happens-when-all-seats-are-taken)

**Troubleshooting**

16. [Activation fails](#16-activation-fails)
17. [Upgrade Plan shows "AppFlowy billing is currently unavailable"](#17-upgrade-plan-shows-appflowy-billing-is-currently-unavailable)
18. [AI still asks for a license](#18-ai-still-asks-for-a-license)
19. [Get help](#19-get-help)

## The basics

### 1. Do I need a license?

No. Without one, the server runs as the Community Edition, with 1 member and 3 guests. A license
raises these limits and turns on the features of your plan, such as AI,
[single sign-on and SCIM](AUTHENTICATION.md#enterprise-identity), and
[AI apps (MCP)](docker-compose.md#ai-apps-mcp).

### 2. What does a license include?

A license belongs to your billing account. It sets:

- how many members and guests you can have
- which features are on
- when it expires
- on how many installations it can be used

## Activate a license

### 3. How do I activate a license?

Online activation is available by default. For a license issued with `outbound_off=true`,
[install from text](#5-can-i-activate-a-license-without-internet-access).

1. Open the Admin console and go to **Upgrade Plan** (`https://your-host/console/upgrade-plan`).
2. Click **Sign in to Billing**, then **Get OTP Code**. Enter the code sent to your administrator
   email and click **Confirm**. The default `admin@example.com` cannot receive codes: change the
   email in **Account Settings** first.
3. Get the license in one of these ways:
   - **Buy a plan.** Click **Upgrade** and pay on the Stripe page that opens. When you return,
     the license is installed for you.
   - **Redeem an invitation code.** Open the account menu and click **Redeem Code**. See
     [Invitation code](LICENSE_INVITE_CODE.md).
   - **Use a license that is already on your account.** It appears on the page with an
     **Apply License** or **Activate License** button. When exactly one license fits this server,
     it is applied without a click.
4. Check that the plan card shows **Installed**.

You never paste or upload the license itself. The one exception is a license for a server
without internet access: see [question 5](#5-can-i-activate-a-license-without-internet-access).

### 4. What happens during activation?

Your server registers this installation with AppFlowy, and the limits of your plan apply right
away.

Activation fails if your server cannot reach AppFlowy, or if the license is already in use on as
many installations as it allows.

### 5. Can I activate a license without internet access?

Yes, with a license that turns outbound connections off. To get one,
[contact AppFlowy enterprise support](https://appflowy.com/contact).

Cloud verifies the signed text and the installation ID locally. You do not need to sign in
to Billing or allow access to `beta.appflowy.cloud` to activate or renew this license.

For isolation **from first boot**, set `APPFLOWY_OUTBOUND_OFF=true` for Compose or Swarm,
or `global.outboundOff=true` for Helm. Keep it on during activation. The default is `false`.
Check the [network and image requirements](OUTBOUND_CONNECTIONS.md#choose-the-network-before-starting).

1. Sign in to your own Admin console and open
   `https://your-host/console/upgrade-plan?outbound_off=true` directly. This page skips plan
   and account requests even before the first license is installed. On a connected installation,
   opening the regular **Upgrade Plan** page can contact Billing until you install the license.
2. Click **Install license from text** and copy **This server's installation ID**. If the button
   is missing, your release does not support these licenses yet: enterprise support tells you
   which release to install.

   <img src="assets/license-qa/install-license-from-text.png" alt="Install license from text dialog with this server's installation ID above the License box" width="512">

3. Send the installation ID to enterprise support. They send back a license text issued for it.
4. Paste the license text into **License** and click **Install license**. The local setup page
   accepts only a signed offline license for this installation. It rejects an ordinary online
   license or text issued for a different installation without trying online activation.
5. Check that **Upgrade Plan** shows **Installed license** with **Outbound connection off**.

   <img src="assets/license-qa/installed-license-outbound-off.png" alt="Upgrade Plan showing the installed license with the Outbound connection off badge" width="720">

Keep the license text in a safe place. You can install it again on the same server, for example
after a [restore](#8-does-the-license-survive-a-restore).

Follow the [offline verification steps](OUTBOUND_CONNECTIONS.md#activate-and-verify-an-offline-installation)
to check your firewall and DNS logs before inviting users.

### Remove an offline license

To renew offline, install the updated license text directly. Removal is only needed when switching back to online operation or clearing a restored license.

1. Check your deployment setting. With the default setting, Billing and other external connections can resume immediately after removal. Keep `APPFLOWY_OUTBOUND_OFF=true` to maintain isolation.
2. In **Admin → Upgrade Plan**, select **Remove offline license**. Review the warning and confirm. Paid features end on this server. Billing still reserves the license for its original installation ID.
3. If the license changed, refresh the page and check the current license before trying again. If the host changed, restore the original `APPFLOWY_BASE_URL` and private storage first. Contact support if the database contains multiple installations.
4. To activate online, arrange the subscription change with support and [configure the deployment network](OUTBOUND_CONNECTIONS.md#choose-the-network-before-starting) for online access.

[Connecting MCP apps](OUTBOUND_CONNECTIONS.md#mcp-client-metadata) can contact the app publisher when only the signed restriction is in effect.

## Moving and restoring a licensed server

### 6. Is the license tied to one machine?

No. It is linked to your installation, not to hardware. You can replace the machine without
activating the license again.

### 7. Does the license survive a new host or another availability zone?

Yes. Replacing the machine, recreating the containers, upgrading the images, or moving to another
availability zone keeps the license. The new host must use the same storage bucket, the same
database and the same `.env` file as before.

This applies to licenses activated on release 0.20.5 or later. If yours was activated on an older
release, [contact AppFlowy](https://appflowy.com/contact) before you replace the machine.

### 8. Does the license survive a restore?

Yes, if you [restore](BACKUP.md#restore-the-server) to the same installation. The built-in
backup excludes the private installation identity. A restore preserves the identity already in
the destination bucket. A backup alone cannot recreate the original ID on a fresh server.

After the restore, open **Upgrade Plan**. If the plan card does not show **Installed**, click
**Apply License** for an online license. For an offline license, compare the installation ID
with the one you sent to support. If it matches, reinstall the signed text or request a reissue
for that ID while the license is active.

If the private identity is lost, the replacement gets a new installation ID. The original
server could still use its signed text if it restarted, because it checks the license locally.
Billing reserves the license for the original ID through the
[grace period](#12-what-happens-when-the-license-expires).
For immediate access on the replacement, send its new ID to enterprise support to request a
separate license.

### 9. I run several Cloud replicas. Is that several installations?

No. The replicas of one deployment count as one installation.

### 10. Can I use one license on a second server, such as staging?

A second server is a separate installation, and a license can be used on a limited number of
installations. If activation is refused because the license is already in use elsewhere,
[contact AppFlowy](https://appflowy.com/contact).

A license that turns outbound connections off is issued for one installation ID, so a second
server needs a separate license. Use a distinct license email for each independent installation.
Billing keeps only one active subscription per email, which matters for renewals and reissues.
Support can release a slot only after all previously issued copies have passed their signed
deadlines, including grace. Renew the expired license before requesting new text for another
installation.

A complete copy of the private installation state and its secrets carries the same ID. Protect
those backups and never run a restored copy alongside the original as an independent installation.

### 11. What if I have to change the server address, the bucket or the JWT secret?

[Contact AppFlowy](https://appflowy.com/contact) before you change `APPFLOWY_BASE_URL`, move to a
different storage bucket, or change `GOTRUE_JWT_SECRET`. Such a change can disconnect the server
from its license: it may fall back to the Community limits, and activating the license again may
fail.

A license that turns outbound connections off is issued for the installation ID of this server.
If the ID changes, the license cannot grant paid access. Its network restriction still applies
while the signed record remains installed. Restore the earlier settings and private runtime
state, or ask enterprise support about the new installation.

## Renewal and expiry

### 12. What happens when the license expires?

New and reissued offline licenses keep their paid limits and features for **30 days after expiry**.
If your installed license grants 90 days, that deadline still applies until you replace it. During the grace period,
**Upgrade Plan** shows the expiry date and the end of the grace period. Install the renewed
license text before the second date to avoid an interruption.

When the grace period ends, or at expiry for a license without a grace period, the server
returns to Community limits of 1 member, 3 guests and no paid features. The downgrade preserves
existing user accounts and data. An installed offline license continues to block automatic
external requests. See [how the downgrade affects sign-in and SCIM](AUTHENTICATION.md#notes-that-apply-to-every-method).

An online renewal applies automatically. For an offline renewal, [install the new license
text](#13-how-do-i-apply-a-renewal-or-a-seat-change-right-away) to restore paid access.

### 13. How do I apply a renewal or a seat change right away?

Open **Upgrade Plan**. When AppFlowy Billing has a newer license for this server, a
**License update available** notice appears. Click **Apply License**. If you do nothing, it is
applied automatically later.

With a license that turns outbound connections off, nothing is applied automatically. After a
renewal or a seat change, enterprise support sends you a new license text. Install it with
**Install license from text**, as in [question 5](#5-can-i-activate-a-license-without-internet-access).

## Seats

### 14. Who uses a seat?

- **Members:** every person who is an owner or a member of at least one workspace uses one seat.
  A person in several workspaces is counted once.
- **Guests:** people who are only guests, and pending guest invitations, count toward the guest
  limit.

The **Users** page of the Admin console shows **User Seats**, with the seats taken and available.

### 15. What happens when all seats are taken?

Adding a new person is refused with a seat limit or guest limit message. People who already have a
seat can still create and join other workspaces. To add people, add seats or change your plan in
**Upgrade Plan**. With a license that turns outbound connections off, ask enterprise support
instead ([question 13](#13-how-do-i-apply-a-renewal-or-a-seat-change-right-away)).

## Troubleshooting

### 16. Activation fails

Check that the `appflowy_cloud` container can reach `beta.appflowy.cloud` on port 443, then try
again. If it still fails, collect the license lines of the server log and send them to us:

```bash
docker compose logs --since 30m --timestamps --no-color appflowy_cloud | grep 'bind_license'
```

A license that turns outbound connections off needs no connection, and the message says why it
was refused. Most often it was issued for another server: the message then names both
installation IDs. Send the ID of this server to enterprise support and install the license text
issued for it.

### 17. Upgrade Plan shows "AppFlowy billing is currently unavailable"

Offline servers can use **Install license from text** without reaching Billing. For an online
license, check that [connected operation](OUTBOUND_CONNECTIONS.md#choose-the-network-before-starting)
is enabled, no offline license remains installed, and Cloud can reach `beta.appflowy.cloud`
over HTTPS. An unavailable database also prevents Cloud from contacting Billing.

### 18. AI still asks for a license

Check that your plan includes AI, and that `AI_APPFLOWY_HOST` equals `APPFLOWY_BASE_URL` in
`.env`, as in the supplied `deploy.env`.

### 19. Get help

On **Upgrade Plan**, open the Help menu and click **Copy license diagnostics**. Send the result,
with the log lines above, when you [contact AppFlowy](https://appflowy.com/contact).

With a license that turns outbound connections off, send the **License ID** and the installation
ID that **Upgrade Plan** shows, with the log lines above.
