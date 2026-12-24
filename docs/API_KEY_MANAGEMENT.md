# API Key Management and BYOK

## Current status

The backend has a credential API prototype: bearer JWT validation, owner/tenant
scoping, AES-256-GCM envelope encryption with an environment-supplied wrapping
key, masked key references, credential CRUD and metadata-only audit rows. A
frontend settings screen is present.

This is not a production-ready BYOK service. There is no sign-in or token
issuance integration, no managed KMS, no provider connectivity/credential
consumption, and no verified managed-key rotation or recovery lifecycle. The
credential test endpoint explicitly returns `501 Not Implemented`. The UI
requires an access token that users cannot yet obtain through the application.
Do not represent this feature as generally ready for end users.

Provider credentials must not be added to frontend bundles, source control,
logs, URLs or browser storage. The UI transmits a credential to the API over
the configured origin; production deployments require HTTPS and authenticated
sessions.

## Local development

Use untracked environment variables or a local ignored `.env` file. Keep
`.env.example` to placeholders. `CREDENTIAL_MASTER_KEY` must be a base64
encoding of 32 random bytes; `JWT_SECRET` must be a separate high-entropy
secret. Do not use production credentials for local development. Rotate any
credential that is accidentally exposed.

## Required design before implementation

1. Authenticate and authorize the user and tenant before credential access.
2. Bind credentials to a provider, tenant and narrow purpose.
3. Replace/augment the current environment-key wrapping with managed
   KMS/envelope-encryption. Keep encryption keys separate from application
   data and implement versioned rotation and recovery.
4. Restrict decryption to the minimum service identity and operation scope.
5. Never return plaintext credentials to clients after submission; never log
   credentials, authorization headers, signed URLs or provider error payloads
   that might contain them.
6. Support explicit creation, update, revocation and deletion, with audit
   records that exclude secret material.
7. Prevent cross-tenant access and test authorization boundaries, key rotation,
   failure handling and redaction.
8. Define retention, incident response, provider terms and user consent.
9. Prefer short-lived provider tokens and delegated OAuth where supported.
10. Keep secrets out of untrusted pull-request and CI workflows.

Do not claim production BYOK support until sign-in, managed key lifecycle,
authorization, provider integration, audit and security tests are implemented
and reviewed. The existing encryption prototype is real code, but this
documentation does not improve or certify its security.
