---
name: git-worktree
description: Create or reuse a linked Git checkout under the target repository's `.worktrees/` directory. Use when the user asks for a Git worktree or an isolated checkout.
---

# Git worktree

1. Identify the target repository and inspect `git status --short --branch` and `git worktree list --porcelain`. Use the primary checkout as the root, even when the current directory is a linked worktree.
2. Use the requested branch and base. Infer a missing branch or base from the task and the repository's conventions. Validate the branch with `git check-ref-format --branch` and use the literal branch name as the path under `<repo>/.worktrees/`. For example, branch `feature/fix-metrics` uses `<repo>/.worktrees/feature/fix-metrics`.
3. Reuse the branch's existing checkout under `.worktrees/` when present. If a linked checkout is elsewhere, surface its path and use `git worktree move` when the user wants to relocate it. Preserve any files at the destination and the primary checkout's branch and edits.
4. Use `git check-ignore --no-index` to confirm Git ignores the destination. When needed, add `/.worktrees/` once to the repository's local exclude file from `git rev-parse --path-format=absolute --git-path info/exclude`. Keep this ignore rule out of the tracked `.gitignore`.
5. From the primary checkout, run `git worktree add -b <branch> <path> <base>` for a new branch or `git worktree add <path> <branch>` for an existing local branch. Quote the path and branch. Verify the branch at the new path and check the primary checkout's status. Use the linked checkout as the working directory for subsequent task commands.

Report the worktree path and branch. Git metadata updates use the session's normal sandbox approval mechanism.
