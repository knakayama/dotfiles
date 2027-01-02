---
name: principle-open-closed
description: Use when adding requirements, designing extension points or evaluating components that change independently.
metadata:
  opencode/autoinvoke: "false"
---

# Open-Closed Principle

Name a concrete variation and the stable contract around it. Trace which
modules would change for the next known case. Separate responsibilities
that evolve for different reasons. Prefer composing a small policy with the
stable code when this keeps edits local.

Compare that design with editing the component directly. Pay for an
abstraction when reduced coupling, clearer ownership or cheaper changes
justify the added indirection. A local edit is often simplest for a single
case. Check that existing consumers still work.
