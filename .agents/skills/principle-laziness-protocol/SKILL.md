---
name: principle-laziness-protocol
description: Use when scoping an implementation, refactoring or considering a new dependency or abstraction.
metadata:
  opencode/autoinvoke: "false"
---

# Choose the smallest sufficient change

Name the behavior that must change. Try the existing API or a direct edit
at the owner of that behavior first. Keep unrelated cleanup out of the diff.

For each new layer, identify the decision it centralizes or the concrete
cost it removes. If all it buys is a place for hypothetical features,
leave it out. Keep explicit checks and diagnostics that make failures safe.
