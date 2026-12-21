---
name: agent-config-guidelines
description: Use when writing, reviewing, or restructuring files that instruct AI agents, such as AGENTS.md, CLAUDE.md, GEMINI.md, .claude/rules/*.md, .cursor/rules, .github/copilot-instructions.md, SKILL.md files, or subagent definitions (.opencode/agents/*.md, .claude/agents/*.md). Also use when deciding what belongs in those files versus Skills, hooks, or permission settings. Based on the Japan Digital Agency "AI-driven development practice guidebook" (DS-930 v1.0, 2026-12-17).
---

# Agent config file guidelines

Source: Digital Agency of Japan, DS-930 "AI駆動開発実践ガイドブック" v1.0 (2026-12-17), sections 1.7.3, 1.7.6, 2.1, 2.3.1, 2.3.2.
Tool details (file names, load order, setting keys) change fast. Before stating them as fact, check the tool's official docs. Notes in this skill were last checked 2026-12-19.

Apply these as defaults. If the user or repo has its own convention, follow it and mention the difference.

## Workflow

**Writing a new AGENTS.md**

1. Read the repo first: package manifests, Makefile/Taskfile, CI config, README, CONTRIBUTING, existing agent files. Take build, test, and lint commands from there. Never guess them.
2. Find what can cause damage in this repo: tests or scripts that call real cloud or production endpoints, destructive helpers, release triggers (tag pushes, deploy workflows), and credentials picked up from the environment. These repo-specific risks are often the most valuable lines in the file, so put them near the top.
3. Verify each command you plan to list:
   - Read-only commands (build, lint, unit tests with no external calls) can run directly.
   - Commands that modify files (`go mod tidy`, formatters, code generators, tool installs) should run in a throwaway copy or worktree.
   - Before running tests that call external services, check where they connect. Run them only against a local emulator or fake credentials. If you can't confirm that, don't run them.
   - Ask the user before installing global tools or starting services.
   - Otherwise, confirm the command in CI config. In the file, note any command that is known to fail or flake.
4. Fill [references/agents-md-template.md](references/agents-md-template.md). Keep a section only if the repo has that concern; a small CLI with no database does not need SQL or auth rules.
5. Cut: apply the deletion test (principle 2) to every line.
6. Run `scripts/check-agent-config.sh <repo-root>` and fix the findings.
7. Create `CLAUDE.md` or `GEMINI.md` only if the user uses that tool. When you do, make it import `AGENTS.md` (see Tool notes).
8. Report repo problems you found (broken hooks, wrong branch names, failing pinned tools) to the user separately. Put them in the file only when the agent needs a workaround.

**Reviewing an existing file**

1. Run `scripts/check-agent-config.sh <repo-root>`.
2. Go through the checklist below.
3. Propose cuts and moves before additions. Show the user the diff in line count.

## Principles

1. **One source of truth.** Shared instructions live in `AGENTS.md`. Tool-specific files only import it and add tool-specific extras. Never copy the same text into several files.
2. **Keep each file under about 200 lines.** Long files make the AI ignore individual rules. Move directory-specific rules to a nested `AGENTS.md` or `.claude/rules/*.md`, and move multi-step procedures to Skills. For each line ask: "If I delete this, would the AI make a mistake?" If not, delete it.
3. **Don't write what the AI can find in the code.** Skip directory trees, file lists, module summaries, and dependency lists. They go stale and cost lines. Write what the code cannot tell: commands, conventions that aren't enforced by tooling, decisions and their reasons, and prohibitions.
4. **Be concrete.** Replace "be careful with X" with an exact step or prohibition. When a rule is ignored, don't add emphasis (CAPS, "IMPORTANT"). Shorten the file, or enforce the rule with a hook or permission.
5. **Config is context, not enforcement.** The AI may not follow it. Anything that must never happen belongs in permissions, sandbox, or hooks. See [references/permissions.md](references/permissions.md).
6. **Confirm before changing critical logic** (billing, auth, permissions): compare before/after on representative data, show the impact, then implement. No direct production writes without explicit approval.
7. **Add a stop rule.** After 2 failures with the same approach, don't try it a third time. Stop, recheck assumptions, or ask the human. Also stop when the spec is ambiguous or a rule would be broken.
8. **Review and version it.** Shared files live in the repo and change through pull requests. Personal settings go in `CLAUDE.local.md` or user-level files, outside Git, and hold no team rules.
9. **Treat imported config as untrusted.** Config files, hooks, MCP settings, and Skills from repos you didn't write can carry malicious instructions. Read them before use.
10. **No secrets.** Never put credentials, tokens, or connection strings in agent files or prompts.
11. **Record the why.** Put design decisions and "why it is this way" in the file or an ADR.

## Working-method rules worth including

From section 1.7.6, when the project wants staged work:

- Investigate, then agree a plan with the human, then implement, then verify.
- The AI proposes. The human decides.
- "Done" means verified. The code was reviewed and run, and the tests have real assertions checked against the requirement. "Tests pass" or "deployed" alone is not done.

## Tool notes

Check official docs before relying on these.

| Tool | Main file | Notes |
| --- | --- | --- |
| OpenCode | `AGENTS.md`; global `~/.config/opencode/AGENTS.md` | Loads every `AGENTS.md` from workspace up to project root, and nested ones as it reads files. Falls back to `CLAUDE.md` in a directory with no `AGENTS.md`, and to `~/.claude/CLAUDE.md` when no global `AGENTS.md` exists. `instructions` in `opencode.json` adds more files. |
| Claude Code | `CLAUDE.md` (or `.claude/CLAUDE.md`); personal `CLAUDE.local.md` | Does not read `AGENTS.md` on its own, so `CLAUDE.md` must contain `@AGENTS.md`. Path rules go in `.claude/rules/*.md` with `paths:` frontmatter. |
| Codex CLI | `AGENTS.md`; global `~/.codex/AGENTS.md` | Nearest file wins. |
| Gemini CLI | `GEMINI.md`; global `~/.gemini/GEMINI.md` | Use `@AGENTS.md`, or set `context.fileName` in `settings.json`. |

## Other agent files

The same principles apply with these adjustments:

- **SKILL.md:** the `description` is the trigger, so it must say *when* to use the skill. Keep the body short and move long material to `references/` files the body links to.
- **Subagent definitions:** state the one job, the output format, and what the agent must not do. Enforce "must not" with the agent's `permissions`, not prose alone.
- **Cursor / Copilot instruction files:** keep them as thin pointers to `AGENTS.md` when the tool allows it. Otherwise keep them short and avoid diverging from `AGENTS.md`.

When the file links to other docs, those docs should be AI-readable. See [references/ai-ready-docs.md](references/ai-ready-docs.md).

## Review checklist

- [ ] Under about 200 lines (script checks)
- [ ] `AGENTS.md` is the source and other files import it (script checks `CLAUDE.md`)
- [ ] No text copied across files (script checks `CLAUDE.md` vs `AGENTS.md`)
- [ ] No emphasis words standing in for enforcement (script flags)
- [ ] No secrets (script flags common patterns)
- [ ] Personal files are not committed (script checks)
- [ ] Commands are correct and were run
- [ ] Nothing the AI could read from the code
- [ ] Rules are concrete
- [ ] Hard limits are backed by permissions, sandbox, or hooks
- [ ] Stop rule present
- [ ] Path-specific rules and procedures moved to rules files or Skills
