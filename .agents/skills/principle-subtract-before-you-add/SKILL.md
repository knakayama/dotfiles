---
name: principle-subtract-before-you-add
description: Use before extending a feature that already has overlapping paths, flags or compatibility code.
metadata:
  opencode/autoinvoke: "false"
---

# Subtract before you add

Find which existing paths serve the requested behavior. Check consumers,
configuration and supported versions before treating any path as obsolete.

Try removing a redundant branch or consolidating duplicate policy first.
Run existing examples to confirm retained contracts still hold. Add only
the behavior that remains missing.
