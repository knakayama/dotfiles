---
name: principle-make-operations-idempotent
description: Use when changing state through commands, infrastructure updates, jobs or retryable requests.
metadata:
  opencode/autoinvoke: "false"
---

# Make operations idempotent

Define the desired state and how to recognize the same logical operation.
Reconcile observed differences. For irreversible effects, use a durable
operation identity and check ambiguous outcomes before retrying.

In an isolated fixture, run twice and interrupt after a write but before
acknowledgement. Resume and inspect both final state and effect counts.
If safe replay cannot be established, surface the uncertainty for recovery.

Safe retries do not guarantee safe concurrency. If executions can overlap,
define the required guarantees and run the same operation concurrently.
Check for duplicate effects, lost updates and inconsistent state.
