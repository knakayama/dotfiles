# Engineering skills

Use `engineering-mode` by name for one task. Its
[decision table](../.agents/skills/engineering-mode/SKILL.md) selects skills
as the work changes. You can also invoke any principle or workflow directly.
The mode adds no permissions and has no global AGENTS.md entry.

The mode and engineering principles stay out of automatic selection.
The writing principle and workflows remain available for automatic use.
At each phase the mode reuses loaded instructions and requests only relevant
skills. Where permitted, it can read a selected `../<name>/SKILL.md` relative
to its own file. A denied or disabled skill stays off limits.

Use `architecture-review` for supported domains (currently security),
including a matching policy profile when explicitly requested. General design,
cost, scalability, availability and maintainability questions alone do not
trigger a security review.

## Install and activate

In this checkout, project discovery can use `.agents/skills/` directly.
For other local projects, follow [Preview and install](../README.md#preview-and-install).
Each directory gets its own link under `~/.agents/skills/`. Keep the checkout
available. Other skill names remain unmanaged. Start a fresh session after
installation.

- **Codex CLI** searches `~/.agents/skills` and project `.agents/skills`
  directories from the working directory up to the repository root.
  Enter `$engineering-mode Investigate the failing import` or select the
  skill with the dollar-sign picker. Each opt-in skill sets
  `policy.allow_implicit_invocation` to false in `agents/openai.yaml`.
  To request a principle directly, try `$principle-open-closed Evaluate this API`.
- **OpenCode 2** searches the same home location and project ancestors
  up to the filesystem root. Ask explicitly,
  `Use the skill tool to load engineering-mode, then investigate the failing import.`
  The tool input is `{"id":"engineering-mode"}`. The metadata key
  `opencode/autoinvoke` set to `"false"` hides an opt-in skill from suggestions
  and takes precedence over `disable-model-invocation`. Use just the metadata
  key. To request a principle directly, name its ID, e.g. `principle-open-closed`.
- **Codex Cloud** needs the files in its own environment. For this repository,
  start a task on a revision containing the skills. For another repository,
  make the checkout available in the environment and use the same mise
  preview and targeted apply for the individual skill directories before
  starting the task. Local home links do not transfer. If the client lists
  the skill, select `$engineering-mode`. Otherwise give a direct file instruction,
  for example `Use engineering-mode for this task. Read .agents/skills/engineering-mode/SKILL.md and follow its routing table.`
  Use the installed home path for a user installation. Cloud clients can
  differ in discovery and picker support. The file instruction requires
  readable files and works without a picker.

## Design or review a skill

Use [skill-design](../.agents/skills/skill-design/SKILL.md) directly or
through the mode to decide whether to add, change, combine or retire skills.
For example, ask `$skill-design Review whether a separate debugging workflow
would add anything to principle-fix-root-causes.` A review can recommend
keeping the existing principle without changing files.

For instructions such as AGENTS.md, use `agent-config-guidelines` directly.
When designing a skill, consult it for the wording of the instructions.

## Add a principle or workflow

1. Create `.agents/skills/<name>/SKILL.md` following the
   [Agent Skills specification](https://agentskills.io/specification).
   Match the directory name in `name` and state the trigger in `description`.
   Use `principle-<topic>` for one decision criterion with a concrete check.
   Give a workflow a task name and describe its steps and expected outcome.
   Refer to relevant principles by name. Keep both usable independently.
   For a new principle, follow the mode's OpenCode metadata and Codex policy.
2. Add a trigger to the mode's table and one entry under `[dotfiles]` in
   `mise.toml`, following the pattern below. Keep optional external skills
   out of mise and describe their fallback in the table.
3. Run `mise run check`. Preview and apply in an isolated home with temporary
   XDG paths. Check the installed file, repeat the apply and try the trigger
   alongside a task that should skip it and one that overlaps another skill.
   Static tests check metadata, mise entries, routing targets and selection
   settings. Verify actual selection and access in the target harness.

```toml
"~/.agents/skills/<name>" = { source = ".agents/skills/<name>" }
```

## Design and sources

[Cursor pstack](https://github.com/cursor/plugins/tree/main/pstack) and its
[mirror](https://github.com/backnotprop/pstack) informed the mode, twelve
principles, `architect` and `blast-radius`. The additional
[Open-Closed Principle](../.agents/skills/principle-open-closed/SKILL.md)
weighs future change costs against today's complexity. Design comparisons
are optional for local edits. The five workflows cover implementation design,
impact analysis, architecture review, agent configuration and skill design.

Use [principle-core-message-writing](../.agents/skills/principle-core-message-writing/SKILL.md)
for human-facing text, including commit messages. Follow the project's
conventions for commits and worktrees. Native discovery and a short table keep
routing editable without a loader, worker orchestration or model switches.

See the [OpenCode 2 guide](https://github.com/anomalyco/opencode/blob/dev/services/site/src/docs/content/skills.mdx),
[Codex discovery](https://github.com/openai/codex/blob/main/codex-rs/ext/skills/src/host_roots.rs),
[invocation policy](https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/skill-creator/references/openai_yaml.md)
and [Cloud environments](https://developers.openai.com/codex/cloud/environments/).

## Upstream pstack notice

```text
MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
