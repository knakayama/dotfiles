---
name: principle-type-system-discipline
description: Use when designing signatures, mapping schemas or handling optional fields and variants.
metadata:
  opencode/autoinvoke: "false"
---

# Express constraints in types

Find a value combination that the function cannot handle. Where supported,
use a variant carrying just its required fields, distinct types for easily
confused units or exhaustive handling of alternatives.

Reuse authoritative schema types when they express the contract. Check that
a representative invalid call fails type checking. A cast cannot establish
that incoming data meets the contract.
