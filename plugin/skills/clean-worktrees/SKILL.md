---
name: clean-worktrees
description: Use when done with a worktree you made or were given, merged or not, or asked to clean up worktrees or the disk
---

# Clean Worktrees

Every worktree is a full checkout, often with its own dependencies, and nothing removes it by itself. So whoever is done with a worktree removes it in the same turn, **without a question, also when its branch is not merged**: the branch keeps the commits, and `git worktree add <path> <branch>` brings it back when feedback comes.

**Effort** `${CLAUDE_EFFORT}`: nothing to skip at `low` (shared rules: Effort).

## When you are done with yours

You are done when your work there is handed over, pushed, merged, or failed and reported, or the comparison it was made for has ended, and nobody works in it after you. A parallel run's builder leaves its worktree to the main conversation, which still integrates there.

1. Commit what is worth keeping to its branch, by name, unfinished work too. A detached HEAD with commits of its own gets a branch first: `git -C <path> branch <name>`. Delete what you made there only to work (a probe, a link to another folder's dependencies), copy out any ignored log or test report you still need (`*.log`, `test-results/`: they go with the worktree), stop what you started there, and leave it: run the next step from the main checkout, after the platform's own exit tool when your session runs inside the worktree.
2. Remove it:

   ```bash
   python3 -B ${CLAUDE_PLUGIN_ROOT}/skills/finishing-a-development-branch/scripts/sweep_worktrees.py done <path>...
   ```

3. Say what was removed, with its branch, and what was refused, with the reason the script printed.

## What stays

The script refuses, and says why: the main or the current worktree; a locked one; one with uncommitted or untracked files (a committed `.DS_Store` the Mac changed doesn't count: it is put back first), or ignored files no build or test run writes anew (a `.env`, a local database, notes, also inside a `logs/`); one in the middle of a rebase or a merge; one at a commit no branch, tag or remote ref contains; one in use by a process, or whose use could not be checked; one whose files another worktree or a copy of the repository links to (a shared `node_modules`: removing it breaks them all). A link from anywhere else it can't know: if you made one, remove it first. And a worktree the user asked to keep, or the host manages itself, stays.

A refusal is reported, not worked around: never `--force`, never `rm -rf` on a worktree, never unlock one you didn't lock, never delete someone else's files to make it clean. A folder "partly removed" is one git dropped but could not delete whole: report its path and size, and leave it. When a guard or a permission refuses the removal, report that too, and ask no other agent to do it.

An agent between two commands runs no process, so the script can't see it: a worktree that isn't yours is removed only as below.

## When the user asks to clean up

Their request is the yes for the whole repository. From the main checkout:

```bash
python3 -B ${CLAUDE_PLUGIN_ROOT}/skills/finishing-a-development-branch/scripts/sweep_worktrees.py unused [<folder>...]
```

It removes nothing: `unused` is what `done` would take, with sizes, merged or not; `kept` is the rest, each with its reason; `copies` is copies of the repository that are no worktree (an unpacked archive, a copied folder, a clone), found beside the worktrees, in the temp directory and in each folder you name (your scratch folder). Run `done` on the unused ones, except any that a running agent or an active progress file still names, or that was just made for work about to start; one you can't tell about stays and is reported. Then report the space freed, what stays and why, and the copies with their sizes: a copy is never deleted here, since git can't say what in it exists nowhere else.

## Comparing two versions

Never unpack or copy the whole repository for a comparison: `git worktree add --detach <path> <commit>` gives the same files, and git knows it, so it can be checked and removed like any other when the comparison ends.
