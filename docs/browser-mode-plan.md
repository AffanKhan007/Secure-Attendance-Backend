# Browser Mode Plan

The current backend is API-first and token-oriented. Browser mode is intentionally deferred until a frontend exists.

## Planned browser transport

- Keep short-lived JWT access tokens.
- Use hardened cookies for browser transport where appropriate:
  - `HttpOnly`
  - `Secure`
  - `SameSite=Lax` or stricter depending on deployment
- Keep refresh/session state server-side with the existing `refresh_sessions` table.

## Required browser hardening when frontend is added

- Add CSRF protection for any state-changing route authenticated by automatically sent cookies.
- Add browser-oriented security headers:
  - `Strict-Transport-Security`
  - `X-Content-Type-Options`
  - `Referrer-Policy`
  - `Content-Security-Policy`
  - frame/embed protections where needed
- Separate browser session concerns from auth-provider logic so OIDC/SAML adoption does not require domain rewrites.

## Auth-provider evolution

- Local username/password is implemented now.
- OIDC and SAML remain provider abstractions backed by `auth_providers` and `user_identities`.
- Authorization stays internal to Klocky through roles, permissions, and object/team checks regardless of auth source.
