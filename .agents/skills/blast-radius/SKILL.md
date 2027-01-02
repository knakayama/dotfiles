---
name: blast-radius
description: Trace what a proposed or implemented change could break beyond the diff and check the assumptions behind safe rollout.
---

# Blast radius

1. Describe the observable difference. Trace callers and dependent components,
   including indirect consumers such as jobs, configuration and stored records.
2. Follow changed API contracts, defaults and data formats across versions.
   Where relevant, walk through mixed deployments, rollback, resource use and
   alerts. Identify who would see each failure and how to detect it.
3. Pick the assumption whose failure matters most. Try to disprove it safely,
   for example by running an old reader against a new fixture. Use
   `principle-prove-it-works` for verification if needed.
4. Report affected consumers, evidence and unresolved risks in impact order.
   Distinguish tested behavior from source inspection and suggest the smallest
   safeguard or next check for each material gap.
