---
name: principle-test-behavior-not-implementation
description: Use when writing, revising or evaluating a regression test.
metadata:
  opencode/autoinvoke: "false"
---

# Test observable behavior

Drive a realistic input through the supported interface. Assert the precise
result, error or durable effect a consumer depends on. Replace external
dependencies at their boundary when isolation is necessary.

Would a wrong result or duplicated effect fail the test? Would renaming a
private helper or changing internal call order leave it green? Adjust the
assertions until both answers are yes.
