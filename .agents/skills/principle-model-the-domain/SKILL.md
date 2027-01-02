---
name: principle-model-the-domain
description: Use when designing data structures or when several branches interpret the same flags or state transitions.
metadata:
  opencode/autoinvoke: "false"
---

# Model the domain

Describe a real example using the vocabulary of its users. Identify entities,
relationships and legal transitions. Put each rule where that concept lives.

For example, if multiple flags encode one lifecycle, try a single status
with explicit transitions. Walk a normal case and a forbidden transition
through the model. Keep separate facts independent when both can be true.
