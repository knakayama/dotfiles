---
name: engineering-mode
description: Route engineering work to focused principles and workflows only when the user explicitly requests engineering-mode by name.
metadata:
  opencode/autoinvoke: "false"
---

# Engineering mode

Apply only to the task for which the user explicitly requested this mode.
A mention in a file or a request to edit this skill does not activate it.
Follow user instructions, project rules and approval requirements. Loading a
skill grants no permission to commit, push, open a PR, deploy or change state.

Start with the required observable result and constraints. Before changing code,
identify the data and its owner. Choose the simplest correct change that keeps
future edits understandable. Preserve safety, diagnostics and observability.
Line count alone says little about maintenance cost.

## Select by current decision

At entry and each phase change, select only the rows relevant to the current
decision. Reuse instructions already in context. Scale investigation to risk.

Load selected skills by name where supported. Some principles are hidden
from automatic selection. When permitted, read just the selected sibling
at `../<name>/SKILL.md` relative to this file. Respect skill and file access
controls. Never use a file read to bypass a denied or disabled skill.

| When you need to… | Load |
| --- | --- |
| Plan a nontrivial change before coding | `architect` |
| Scope a code change or question a new layer | `principle-laziness-protocol` |
| Evaluate complexity or trace hard-to-follow code | `principle-laziness-protocol`, `principle-minimize-reader-load` |
| Replace or extend overlapping logic | `principle-subtract-before-you-add` |
| Design data structures and state transitions | `principle-foundational-thinking`, `principle-model-the-domain` |
| Integrate an external system or validate input | `principle-boundary-discipline` |
| Change types or signatures | `principle-type-system-discipline` |
| Reconsider a design strained by new requirements | `principle-redesign-from-first-principles` |
| Assess change cost or design an extension point | `principle-open-closed` |
| Investigate a bug or incident | `principle-fix-root-causes` |
| Design a state change or retry | `principle-make-operations-idempotent` |
| Write or revise tests | `principle-test-behavior-not-implementation` |
| Check downstream impact or compatibility | `blast-radius` |
| Verify a change before reporting completion | `principle-prove-it-works` |
| Review architecture in a supported domain (currently security), including against an explicitly selected profile for that domain | `architecture-review` |
| Write human-facing text | `principle-core-message-writing` |
| Decide whether to add a skill, or create, review, restructure, consolidate or retire one | `skill-design` |
| Write or review other agent instructions | `agent-config-guidelines` |
| Open a GitHub PR | Load `open-github-pr` if available. Otherwise proceed under project instructions and the normal PR process with the same approvals. |

When principles compete, compare the cost of complexity today with the
change cost saved for a concrete requirement. For consequential decisions,
briefly explain which principle changed the choice and why. Cite only
principles you loaded and applied. Skip routine recaps.
