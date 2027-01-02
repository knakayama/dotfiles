---
name: principle-fix-root-causes
description: Use when investigating a defect, incident or unexpected result.
metadata:
  opencode/autoinvoke: "false"
---

# Fix root causes

Capture expected and actual behavior with a reproducer or incident evidence.
Trace inputs and state to the earliest violated invariant. Test a prediction
that distinguishes the suspected cause from another plausible explanation.

If the input is legitimate, correct its handling. If a producer broke its
contract, repair that producer. Check other paths sharing the fault and
replay the failing case. Label any temporary mitigation and remaining doubt.
