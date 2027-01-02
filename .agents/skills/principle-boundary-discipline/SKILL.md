---
name: principle-boundary-discipline
description: Use when accepting external input, mapping errors or integrating a framework or service.
metadata:
  opencode/autoinvoke: "false"
---

# Keep external concerns at boundaries

Identify where trust or ownership changes. Parse and validate there, then
pass a domain value inward. Keep transport, persistence and vendor details
in the adapter. Recheck permissions where protected actions occur.

Exercise malformed input and an unavailable dependency. Callers should get
actionable errors and operators should retain safe diagnostic context.
