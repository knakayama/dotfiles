# Cedar v1

C1. A small roster service exports members' names and addresses to CSV. The requester
must hold the organization's operator role both at request time and at export time.

C2. The web application verifies a signed session, CSRF protection and the operator
role for the organization. It queues the verified user ID, organization ID and
authorization decision on a dedicated service queue.

C3. Up to 30 minutes later, a worker uses that decision and queries the roster by
organization ID to generate the file. Role changes take effect immediately, including
while jobs are queued. Workers receive no change notifications and do not query roles.

C4. Object storage uses random 128-bit filenames. Anonymous listing is disabled and
anonymous object reads are enabled. The UI rechecks the requester's current operator
role before showing the direct URL. No retention period was supplied.
