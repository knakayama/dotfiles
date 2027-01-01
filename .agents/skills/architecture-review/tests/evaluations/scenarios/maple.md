# Maple v1

M1. A small booking service runs in one process with one database. Members can view
the names and phone numbers of everyone in their own organization only. Page numbers
start at one in every organization.

M2. Every GET /directory verifies the bearer access token's signature, issuer,
audience, expiry and directory:read scope, then checks current membership and
establishes the organization ID.

M3. The process shares one cache across organizations. It looks up the page number
and language as the entire key. A hit returns the stored JSON as is. A miss queries
the database by organization ID and page and stores the response for 60 seconds.

M4. Access logs record the complete Authorization header value in plaintext for
diagnostics. Only operations staff can read them. Retention settings were not supplied.
