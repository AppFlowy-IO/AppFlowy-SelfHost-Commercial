# Okta Authentication via SAML

[Documentation](README.md) / [Authentication](AUTHENTICATION.md)

Follow the [Okta SAML setup guide](https://appflowy.com/docs/How-to-log-in-using-Okta-SAML-2) to set up Okta authentication.

For this repository's environment variables, see [SAML settings](docker-compose.md#saml).

To sign in to accounts already created by SCIM, follow
[SCIM–SAML account linking](SCIM_SAML_ACCOUNT_LINKING.md) before testing. It explains
the required component upgrades, trusted connection, and safe repair of an empty
duplicate account. SAML configuration alone does not enable email-based linking.

To offer Okta alongside another SAML provider, [verify the shared email domain](MANAGED_DOMAINS.md)
and select both providers. Enter the domain in only one provider’s **Allowed Domains**.
To require Okta for that domain, choose it under **Sign-in method** after testing.
