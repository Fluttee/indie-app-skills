---
name: close-chat
description: The owner's checklist before a chat can be closed, and how finished work lands (commit on main, or a branch with a PR and squash or merge commit). Use when the owner asks whether the chat can be closed ("close chat đc chưa", "đóng chat được chưa", "xong chưa"), or says "commit push" for finished work.
---

# Close a chat cleanly

Before answering whether the chat can be closed, make everything clean, then answer.

## 1. Land the code

Commit and push to the remote. How the work lands (owner's decision, 2026-12-15, every repo, also when the owner only says "commit push"):

- **1 small commit** (a doc or note, a fix of a few lines in one or two files): commit on main and push. No branch, no PR.
- **1 big commit** (a feature, logic across several files or layers): branch, PR, squash merge.
- **Several commits**: branch, PR, merge commit.

Use the PR flow the project already uses, and say which one was picked.

These rules win over a project's own skill or docs that say to open a PR (checked 2026-12-20). A project skill that says "commit and open the PR" still lands 1 small commit on main. If the work was done on a branch, carry it to main, commit there, push, and delete the branch.

**Check the branch before committing "on main"** (learned 2026-12-23). Another session can switch the shared working tree to its own branch between your turns, with a clean status, so nothing looks wrong. Run `git branch --show-current` right before `git commit`:

- If it is not `main`, do not commit there and do not run `git checkout main` (that moves the other session's tree). Land the commit from a temporary worktree: `git worktree add <scratch>/wt-main main`, commit or `git cherry-pick <sha>` there, `git pull --rebase origin main`, push, then `git worktree remove <scratch>/wt-main`.
- Never run `git pull --rebase origin main` on a branch that is not `main`: it rebases that whole feature branch onto main and rewrites another session's history. If it already happened, find the branch's old tip in `git reflog show <branch>`, check that the tree is clean, `git reset --hard <old tip>` (it should match `origin/<branch>`), and land your commit from a temporary worktree as above.

## 2. Skills

Commit any skill changed or created in the task (the shared skills repo or the project's own skills), only those paths. Pushing a skill repo is optional.

## 3. Nothing left behind

- No uncommitted changes.
- No leftover branches or worktrees created in this chat. Remove a worktree only when it has no uncommitted work, everything is pushed or merged and no process runs inside it: `git worktree remove <path>` (never `--force`), then `git worktree prune`.
- No dev servers, `flutter run`, recordings or other background tasks still running.
- A phone or other device used in the chat has its screen off.

## 4. No open todo

If something must wait (a decision from the owner, a source not published yet), write it into the repo (its task list or a `docs/<TOPIC>_TODO.md`) with enough context that a new chat can start on it right away, and commit that note too. Never leave it only in the chat or in memory.

## 5. Report

What was committed, pushed or merged (with the PR link), and what is left and where it is noted.
