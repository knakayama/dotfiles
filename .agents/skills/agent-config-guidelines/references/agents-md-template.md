# AGENTS.md template

Adapted from DS-930 v1.0 section 2.1.3 (translated; Japan-government items such as information classification levels removed). Fill the brackets from what you found in the repo, delete what does not apply, and keep the result under about 200 lines. Do not add a directory tree or module list; the AI can read those from the code.

```markdown
# AGENTS.md — [project name]

## Overview
- Purpose of this repo: [1–2 sentences]
- Related docs: [design docs, ADR location]

## Structure and commands
- Language / runtime: [e.g. Python 3.12 / Node.js 22]
- Install dependencies: [e.g. uv sync / npm ci]
- Test: [e.g. pytest / npm test] (run after every change)
- Lint / SAST: [e.g. ruff check / npm run lint, semgrep]

## Testing and quality
- For new features or changes, write the test first and confirm it fails before implementing (TDD)
- For bug fixes, first write a test that reproduces the bug
- Before changing existing code that has no tests, add a test that pins current behavior
- Refactor only with passing tests, and commit refactors separately from behavior changes
- Put the requirement ID (e.g. REQ-001) in test names or commits so requirements map to tests
- After changes, run all tests and static analysis, and report results (including failures) in the PR

## Security
- Never put credentials or personal data in code, logs, commits, or output
- Parameterize SQL. Validate external input at system boundaries
- Do not skip authorization checks. Escape output. Do not expose internals (stack traces, SQL) in error messages
- No unsafe deserialization or dynamic code execution (eval)
- Use cryptographically secure random functions and org-approved cryptography
- Run SAST before opening a PR and fix findings

## Do not
- Read or commit .env files or files containing credentials
- Connect to production or use production data
- Change tests whose expected results a human has fixed (if a change seems needed, report why)
- Add dependencies without approval

## Stop conditions
- Stop and ask a human if the same failure repeats (2 tries with the same approach), the spec is ambiguous, or a step would violate the rules above

## Pull requests
- Describe the purpose, which parts used AI, and the tests run
```

## CLAUDE.md (when also using Claude Code)

```markdown
@AGENTS.md

## Claude Code specific
- [Only instructions that apply to Claude Code]
```

## Confirm-before-change rule (example)

```markdown
## Required confirmation before changes
- **Any change touching cost calculation or amount aggregation must be confirmed first**
  1. Compare values before and after the change on representative data
  2. Show the change and its impact to the user before implementing
- **Direct operations on production (DB updates, sending email) are prohibited**
  -> Verify in staging, then get explicit user approval before acting
```

Language-specific or framework-specific rules (for example, the JavaScript random function) go in path-specific rules files or per-project additions, not in the shared template.
