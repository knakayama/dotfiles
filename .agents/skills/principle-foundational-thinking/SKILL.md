---
name: principle-foundational-thinking
description: Use before choosing storage, data structures or access patterns for new logic.
metadata:
  opencode/autoinvoke: "false"
---

# Start with data ownership

List the values that must persist, their lifetime and their authoritative
writer. Derive what can be recomputed. Sketch frequent reads and writes
before selecting a representation.

Walk through two competing updates. If one can silently erase the other,
define the consistency boundary and how the owner resolves conflicts.
