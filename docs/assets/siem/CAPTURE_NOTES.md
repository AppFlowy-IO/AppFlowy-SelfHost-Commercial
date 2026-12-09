# SIEM guide capture notes

Captured on December 9, 2026 for [Send audit logs to a SIEM](../../SIEM.md) from a production
build of the Admin console's **Developer settings** page, in the light theme at 1280 × 720.
The page ran against scripted server responses, so the token names, IDs, workspace, and events
are examples. The sidebar shows the entries of a self-hosted Team license with MCP running.
The token itself stays masked, as it is in the real dialog.

| File | What to check |
| --- | --- |
| `01-developer-settings.png` | **Settings → Developer settings** with the **Create token** button |
| `02-create-token.png` | Name, **One workspace** with a workspace selected, and **Read audit logs** checked |
| `03-save-token.png` | The one-time token, hidden, with its copy icon, **Test connection**, and **Test in terminal** |
| `04-test-connection.png` | Both test requests answered with HTTP 200 and one event each |
| `05-token-list.png` | A workspace token and an installation token with **Rotate** and **Revoke** |
| `06-test-saved-token.png` | **Test audit feed connection** with a token chosen under **Token to test**, and both test requests answered with HTTP 200 |
