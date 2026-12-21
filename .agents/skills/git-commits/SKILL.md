---
name: git-commits
description: Review all uncommitted Git changes, group them into coherent conventional commits, and create the commits. Use when asked to commit current changes or generate and create conventional commits.
---

# Generate conventional commits

Review the complete working tree and create one conventional commit per logical group within the scope of the user's request. The request to commit authorizes those groups. Proceed without a separate confirmation, including when the work spans multiple commits or repositories. Honor any review or approval step the user explicitly requests. Follow the environment's permission requirements for Git operations.

## 1. Inspect repository state

Run and inspect:

1. `git diff --stat`
2. `git diff`
3. `git diff --cached --stat`
4. `git diff --cached`
5. `git status --short`
6. `git log --oneline -10`

Review every changed, staged, and untracked file. Do not overwrite, discard, or omit user changes. If there are no staged, unstaged, or untracked changes, tell the user and stop.

## 2. Group changes

Group whole files into logical commit units based on purpose. Never split hunks from one file across commits.

- Keep a feature and its supporting changes together when they form one coherent goal.
- Keep a bug fix and its associated tests together.
- Put independently meaningful infrastructure or configuration changes in their own commit; otherwise group them with the change they support.
- Put documentation in its own commit unless it is tightly coupled to an implementation.
- Include dependency and lockfile changes with the change that requires them.
- Make unrelated formatting or style changes their own commit.
- Keep all changes together when they are closely related and serve one purpose.

For each group, determine the conventional commit type, optional scope, concise imperative subject, and complete file list. Follow the recent repository commit style when compatible with conventional commits. Keep the subject under 72 characters and emphasize why the change was made.

Commit groups in this order:

1. Build, CI, infrastructure, and configuration
2. Refactoring and dependency changes
3. Core feature or fix implementation
4. Tests
5. Documentation

## 3. Create commits

For each in-scope group, in order:

1. Stage only the group's explicit paths with `git add -- <paths>`. Never use `git add .` or `git add -A`.
2. Commit only those paths with `git commit --only -m <subject> -- <paths>` to preserve unrelated staged changes. Pass an optional body or footer as a separate `-m` argument.

   ```sh
   git commit --only -m 'type(scope): description' \
     -m 'Optional body explaining the motivation.' \
     -- path/to/file1 path/to/file2
   ```

   Run the commit as a standalone command. If the sandbox blocks writes to Git metadata, use the prefix `["git", "commit", "--only", "-m"]` for the escalated call so the matching allow rule applies.

3. Do not add assistant-generated attribution or co-author trailers.
4. Verify the commit succeeded before continuing. If a commit fails, stop and report the error; do not amend, retry with different paths, or change the user's staged state without asking.

Preserve staged changes outside the current group. Do not run `git reset`, `git checkout`, `git restore`, or other commands that discard or rewrite unrelated user state.

## 4. Report results

After all commits succeed, run `git log --oneline -N` where `N` is the number created. Report the number of commits and each hash and subject:

```text
Created N commit(s):
<hash1> type(scope): description
<hash2> type(scope): description
```

If the `creating-conventional-git-commits` skill is available, use it for commit-message formatting. Otherwise follow the conventional commit rules above.
