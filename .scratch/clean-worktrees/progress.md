# Progress: whoever is done with a worktree removes it

Status: done
Stage: built
Next: The user's: integrate branch clean-worktrees (from c782360) into main, then release 5.8.0. Rollback: revert the branch's commits.
Updated: 2027-01-02

## Decisions

1. Design given by the user's brief of 2027-01-02, relayed by the session's lead: a skill that has every agent done with a worktree delete it. Its points are under Auto-answered.
2. Mine (build): `using-git-worktrees` is not edited. It is a byte-identical Superpowers copy, which this repository never edits (THIRD_PARTY_NOTICES.md, test_plugin.sh); the shared rules' Worktrees section, which holds over it, and routing.md's line that sends work to it carry "making one means owing its removal".
3. Mine (build): the listing's bound goes from 2,750 to 2,870 characters for the new skill, as it did for distill; it stood at 2,729.
4. Mine (build): `done` keeps a merged branch too, as the brief says the branch stays; the sweep (`remove`) still deletes one with `-d`.
5. Mine (build): the processes named are only by id, never their command lines, which can hold secrets.
6. Review fixes (standards, spec, correctness and data loss): a link from the main checkout into a worktree inside it, and one under a package scope, hold the worktree; so do a relative path on a command line, an edit git was told to overlook and an operation under way; HEAD is read again before each removal; a removal git could not finish says so; each removal is said as it happens; copied checkouts and clones count as copies; finishing and clean-worktrees name each other, and a host's or a kept worktree stays.
7. Left from the review, with the reason: `*.log` still counts as a build's own, as in the sweep, and the skill says to copy a needed one out first; a commit made on a detached HEAD that was then left for a branch is not looked for, since a failed integration leaves one each time; another user's processes are as visible as lsof makes them; the script's shape (one main for four actions) is as it was.
8. The lead's rulings on the open question (2027-01-02, session message): an ignored folder is throwaway when every file in it is by the rule for single files, never by the name `logs`; `test-results`, `playwright-report` and `coverage` are by name. A committed `.DS_Store` the Mac changed doesn't hold a worktree: exactly those files are put back before the removal, never forced. A folder left when git stops halfway is reported with its size, never deleted.
9. Mine: the sweep's `list` and `remove` share that rule of clean, so there is one; a staged or an untracked `.DS_Store` still holds a worktree, since putting back as committed can't answer those; the put-back runs no git hook.
10. The lead's rulings (2027-01-02, session message): a log rotator's own record beside its logs is throwaway, known by its name and its content, and any other JSON holds the folder. A build folder's name counts only where the ignore rule names it, since `private/*` beside a committed file makes git list `private/target/` by itself.
11. After the security review (2027-01-02): every place that decides "throwaway" fails closed, each with a test: a rule that takes a folder back in, an incomplete or failed answer from `check-ignore`, `status`, `ls-files` or `rev-parse`, a folder git can't read, a plain file with a build folder's name, and a rotator's record with anything of its own in it.

## Auto-answered

- What triggers the skill? An agent or session done with a worktree it made or was given (handed over, pushed, merged, failed and reported, or a comparison ended), or the user asking to clean up worktrees or the disk; the brief's recommended answer.
- Does it ask before removing? No, in the same turn and also when unmerged: the branch keeps the commits and `git worktree add <path> <branch>` brings it back; a detached HEAD needs a ref that contains it, else it gets a branch first.
- What is never removed? The main or current worktree; a locked one; uncommitted or untracked files; ignored files a build doesn't regenerate; a commit no ref contains; one in use; one other folders link into. Never `--force`; a refusal is reported, not worked around, and passed to no other agent: each of these would lose work or break another's.
- A new script or the existing one? The existing one, with `done` and `unused`; `list` and `remove` keep their behaviour. Standard library, Python 3.9, macOS and Linux; without lsof or ps it refuses rather than guesses.
- Plain copies of the repository? Reported with their size, never deleted, since git can't say what in them exists nowhere else; a comparison uses `git worktree add --detach`.
- Where is it wired in? The shared rules, routing.md, finishing-a-development-branch (Option 2), parallel.md (a failed ticket) and the subagent-start brief (using-git-worktrees: decision 2).
- Names of projects, people or incidents in the plugin, docs, tests or changelog? None: the repository is project-agnostic.
- Where is it built, and which seam is tested? A worktree from main on branch clean-worktrees; the script's command line on real temporary repositories, and the texts' pins where the repository already keeps them.
- Release? Version 5.8.0 and its changelog entry are in the commit; merging, pushing, tagging and installing are the user's.

## Open questions

- None.

## Facts

- 2027-01-02: on a real repository with 45 worktrees `unused` took 19 s, and every one it kept was held by uncommitted, untracked or ignored files.
