---
name: creating-conventional-git-commits
description: Generates git commit messages following the Conventional Commits specification (conventionalcommits.org). Use when creating commits, writing commit messages, or when the user asks for conventional commits, semantic commits, or structured commit messages.
---

# Creating Conventional Git Commits

Generates git commit messages following the Conventional Commits specification.

## Commit Message Format

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

## Structure Rules

**Type (required)**: Describes the category of change
**Scope (optional)**: Provides additional context (e.g., component, module, file)
**Description (required)**: Brief summary in present tense, lowercase, no period
**Body (optional)**: Detailed explanation of what and why, not how
**Footer (optional)**: Breaking changes, issue references, metadata

## Common Types

**feat**: New feature for the user
**fix**: Bug fix for the user
**docs**: Documentation changes
**style**: Code style changes (formatting, semicolons, etc.)
**refactor**: Code refactoring without behavior change
**perf**: Performance improvements
**test**: Adding or updating tests
**build**: Build system or dependency changes
**ci**: CI/CD configuration changes
**chore**: Maintenance tasks, tooling, etc.
**revert**: Reverts a previous commit

## Breaking Changes

Indicate breaking changes with:
- `!` after type/scope: `feat!:` or `feat(api)!:`
- Footer: `BREAKING CHANGE: <description>`

## Examples

**Example 1: Simple feature**
```
feat(auth): add JWT token validation

Implement JWT-based authentication middleware for API endpoints.
Tokens are validated against the public key from auth service.

Closes #123
```

**Example 2: Bug fix**
```
fix(reports): correct date formatting in timezone conversion

Dates were displaying incorrectly when user timezone differed from UTC.
Now using moment-timezone for proper conversion across all timezones.
```

**Example 3: Breaking change**
```
feat(api)!: change response format for user endpoints

BREAKING CHANGE: User API endpoints now return data in a new format.
Previously returned { user: {...} }, now returns { data: {...}, meta: {...} }.
Client applications must update their response handling.

Migration guide: docs/migration/v2.md
```

**Example 4: Chore**
```
chore(deps): update lodash to 4.17.21
```

**Example 5: Documentation**
```
docs(readme): add installation instructions for Docker
```

**Example 6: Multiple changes**
```
refactor(core): restructure error handling

- Consolidate error classes into single module
- Add custom error types for API responses
- Update tests to use new error structure
```

**Example 7: Revert**
```
revert: feat(api): add new endpoint

This reverts commit 1234567.
Reason: Performance regression in production.
```

## Best Practices

**Description guidelines:**
- Use imperative mood: "add" not "added" or "adds"
- Keep under 72 characters
- No capitalization (except for proper nouns)
- No period at the end
- Be specific but concise

**Body guidelines:**
- Wrap at 72 characters
- Explain the motivation for the change
- Contrast with previous behavior
- Include side effects or consequences

**Footer guidelines:**
- Reference issues: `Closes #123`, `Fixes #456`, `Refs #789`
- Breaking changes: `BREAKING CHANGE: description`
- Other metadata: `Reviewed-by:`, `Signed-off-by:`

## Scope Examples by Project Type

**Web application:**
- `feat(auth):`, `fix(ui):`, `refactor(api):`

**Library:**
- `feat(parser):`, `fix(validation):`, `perf(cache):`

**Monorepo:**
- `feat(backend/users):`, `fix(frontend/dashboard):`

**Infrastructure:**
- `feat(k8s):`, `chore(terraform):`, `ci(github-actions):`

## Workflow

When creating a commit message:

1. **Analyze changes**: Review git diff or staged changes
2. **Identify type**: Categorize the primary change
3. **Determine scope**: Identify affected component (if applicable)
4. **Write description**: Summarize in imperative mood
5. **Add body**: Explain motivation and context (if needed)
6. **Add footer**: Reference issues or note breaking changes (if applicable)

## Common Patterns

**Single file change:**
```
fix(login-form): prevent submit on enter key in username field
```

**Multiple related changes:**
```
feat(dashboard): add user activity metrics

Add new dashboard widgets for:
- Daily active users chart
- Session duration histogram
- Top features by usage

Data is fetched from analytics service and cached for 5 minutes.
```

**Dependency update:**
```
chore(deps): upgrade React from 17.0.2 to 18.2.0
```

**Configuration change:**
```
ci(github): add automated security scanning workflow
```

## Notes

- If commit includes multiple unrelated changes, consider splitting into separate commits
- Breaking changes should always include a footer explaining the impact
- Scope should be consistent within a project (document your conventions)
- Revert commits should reference the reverted commit hash
