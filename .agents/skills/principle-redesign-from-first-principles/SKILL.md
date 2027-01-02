---
name: principle-redesign-from-first-principles
description: Use when a new requirement contradicts an existing assumption or forces repeated exceptions.
metadata:
  opencode/autoinvoke: "false"
---

# Revisit design assumptions

Write down the assumption that failed and the contracts that still matter.
Sketch how the system would work if both old and new needs were known today.

Compare that sketch with a local patch. If it removes recurring exceptions,
identify the smallest safe step toward it, including affected callers,
migration and documentation. Avoid a rewrite whose benefit depends on
unconfirmed requirements.
