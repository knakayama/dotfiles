---
name: architect
description: Plan a nontrivial implementation before committing to data ownership, interfaces or module boundaries.
---

# Architect

Skip formal comparison for a straightforward edit. For a consequential design,
use only the relevant principles below, reusing any already loaded.

1. Trace a representative request across affected systems. Mark where state
   lives, who can write it and what callers rely on.
2. Sketch the proposed data structures, types, signatures and module boundaries.
   Use `principle-foundational-thinking` and `principle-model-the-domain` for
   state, or `principle-boundary-discipline` for external dependencies.
3. When there is a real choice, compare a local edit with an alternative on
   readability, maintenance, future changes and operational burden. Use
   `principle-open-closed` for independent variation and
   `principle-redesign-from-first-principles` for a broken assumption.
4. State the chosen design, trade-off and how to test its riskiest assumption.
   Revisit the choice if implementation reveals a conflicting constraint.
