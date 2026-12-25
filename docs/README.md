# Self-hosted documentation

Choose the task you want to complete. Provider walkthroughs include screenshots,
expected results, and recordings; reference guides explain the settings and
operational limits.

## Deploy and maintain the server

| Task | Guide |
| --- | --- |
| See how the services work together and scale Worker replicas | [System architecture](ARCHITECTURE.md) |
| Plan hardware capacity and growth | [Hardware requirements and sizing](HARDWARE_SIZING.md) |
| Install or upgrade with Docker Compose | [Docker Compose](docker-compose.md) |
| Encrypt PostgreSQL and Redis storage in Compose | [PostgreSQL encryption guide](POSTGRES_ENCRYPTION.md) |
| Deploy with Docker Swarm | [Docker Swarm](docker-swarm.md) |
| Deploy to Kubernetes | [Helm chart](../helm/appflowy-cloud/README.md) |
| Store files in MinIO, AWS S3 (with keys or an IAM role), or another S3 service | [S3 storage](S3_CONFIG.md) |
| Allow selected connections or set up and verify an isolated installation | [Outbound connections from AppFlowy Cloud](OUTBOUND_CONNECTIONS.md) |
| Back up and restore the instance | [Server backup](BACKUP.md) |
| Investigate administrative and permission changes | [Audit logging](AUDIT.md) |
| Send audit events to a SIEM or log collector | [SIEM integration](SIEM.md) |
| Validate deployment configuration in CI | [Deployment CI](deployment-ci.md) |
| Redeem a license invitation | [Invitation code](LICENSE_INVITE_CODE.md) |
| Understand how a license is activated, checked, and kept when the server moves | [License Q&A](LICENSE_QA.md) |
| License a server that has no connection to AppFlowy | [License Q&A](LICENSE_QA.md#5-can-i-activate-a-license-without-internet-access) |
| Manage your billing card | [Billing Q&A](BILLING_QA.md) |

## Set up sign-in and automatic provisioning

Start with [Authentication](AUTHENTICATION.md) to choose a sign-in method. SCIM
keeps workspace users and groups synchronized; sign-in is configured separately.

| Task | Guide |
| --- | --- |
| Block email domains, approve signups or restrict signed-in access by IP | [Registration and sign-in rules](USER_ACCESS.md) |
| Configure OIDC / OAuth sign-in | [OIDC](OIDC.md) |
| Configure SAML sign-in | [Microsoft Entra ID](Entra_ID_SAML.md) · [Okta](OKTA_SAML.md) |
| Verify a domain, require SAML, manage sessions or restrict workspace creation | [Managed domains](MANAGED_DOMAINS.md) |
| Use SAML with SCIM accounts and repair an empty duplicate | [SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md) |
| Sign in against Windows AD or another LDAP directory | [LDAP](LDAP.md) |
| Let a backend read and edit rows as its Entra-signed-in users | [Delegated row access](DELEGATED_ACCESS.md) |
| Set up the SCIM endpoint, token, and attribute mappings | [SCIM setup and API reference](SCIM.md) |
| Understand roles, group moves, offboarding, and recovery | [SCIM operations](SCIM_OPERATIONS.md) |
| Verify eight users’ group roles and content access with screenshots | [SCIM permission matrix demo](SCIM_DEMO.md) |

### Choose an illustrated SCIM walkthrough

| Your source directory | Start here | What the media demonstrates |
| --- | --- | --- |
| Microsoft Entra ID | [Entra automatic sync](ENTRA_SCIM_AUTO_SYNC.md) | Real Entra delivery, group lifecycle, user moves, permissions, and seat recovery |
| On-premises Windows Server AD | [AD to SCIM](AD_SCIM_AUTO_SYNC.md) | Connector setup instructions, with separately identified Authentik and Entra downstream evidence; Windows AD import was not recorded |
| Authentik | [Authentik automatic sync](AUTHENTIK_AUTO_SYNC.md) | Group creation, renaming, membership changes, deletion, status, and retry |

Read the provider guide in order for initial setup. For an existing connection,
jump directly to [sync status and recovery](SCIM_OPERATIONS.md#check-sync-status)
or [role and permission mapping](SCIM_OPERATIONS.md#understand-roles-and-permissions).

## Configure application features

| Task | Guide |
| --- | --- |
| Select AI providers and models | [AI model configuration](MODEL_CONFIG.md) |
| Turn on AI Meeting transcription | [AI Meeting configuration](AI_MEETING_CONFIG.md) |
| Configure search | [Search configuration](SEARCH_CONFIG.md) |
| Connect Google Drive or Google Calendar | [Connections](CONNECTION.md) |
| Add a dashboard to a database and show it in a document | [Create and link a dashboard](features/dashboards.md) |
| Connect Claude, ChatGPT, Cursor, and other AI apps | [AI apps (MCP)](docker-compose.md#ai-apps-mcp) |
| Find the server API specification | [OpenAPI](OPENAPI.md) |

Use screenshots as visual guidance: labels can differ between releases. The
captions in each walkthrough distinguish real provider delivery, configuration
examples, and automated test evidence.
