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

You never paste or upload the license itself.

### 4. What happens during activation?

Your server registers this installation with AppFlowy, and the limits of your plan apply right
away.

Activation fails if your server cannot reach AppFlowy, or if the license is already in use on as
many installations as it allows.

### 5. Can I activate a license without internet access?

Not yet. We are working on support for servers with no outbound connection.

For now, to activate, your server (the `appflowy_cloud` container) must reach
`beta.appflowy.cloud` over HTTPS (port 443). Your browser only talks to your own server, except
for the Stripe page when you buy a plan.

[Outbound connections](OUTBOUND_CONNECTIONS.md) lists every connection the server makes to other
hosts and how to keep it off.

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

Yes. You do not need a new license after a [restore](BACKUP.md#restore-the-server). When the
restore has finished, open **Upgrade Plan**. If the plan card does not show **Installed**, click
**Apply License**.

### 9. I run several Cloud replicas. Is that several installations?

No. The replicas of one deployment count as one installation.

### 10. Can I use one license on a second server, such as staging?

A second server is a separate installation, and a license can be used on a limited number of
installations. If activation is refused because the license is already in use elsewhere,
[contact AppFlowy](https://appflowy.com/contact).

### 11. What if I have to change the server address, the bucket or the JWT secret?

[Contact AppFlowy](https://appflowy.com/contact) before you change `APPFLOWY_BASE_URL`, move to a
different storage bucket, or change `GOTRUE_JWT_SECRET`. Such a change can disconnect the server
from its license: it may fall back to the Community limits, and activating the license again may
fail.

## Renewal and expiry

### 12. What happens when the license expires?

The server goes back to the Community limits: 1 member, 3 guests, and no paid features. Nothing is
deleted. For sign-in and SCIM, see
[what a license expiry turns off](AUTHENTICATION.md#notes-that-apply-to-every-method).

After you renew, the limits of your plan come back automatically.

### 13. How do I apply a renewal or a seat change right away?

Open **Upgrade Plan**. When AppFlowy Billing has a newer license for this server, a
**License update available** notice appears. Click **Apply License**. If you do nothing, it is
applied automatically later.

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
**Upgrade Plan**.

## Troubleshooting

### 16. Activation fails

Check that the `appflowy_cloud` container can reach `beta.appflowy.cloud` on port 443, then try
again. If it still fails, collect the license lines of the server log and send them to us:

```bash
docker compose logs --since 30m --timestamps --no-color appflowy_cloud | grep 'bind_license'
```

### 17. Upgrade Plan shows "AppFlowy billing is currently unavailable"

The page reaches AppFlowy Billing through your server. Check that the `appflowy_cloud` container
can reach `beta.appflowy.cloud`, and that `APPFLOWY_COMMERCIAL_BILLING_ENABLED` is on in
**Admin → Environment**.

### 18. AI still asks for a license

Check that your plan includes AI, and that `AI_APPFLOWY_HOST` equals `APPFLOWY_BASE_URL` in
`.env`, as in the supplied `deploy.env`.

### 19. Get help

On **Upgrade Plan**, open the Help menu and click **Copy license diagnostics**. Send the result,
with the log lines above, when you [contact AppFlowy](https://appflowy.com/contact).
