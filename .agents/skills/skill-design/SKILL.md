---
name: skill-design
description: Use when deciding whether an agent skill is needed or when creating, reviewing, restructuring, consolidating or retiring skills.
---

# Skill design

## Decide what warrants a skill

Describe a recurring task and the decision or outcome that should improve.
Compare it with what the agent can already do using project instructions
and existing skills. Prefer a short instruction or an existing skill when
either covers the need. Explain when leaving the collection unchanged is
the best outcome. For a review, report findings without editing files.

## Choose one responsibility

Compare the closest skill's trigger and output with the proposed change.
Follow local conventions. A mode selects guidance, a principle supplies
a reusable decision criterion and a workflow gives steps toward an outcome.
If two skills would answer the same request, narrow their triggers or
consolidate them. Before retiring one, identify who relies on it and which
behavior should survive.

## Fit the collection

Use only relevant guidance when available. Consult `agent-config-guidelines`
for instruction quality, `principle-subtract-before-you-add` for overlap and
`principle-open-closed` when a change would touch unrelated skills.

Follow the [Agent Skills specification](https://agentskills.io/specification).
State the trigger in the description. Keep the skill usable on its own,
refer to shared guidance by name and defer supporting material until needed.
Preserve permission boundaries. Check official documentation for any
harness-specific behavior.

Trace discovery, installation, routing and documentation. Update affected
references, remove obsolete routes and check for cycles.

## Check the result

Verify frontmatter, links and the installed or discovered files. Try a task
that should select the skill, one that should skip it and one that overlaps
a neighboring skill. For a retirement, check where former requests go.
Report the decision, evidence and gaps. Distinguish expected routing from
selection observed in a running agent.
