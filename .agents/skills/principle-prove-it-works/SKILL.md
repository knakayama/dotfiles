---
name: principle-prove-it-works
description: Use after a change and before claiming a result, including for configuration and generated artifacts.
metadata:
  opencode/autoinvoke: "false"
---

# Prove it works

Turn the requirement into an observable outcome. Exercise the changed path
in a safe environment and inspect the result a consumer sees. For an installer,
open the installed file and check its contents even when the command succeeds.

Check a relevant failure or regression case. Report what ran, what you
observed and which claims remain unverified. Explain any limits of a fixture.
