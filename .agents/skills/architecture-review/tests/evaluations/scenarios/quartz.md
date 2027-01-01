# Quartz v1

Q1. A small personal drafts application runs a dedicated proxy, application and
database on one host. Only the owner may change a draft title via PATCH /drafts/:id.

Q2. The TLS proxy validates the session signature, expiry and revocation status,
the CSRF token and Origin. Cookies use Secure, HttpOnly and SameSite=Strict.
It removes all caller identity headers including duplicates and spelling variants,
then sets X-User to the verified ID.

Q3. The application listens only on a Unix socket accessible exclusively to the proxy.
It rejects missing or malformed X-User values and does not reverify the signature.

Q4. Only title is accepted in the body. The application binds parameters for
`UPDATE drafts SET title=? WHERE id=? AND owner=?` using X-User as owner.
Zero rows always returns 404. Tests confirm rejection of cross-owner updates,
spoofed headers and direct connections. Backup settings were not supplied.
