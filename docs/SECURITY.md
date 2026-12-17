# Security & Privacy

- **Password Hashing**: Argon2id via `argon2-cffi`.
- **Token Security**: Short-lived JWT access tokens + SHA-256 hashed rotating refresh tokens stored in `refresh_tokens`.
- **RBAC**: Enforced server-side via `require_roles(...)` dependencies.
- **SSRF Protection**: `app/security/ssrf.py` rejects non-HTTP(S) schemes, loopback, RFC1918 private ranges, link-local / cloud metadata (`169.254.169.254`), internal Docker hostnames, and resolves DNS before outbound fetches.
- **Prompt Injection & PII Defense**: `app/security/sanitizer.py` strips HTML/scripts, redacts email addresses and phone numbers, and filters untrusted instruction-override directives before storage or optional LLM inference.
- **Privacy Controls**: Users can export their data (`GET /api/v1/auth/export-data`) or delete their account (`DELETE /api/v1/auth/delete-account`). Private notes are never exposed in public reports.
