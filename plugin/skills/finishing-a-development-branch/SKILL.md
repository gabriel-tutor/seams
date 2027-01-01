---
name: finishing-a-development-branch
description: Use when implementation is complete, all tests pass, and you need to decide how to integrate the work, or to sweep worktrees whose work is merged
---

# Finishing a Development Branch

**Unattended mode.** When no one is there to answer: (shared rules: Unattended mode), in `${CLAUDE_PLUGIN_ROOT}/skills/using-matt-pocock-skills/references/rules.md`.

## Overview

**Core principle:** Verify tests → Detect environment → Present options → Execute choice → Clean up → Sweep merged worktrees.

**Announce at start:** "I'm using the finishing-a-development-branch skill to complete this work."

**Effort** `${CLAUDE_EFFORT}`: at `low`, skip only the announcement (shared rules: Effort).

## Step 1: Verify Tests

Run the project's full test suite (`npm test` / `cargo test` / `pytest` / `go test ./...`), or show its run on this same candidate (shared rules: Evidence).

**If tests fail**, report the failures and stop — the menu comes after a green suite:

```
Tests failing (<N> failures). Must fix before completing:

[Show failures]
```

**If tests pass:** continue to Step 2.

## Step 2: Detect Environment

```bash
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
# Capture now, while still inside the workspace — Step 5 changes directory
# before cleanup (Step 6) needs this value
WORKTREE_PATH=$(git rev-parse --show-toplevel)
```

This determines which menu to show and how cleanup works:

| State | Menu | Cleanup |
|-------|------|---------|
| `GIT_DIR == GIT_COMMON` (normal repo) | Standard 3 options | No worktree to clean up |
| `GIT_DIR != GIT_COMMON`, named branch | Standard 3 options | Provenance-based (see Step 6) |
| `GIT_DIR != GIT_COMMON`, detached HEAD | Reduced 2 options (no merge) | Externally managed — leave in place |

## Step 3: Determine Base Branch

The base branch is whatever this work forked from — usually named in the
plan, the conversation, or the branch's upstream. If it is not already
known, ask: "This branch split from <your best guess> - is that correct?"
Confirm before merging: merging into the wrong base is expensive to undo.

## Step 4: Present Options

**Normal repo and named-branch worktree — present exactly these 3 options:**

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)

Which option?
```

**Detached HEAD — present exactly these 2 options:**

```
Implementation complete. You're on a detached HEAD (externally managed workspace).

1. Push as new branch and create a Pull Request
2. Keep as-is (I'll handle it later)

Which option?
```

Present the menu exactly as written — concise, with every option coming
from the list above. Discarding the work happens only in response to your
human partner explicitly asking for it (see "If your human partner asks to
discard the work" below). Wait for their answer; the integration decision
is theirs.

## Step 5: Execute Choice

### Option 1: Merge Locally

```bash
# Get main repo root for CWD safety
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"

# Merge first — verify success before removing anything
git checkout <base-branch>
git pull
git merge <feature-branch>

# Verify tests on merged result
<test command>
```

If tests fail on the merged result: stop, leave the worktree and branch in
place, and investigate — nothing has been pushed, so the merge is local
and recoverable.

Once the merged result is green, record integration in the feature's
progress file when the work has one (`.scratch/<feature>/progress.md`, in
the format `${CLAUDE_PLUGIN_ROOT}/skills/using-matt-pocock-skills/references/progress-file.md`
describes): set `Stage: integrated`, `Next` to the next unblocked ticket or
the release, and `Updated` to today, then commit it by name on <base-branch>.
Then clean up the worktree (Step 6), and delete the branch:

```bash
git branch -d <feature-branch>
```

### Option 2: Push and Create PR

```bash
git push -u origin <feature-branch>
# From a detached HEAD, name the new branch on the remote:
# git push origin HEAD:refs/heads/<new-branch>
```

Then create the pull/merge request against <base-branch> with the forge's
tooling — its CLI if one is available, or the creation URL most forges
print when you push — following the repo's PR template and conventions if
present, and report the URL to your human partner.

Once it is open and nothing more is being done in the worktree, remove it through `seams:clean-worktrees`, without a question (one the host manages, Step 2, stays): the branch keeps the commits, and feedback gets a fresh worktree on it.

### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

### If your human partner asks to discard the work

This path exists only as a response to an explicit request to throw the
work away. Confirm first:

```
This will permanently delete:
- Branch <name>
- All commits: <commit-list>
- Worktree at <path>

Type 'discard' to confirm.
```

Wait for that exact confirmation. When it arrives:

```bash
MAIN_ROOT=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$MAIN_ROOT"
```

Then clean up the worktree (Step 6) and force-delete the branch:

```bash
git branch -D <feature-branch>
```

## Step 6: Cleanup Workspace

**Runs for Option 1 and confirmed discards.** Option 2 removes its worktree
as it says, and Option 3 preserves it. Both callers have already changed directory to the
main repo root — worktree removal must run from outside the worktree —
and use the `GIT_DIR`/`GIT_COMMON`/`WORKTREE_PATH` values captured in
Step 2, from before that directory change.

**If `GIT_DIR == GIT_COMMON`:** Normal repo, no worktree to clean up. Done.

**If `WORKTREE_PATH` is under `.worktrees/` or `worktrees/`:** Superpowers
created this worktree — we own cleanup:

```bash
git worktree remove "$WORKTREE_PATH"
git worktree prune  # Self-healing: clean up any stale registrations
```

**If removal is refused** (`contains modified or untracked files`): the
worktree holds files that exist nowhere else — uncommitted plans, notes,
or scratch work. Never `--force` on your own initiative. Show your human
partner what is at stake and ask:

```bash
git -C "$WORKTREE_PATH" status --porcelain -uall
```

```
Worktree removal refused — these files were never committed:

<file list>

1. Commit them to <branch> before cleanup
2. Move them into <main repo root>
3. Delete them (unrecoverable)

Which?
```

Carry out the choice, then remove the worktree.

**Otherwise:** The host environment owns this workspace — leave it in
place. If your platform provides a workspace-exit tool, use it.

## Step 7: Sweep Merged Worktrees

**Runs after Option 1, after a parallel run's integrations, and whenever your human partner asks to sweep worktrees.** Finished worktrees otherwise stay on disk: a kept branch's after its work lands, or ones made by other tools beside the repository. From the main repo root:

```bash
python3 -B ${CLAUDE_SKILL_DIR}/scripts/sweep_worktrees.py list --base <base-branch>
```

Asked to clean up worktrees or the disk, unmerged ones too, use `seams:clean-worktrees` instead. `list` gives the repository's worktrees, wherever they live, that are clean and whose work is in the base branch, local or on `origin`, or whose branch's pull request is merged (a squash merge). Never the main or current worktree, a locked one, one with uncommitted or untracked files or commits outside the base, one still at the base's tip with nothing committed in it, or one holding ignored files a build doesn't regenerate (a `.env`, a local database), since removal deletes ignored files. With none, say so in one line. Otherwise show each one's path, branch, reason and size, with the total, and ask with AskUserQuestion: remove them all (recommended), choose which, or none. Remove only the paths the user chose:

```bash
python3 -B ${CLAUDE_SKILL_DIR}/scripts/sweep_worktrees.py remove <path>... --base <base-branch>
```

It checks each path again, never forces, deletes a fully merged branch with `-d`, prunes, and reports what it removed and what it refused, with why; report both.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | yes | - | - | yes |
| 2. Create PR | - | yes | - (once it is open) | - |
| 3. Keep as-is | - | - | yes | - |
| Discard (explicit request only) | - | - | - | yes (force) |

After Option 1, and whenever asked: Step 7 sweeps the repository's other merged, clean worktrees, on your human partner's choice.

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Tests passed earlier this session" | A green run only proves the tree it ran on: reuse it only on this same candidate (shared rules: Evidence), else run the suite on the tree you are about to integrate. |
| "They obviously want it merged" | Integration is your human partner's decision. Present the menu and wait. |
| "They seem done with this feature — I'll offer to discard it" | The menu is complete as written. Discard happens only when your human partner asks for it in so many words. |
| "'Yeah, get rid of it' counts as confirmation" | Only the typed word `discard` authorizes deletion. |
| "PR feedback may come, so the worktree stays" | The branch keeps the commits, and `git worktree add <path> <branch>` brings them back. Remove it now. |
| "This other worktree looks stale — I'll clean it too" | Step 6 cleans up only this branch's worktree, and only under `.worktrees/` or `worktrees/`. Any other goes through Step 7's sweep: offered only when merged and clean, removed only on your human partner's choice. Unmerged, it goes through `seams:clean-worktrees`: by whoever is done with it, or on a request to clean up. |
| "Removal refused — `--force` is just finishing the cleanup" | The refusal means files exist only in that worktree. `--force` destroys them permanently. Show your human partner and ask. |
| "The merged-result failure is probably flaky" | A failing merged result stops everything. Branch and worktree stay put while you investigate. |
| "The base branch is obviously main" | Confirm the fork point or ask. Merging into the wrong base is expensive to undo. |
| "The push was rejected — force-push will fix it" | A rejected push means the remote moved. Investigate; force-push only on your human partner's explicit request. |

Adapted from Superpowers' `finishing-a-development-branch` skill (github.com/obra/superpowers, version 6.3.0), MIT License, Copyright (c) 2025 Jesse Vincent; the full notice is in this plugin's `THIRD_PARTY_NOTICES.md`.
