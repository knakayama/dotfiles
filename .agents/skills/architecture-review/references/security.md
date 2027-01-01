# Security review

Start with the most sensitive asset and trace one allowed and one denied operation.
Select relevant topics from each enabled source's index or headings.

- Identify entry points, principals, service identities and tenant boundaries. Check
  how identity is established, propagated, expired and revoked.
- Trace authorization to the resource operation. Check ownership, scope and tenant
  constraints on reads, writes and background work. Inspect negative tests and
  database enforcement before concluding a handler lacks protection.
- Follow sensitive data through storage, transit, backups, logs and deletion.
  Check who can access secrets and what crosses external boundaries.
- Compare intended exposure with deployed network rules, workload permissions,
  build identities, artifact provenance and deployment approvals.
- Examine failure paths, audit signals, containment and recovery proportionate
  to criticality. Document which runtime settings are unknown.

For each suspected gap state prerequisites, affected assets, existing mitigations
and a safe verification step. Use static evidence. Do not probe live systems.
Give credit for simple controls that meet the objective.
