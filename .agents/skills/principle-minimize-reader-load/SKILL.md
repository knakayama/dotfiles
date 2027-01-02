---
name: principle-minimize-reader-load
description: Use when reviewing complexity or when a reader must follow several calls or mutations to explain a result.
metadata:
  opencode/autoinvoke: "false"
---

# Minimize reader load

Trace one output back to its inputs. Count how many files a reader must open
and which earlier mutations they must remember.

Inline forwarding that hides no policy. Narrow the lifetime of mutable state
and name intermediate results when that exposes intent. Read the path again.
Can someone identify the rule, its inputs and every writer without guessing?
