# Enforcing limits: autonomy rules and permission examples

From DS-930 v1.0 sections 2.3.1 and 2.3.2. Text in `AGENTS.md` asks; these settings enforce. Setting names change between versions, so check the official docs before you copy them.

## What to limit

- No agent write access to production DBs, secrets, or infra config. No direct push to main/master.
- Get human approval before deleting files, changing permissions, sending or publishing externally, deploying, running billable operations, or changing production.
- Never use "skip all checks" modes (Claude Code `bypassPermissions`, Codex `danger-full-access`).
- Don't disable hooks or security settings. If you must disable one temporarily, get approval and record it.
- Add a human review point for large changes (guide example: more than 10 files or 300 lines).
- Unattended runs (CI, schedules) can't answer prompts, so set every rule to allow or deny with least privilege, and cap time and cost. Run external actions (push, post, send) as a separate step that a human approves.
- Give agents their own least-privilege credentials, separate from any human's. Keep production credentials unreachable from dev environments. Log what the agent runs.
- Treat fetched external content (web pages, documents, RAG data) as data, not instructions. Ask for approval before tool calls that follow a fetch.

## How to split deny / ask / allow

Decide by whether the action can be undone:

- **deny:** cannot be undone, or sends data out. Examples: force push, history rewrite, reading credentials, `curl`/`wget`, production changes.
- **ask:** large impact but reversible. Examples: adding a dependency, `git commit`, `rm`.
- **allow:** read-only or local only. Examples: diff, tests, lint.

Rules that filter command arguments (allowing one URL, say) are easy to get around with different syntax. Limit shell network and file access with a sandbox. Limit file tools and web tools with permission rules. Hooks only back these up, because string matching can be bypassed. The main protection is keeping production credentials out of the agent's reach.

## OpenCode (V2 syntax, checked 2026-12-19)

Rules go in `opencode.jsonc` as an ordered list, and **the last match wins**, so broad rules come first. If no rule matches, the effect is `ask`. V1 used `permission`/`bash`/`task`. V2 uses `permissions`/`shell`/`subagent`.

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "permissions": [
    { "action": "shell", "resource": "*", "effect": "ask" },
    { "action": "shell", "resource": "git status *", "effect": "allow" },
    { "action": "shell", "resource": "git diff *", "effect": "allow" },
    { "action": "shell", "resource": "npm test *", "effect": "allow" },
    { "action": "shell", "resource": "git push *", "effect": "deny" },
    { "action": "shell", "resource": "terraform apply *", "effect": "deny" },
    { "action": "read", "resource": "*.env", "effect": "deny" },
    { "action": "read", "resource": "*.env.*", "effect": "deny" },
    { "action": "read", "resource": "*.env.example", "effect": "allow" },
    { "action": "external_directory", "resource": "*", "effect": "ask" }
  ]
}
```

- Per-agent rules go under `agents.<id>.permissions` (or `permissions:` in agent Markdown frontmatter). They are appended after global rules.
- User config can loosen project rules. To block something across the org, use a managed `policies` entry, which can only turn a result into `deny`.

## Claude Code (example from the guide)

`.claude/settings.json`, shared in the repo. Deny rules are evaluated before ask and allow.

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "defaultMode": "default",
    "disableBypassPermissionsMode": "disable",
    "deny": [
      "Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)",
      "Bash(curl *)", "Bash(wget *)", "Bash(git push *)",
      "Bash(terraform apply *)", "Bash(kubectl * --context=*prod*)"
    ],
    "ask": ["Bash(git commit *)", "Bash(rm *)"],
    "allow": ["Bash(npm run lint)", "Bash(npm run test *)"]
  },
  "sandbox": {
    "enabled": true,
    "failIfUnavailable": true,
    "allowUnsandboxedCommands": false,
    "filesystem": {
      "denyRead": ["~/.aws", "~/.ssh", "~/.config/gcloud", "~/.kube/config", "~/.gnupg"]
    },
    "network": { "allowedDomains": ["registry.npmjs.org", "github.com", "api.github.com"] }
  },
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/block-production.sh" }] }
    ]
  }
}
```

- The sandbox covers shell commands only. Read, Edit, and WebFetch follow permission rules, so set both.
- Org-wide minimums go in `managed-settings.json`, which users can't override.
- If you want only approved MCP servers, use the `allowManagedMcpServersOnly` setting. Denying `mcp__*` would also block the approved servers, because deny is evaluated first.

Hook example (`.claude/hooks/block-production.sh`). Exit code 2 blocks the call and returns the reason to the AI:

```bash
#!/bin/bash
COMMAND=$(jq -r '.tool_input.command // ""')
if echo "$COMMAND" | grep -Eqi 'prod\.|production|--context[= ]?prod'; then
  echo "Commands that touch production are blocked" >&2
  exit 2
fi
exit 0
```
