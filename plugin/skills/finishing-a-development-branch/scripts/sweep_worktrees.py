#!/usr/bin/env python3
"""The repository's worktrees nobody needs any more, so they stop filling the disk: merged ones, and finished ones.

    sweep_worktrees.py list [--repo DIR] [--base BRANCH]          JSON: {"base", "candidates": [{path, branch, reason, size_kb}]}
    sweep_worktrees.py remove PATH... [--repo DIR] [--base BRANCH]  JSON: {"removed": [...], "refused": {path: why}}
    sweep_worktrees.py done PATH... [--repo DIR]                  JSON: {"removed": [{path, branch, commit}], "refused": {path: why}}
    sweep_worktrees.py unused [DIR...] [--repo DIR]               JSON: {"unused": [{path, branch, size_kb}], "kept": [{path, branch, why}],
                                                                         "copies": [{path, size_kb}]}

`list` and `remove` are the sweep of merged work. A candidate is clean and merged.

Merged: its HEAD is a commit of the base branch, local or on origin, and work was committed in it (a worktree just made
sits at the base's tip too), or its branch's pull request was merged on GitHub at this very HEAD (a squash merge). The
main worktree, the current one, a locked one and one missing on disk never are. `remove` checks each path again, runs
`git worktree remove` without force and deletes the branch with -d (which refuses one not fully merged); it prunes
nothing else.

Clean: nothing uncommitted or untracked, no file git was told to overlook, no rebase, merge or the like under way, and
every ignored file throwaway, since `git worktree remove` deletes ignored files. What can't be read, and an answer git
did not give in full, count against it. Throwaway is:
- a *.log, *.pyc or .DS_Store file;
- a folder only tools make (node_modules, a venv, caches), unread;
- a folder whose name a person uses too (build, dist, target, coverage, test-results, playwright-report), unread, where
  the ignore rule names that folder itself;
- any other folder that holds nothing but these, and, beside its *.log files, a log rotator's own record:
  .<40 hex digits>-audit.json, as winston-daily-rotate-file 5.0.0 names it (daily-rotate-file.js, `audit_file`) and
  file-stream-rotator 0.6.1 writes it (FileStreamRotator.js, `writeAuditLog`): a JSON object of `keep`, `auditLog` (a path
  ending in its own name), `files` (each a `date`, a `name` and a `hash`) and `hashType`, and nothing else.
A committed .DS_Store that the Mac changed or deleted doesn't count as a change. Git would still refuse, so just before
the removal exactly those files are put back as committed (`git checkout -- <them>`), never forced. A staged or
untracked one does count.

`done` (seams:clean-worktrees) removes a worktree whose user is finished with it, merged or not, and leaves its branch,
which holds the commits. It refuses, with the reason: the main or current worktree, a locked one, one not clean (as
above), one at a commit no branch, tag or remote ref contains, one in use (a process works in it or names it on its
command line, this script's own callers apart; without lsof or ps use can't be checked, so it refuses), and one that a
link in another folder leads into, such as a shared node_modules. The folders searched for links are the repository's
other worktrees and its copies, a build's own folders (node_modules) for their packages only. Each removal is also said
on stderr as it happens, so a run cut short still told what went. Where git stops halfway (the Mac writes a .DS_Store
into a folder being deleted: "Directory not empty"), it has already dropped the worktree from its list: the folder left
is reported with its size, never deleted here.

What `done` can't see: an agent that works in a worktree by absolute paths, which runs no process there between its
commands; another user's processes, where lsof hides them; a link inside a folder it may not read; a commit made on a
detached HEAD that was then left for a branch. Whoever calls it knows the worktree is theirs.

`unused` removes nothing: it shows what `done` would take and what holds the rest, and the copies: folders git doesn't
list as worktrees that hold at least three quarters of the repository's top-level names, found beside the worktrees,
in the temp directory and in each DIR. This script never deletes a copy.

Exit 0 with the JSON; exit 1 when the repository can't be read.
Standard library only; it writes no bytecode.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

REGENERABLE = {"node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
               "dist", "build", ".next", ".nuxt", ".turbo", ".parcel-cache", ".cache", "coverage", "target", ".gradle",
               ".expo", "test-results", "playwright-report"}
# Names a person gives a folder too: they count only where the ignore rule names them (ruled_by_name).
AMBIGUOUS = {"dist", "build", "coverage", "target", "test-results", "playwright-report"}


def git(repo, *args, check=True, stdin=None):
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], capture_output=True,
                         input=None if stdin is None else stdin.encode("utf-8", "surrogateescape"))
    # Decoded here: text mode would turn a carriage return in a file's name into a line feed.
    out.stdout, out.stderr = (b.decode("utf-8", "surrogateescape") for b in (out.stdout, out.stderr))
    if check and out.returncode != 0:
        print(f"git {' '.join(args)}: {out.stderr.strip()}", file=sys.stderr)
        raise SystemExit(1)
    return out


def worktrees(repo):
    """Every worktree from `git worktree list --porcelain -z`, the main one first."""
    entries, cur = [], {}
    for field in git(repo, "worktree", "list", "--porcelain", "-z").stdout.split("\0"):
        if not field:
            if cur:
                entries.append(cur)
            cur = {}
            continue
        key, _, value = field.partition(" ")
        cur[key] = value or True
    return entries


def branch_of(entry):
    return str(entry.get("branch", "")).removeprefix("refs/heads/")


def default_base(repo):
    head = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False).stdout.strip()
    if head:
        return head.split("/", 1)[1]
    for name in ("main", "master", "develop"):
        if git(repo, "rev-parse", "--verify", "--quiet", name, check=False).returncode == 0:
            return name
    return "main"


def pr_merged_at(repo, branch, head):
    """Whether a pull request from this branch was merged with this exact HEAD (a reused name or later work is not)."""
    try:
        out = subprocess.run(["gh", "pr", "list", "--head", branch, "--state", "merged", "--json", "headRefOid",
                              "--limit", "20"], cwd=str(repo), capture_output=True, text=True, timeout=30)
        return out.returncode == 0 and any(p.get("headRefOid") == head for p in json.loads(out.stdout or "[]"))
    except (OSError, subprocess.TimeoutExpired, ValueError, AttributeError):
        return False


def changes(path):
    """[(git's two-letter code, file)] from `git status`, ignored files included, or a text saying why it failed."""
    out = git(path, "status", "--porcelain", "-z", "--ignored", "--untracked-files=normal", check=False)
    if out.returncode != 0 or out.stderr:      # a folder it can't read is only a warning, and missing from the answer
        return "git status failed or warned: " + out.stderr.strip()
    found, fields = [], iter(out.stdout.split("\0"))
    for field in filter(None, fields):
        found.append((field[:2], field[3:]))
        if "R" in field[:2] or "C" in field[:2]:               # a rename or copy names its source next
            next(fields, None)
    return found


def by_the_mac(code, name):
    """A committed .DS_Store changed or deleted in the folder only, never staged."""
    return code in (" M", " D") and os.path.basename(name) == ".DS_Store"


def throwaway(full, names):
    """Whether this one entry is throwaway: a file by what it is, a folder, or a link in its place, by `names`."""
    name, link = os.path.basename(full), os.path.islink(full)
    if os.path.isdir(full) and not link:
        return name in names
    return name == ".DS_Store" or name.endswith((".pyc", ".log")) or (link and name in names)


def ruled_by_name(path, name):
    """Whether the rule that ignores this entry ends in its own name: `target/` does; `private/*` and
    `!target/`, which takes it back in, do not."""
    out = git(path, "check-ignore", "-v", "-z", "--stdin", check=False, stdin=f"./{name}\0")
    fields = out.stdout.split("\0")            # the rule's file, its line, the rule, the path, and nothing after
    return out.returncode == 0 and len(fields) == 5 and not fields[4] and not fields[2].startswith("!") \
        and os.path.basename(fields[2].rstrip("/")) == os.path.basename(name)


def rotator_record(folder, file, files):
    """Whether the file is a log rotator's own record of the logs beside it (see the top of this file)."""
    if not re.fullmatch(r"\.[0-9a-f]{40}-audit\.json", file) or not any(f.endswith(".log") for f in files):
        return False
    try:
        with open(os.path.join(folder, file), encoding="utf-8") as f:
            record = json.load(f, object_pairs_hook=lambda pairs: dict(pairs) if len(dict(pairs)) == len(pairs) else None)
    except (OSError, ValueError, RecursionError):
        return False
    shaped = lambda value, *keys: isinstance(value, dict) and set(value) == set(keys)
    return shaped(record, "keep", "auditLog", "files", "hashType") and shaped(record["keep"], "days", "amount") \
        and isinstance(record["files"], list) and all(shaped(f, "date", "name", "hash") for f in record["files"]) \
        and isinstance(record["auditLog"], str) and os.path.basename(record["auditLog"]) == file


def irreplaceable(path, name):
    """The first thing an ignored entry holds that no build or test run writes anew, or None."""
    full = os.path.join(path, name.rstrip("/"))
    sure, unread = REGENERABLE - AMBIGUOUS, []
    if throwaway(full, sure) or (throwaway(full, AMBIGUOUS) and ruled_by_name(path, name.rstrip("/"))):
        return None
    if not os.path.isdir(full) or os.path.islink(full):
        return name
    for folder, folders, files in os.walk(full, onerror=unread.append):
        folders[:] = [f for f in folders if f not in sure]
        links = [f for f in folders if os.path.islink(os.path.join(folder, f))]      # os.walk never enters them
        for file in files + links:
            if not throwaway(os.path.join(folder, file), sure) and not rotator_record(folder, file, files):
                return os.path.relpath(os.path.join(folder, file), path)
    return name if unread else None


def unclean(path):
    """Why the worktree is not clean, or None."""
    found = changes(path)
    if isinstance(found, str):
        return found
    work = [name for code, name in found if code != "!!" and not by_the_mac(code, name)]
    if work:
        return f"not clean: uncommitted or untracked files ({', '.join(work[:5])})"
    kept = list(filter(None, (irreplaceable(path, name) for code, name in found if code == "!!")))
    return f"not clean: ignored files would be deleted ({', '.join(kept[:5])})" if kept else None


def remove(repo, path):
    """Remove the worktree without force; why it is not gone, or None."""
    found = changes(path)
    back = [] if isinstance(found, str) else [name for code, name in found if by_the_mac(code, name)]
    if back:
        git(path, "-c", "core.hooksPath=/dev/null", "--literal-pathspecs", "checkout", "--", *back, check=False)
    out = git(repo, "worktree", "remove", path, check=False)
    if out.returncode == 0:
        return None
    if any(e["worktree"] == path for e in worktrees(repo)):
        return out.stderr.strip()
    return (f"partly removed: git lists it no more, but the folder {path} is left ({size_kb(path)} KB), not deleted "
            f"here: {out.stderr.strip()}")


def committed_in(path):
    """Whether work was committed in this worktree: at the base's tip, a fast-forward merge reads like a worktree
    just made, and only its own HEAD reflog tells them apart."""
    out = git(path, "reflog", "--format=%gs", "-n", "50", "HEAD", check=False)
    return out.returncode == 0 and any(line.startswith("commit") for line in out.stdout.splitlines())


def held(entry, protected):
    """Why the worktree stays whatever its branch, or None."""
    path = entry["worktree"]
    if os.path.realpath(path) in protected:
        return "the main or current worktree"
    if entry.get("locked"):
        return "locked"
    if entry.get("prunable") or not os.path.isdir(path):
        return "missing on disk (`git worktree prune` clears it)"
    return unclean(path) or unfinished(path)


def judge(repo, entry, base, protected):
    """(reason, None) when the worktree may be removed, else (None, why not)."""
    path = entry["worktree"]
    why = held(entry, protected)
    if why:
        return None, why
    head = str(entry.get("HEAD", ""))
    for ref in (base, f"origin/{base}"):
        tip = git(repo, "rev-parse", "--verify", "--quiet", ref, check=False).stdout.strip()
        if tip and git(repo, "merge-base", "--is-ancestor", head, ref, check=False).returncode == 0 \
                and (head != tip or committed_in(path)):
            return "merged", None
    branch = branch_of(entry)
    if branch and pr_merged_at(repo, branch, head):
        return "pull request merged", None
    return None, "not merged (or nothing committed in it yet)"


def inside(path, folder):
    """Whether `path` is `folder` or in it, however they are cased: on macOS case doesn't count, and elsewhere a match
    too many only refuses a removal."""
    path, folder = path.casefold(), folder.casefold()
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def processes():
    """({pid: working directory}, {pid: command line}), the command lines of this script and its callers left out (they
    name the worktree they ask about), or a text saying what could not be read."""
    env = {**os.environ, "LC_ALL": "en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8"}   # or paths come escaped
    read, me = {}, os.getpid()
    for tool, args in (("lsof", ["-w", "-a", "-d", "cwd", "-Fpn"]), ("ps", ["-axww", "-o", "pid=,ppid=,command="])):
        try:
            read[tool] = subprocess.run([tool, *args], capture_output=True, timeout=60, env=env
                                        ).stdout.decode(errors="replace").splitlines()
        except (OSError, subprocess.TimeoutExpired):
            return f"{tool} could not run"
    folders, pid = {}, 0
    for line in read["lsof"]:
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n"):
            folders[pid] = line[1:]
    parents, commands = {}, {}
    for line in read["ps"]:
        found = re.match(r"\s*(\d+)\s+(\d+)\s(.*)", line)
        if found:
            parents[int(found[1])], commands[int(found[1])] = int(found[2]), found[3]
    for tool, seen in (("lsof", folders), ("ps", commands)):
        if me not in seen:                     # it does not even show this process: its silence proves nothing
            return f"{tool} gave no usable answer"
    while me in commands:
        del commands[me]
        me = parents[me]
    return folders, commands


def in_use(path, running):
    """Which process holds the worktree, or None."""
    if isinstance(running, str):
        return f"its use could not be checked: {running}"
    folders, commands = running
    real = os.path.realpath(path)
    for pid, folder in folders.items():
        if inside(folder, real):
            return f"in use: process {pid} works in it"
    names = "|".join(re.escape(name) for name in {path, real, re.sub("^/private/", "/", real)})     # macOS: /tmp, /var
    for pid, command in commands.items():
        named = names
        if folders.get(pid, "").startswith("/"):
            named += r"|(?<![\w/-])(?:\./)?" + re.escape(os.path.relpath(real, folders[pid]))
        # Whole names only: never a neighbour whose name starts the same.
        if re.search(f"(?:{named})" + r"(?![\w-]|\.\w)", command, re.I):
            return f"in use: the command line of process {pid} names it"
    return None


def copies(repo, entries, folders):
    """The copies of the repository beside its worktrees, in the temp directory and in `folders`."""
    names = set(git(repo, "ls-tree", "--name-only", "-z", "HEAD", check=False).stdout.split("\0")) - {""}
    known = {os.path.realpath(e["worktree"]) for e in entries}
    found = set()
    for folder in {os.path.dirname(path) for path in known} | {os.path.realpath(f) for f in (tempfile.gettempdir(), *folders)}:
        try:
            paths = [item.path for item in os.scandir(folder) if item.is_dir(follow_symlinks=False)]
        except OSError:
            continue
        for path in paths:
            if path not in known:
                try:
                    shared = names & set(os.listdir(path))
                except OSError:
                    continue
                if len(shared) > 1 and len(shared) >= len(names) * 3 / 4:
                    found.add(path)
    return sorted(found)


def links_out(folders):
    """(link, the paths it leads to) for every symlink in one of `folders` that leads into another of them: where it
    points itself, and where it ends, which differ when it points at another link. One folder can sit inside another
    (.worktrees/ in the main checkout): a path belongs to the innermost."""
    roots, found = {os.path.realpath(f) for f in folders}, []

    def home(path):
        # Of two named alike but for their case, the one named exactly.
        return max((r for r in roots if inside(path, r)), key=lambda r: (len(r), path.startswith(r)), default=None)

    for root in roots:
        todo = [(root, True)]                  # a folder, and whether to read below its own entries
        while todo:
            folder, below = todo.pop()
            try:
                items = list(os.scandir(folder))
            except OSError:
                continue
            for item in items:
                if item.is_symlink():
                    try:
                        first = os.path.join(folder, os.readlink(item.path))
                    except OSError:            # gone since it was listed
                        continue
                    ends = {os.path.join(os.path.realpath(os.path.dirname(first)), os.path.basename(first)),
                            os.path.realpath(item.path)}
                    ends = {end for end in ends if home(end) not in (None, root)}
                    if ends:
                        found.append((item.path, ends))
                elif item.is_dir(follow_symlinks=False) and item.name != ".git" and item.path not in roots \
                        and (below or item.name.startswith("@")):        # node_modules/@scope/package
                    todo.append((item.path, below and item.name not in REGENERABLE))
    return found


def unfinished(path):
    """What `git status` leaves out of a clean answer: an edit it was told to overlook, a git operation under way."""
    listed = git(path, "ls-files", "-v", "-z", check=False)
    where = git(path, "rev-parse", "--absolute-git-dir", check=False)
    if listed.returncode != 0 or where.returncode != 0:
        return "not clean as far as is known: its files could not be checked: " + (listed.stderr + where.stderr).strip()
    hidden = [line[2:] for line in listed.stdout.split("\0") if line and (line[0] == "S" or line[0].islower())
              and os.path.lexists(os.path.join(path, line[2:]))]
    if hidden:
        return f"not clean: files git was told to overlook, maybe edited ({', '.join(hidden[:5])})"
    for name in ("rebase-merge", "rebase-apply", "sequencer", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_LOG"):
        if os.path.lexists(os.path.join(where.stdout.strip(), name)):
            return f"in the middle of a git operation ({name})"
    return None


def why_not_done(repo, entry, protected, running, links):
    """Why whoever is done with the worktree can't remove it, or None."""
    path, head = entry["worktree"], str(entry.get("HEAD", ""))
    why = held(entry, protected)
    if why:
        return why
    if not git(repo, "for-each-ref", "--count=1", "--contains", head, "refs/heads", "refs/tags", "refs/remotes",
               check=False).stdout:
        return f"its commit {head} is on no branch, tag or remote (`git branch <name> {head}` keeps it)"
    real = os.path.realpath(path)
    for link, ends in links:
        if os.path.islink(link) and any(inside(end, real) for end in ends):
            return f"other folders link to its files: {link}"
    return in_use(path, running)


def size_kb(path):
    out = subprocess.run(["du", "-sk", path], capture_output=True, text=True)
    return int(out.stdout.split()[0]) if out.stdout else 0     # with a folder it can't read, du totals the rest


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("action", choices=("list", "remove", "done", "unused"))
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base")
    args = parser.parse_args()
    repo = git(args.repo, "rev-parse", "--show-toplevel").stdout.strip()
    base = args.base or default_base(repo)
    entries = worktrees(repo)
    repo = entries[0]["worktree"]              # the main one: never a worktree being removed
    here = git(os.getcwd(), "rev-parse", "--show-toplevel", check=False).stdout.strip()
    protected = {os.path.realpath(entries[0]["worktree"])} | ({os.path.realpath(here)} if here else set())
    if args.action == "list":
        candidates = []
        for entry in entries[1:]:
            reason, _ = judge(repo, entry, base, protected)
            if reason:
                candidates.append({"path": entry["worktree"], "branch": branch_of(entry), "reason": reason,
                                   "size_kb": size_kb(entry["worktree"])})
        print(json.dumps({"base": base, "candidates": candidates}, indent=1))
        return
    if args.action in ("done", "unused"):
        plain = copies(repo, entries, args.paths if args.action == "unused" else ())
        links = links_out([e["worktree"] for e in entries] + plain)
    if args.action == "unused":
        unused, kept, running = [], [], processes()
        for entry in entries[1:]:
            why = why_not_done(repo, entry, protected, running, links)
            row = {"path": entry["worktree"], "branch": branch_of(entry)}
            if why:
                kept.append({**row, "why": why})
            else:
                unused.append({**row, "size_kb": size_kb(entry["worktree"])})
        print(json.dumps({"unused": unused, "kept": kept,
                          "copies": [{"path": path, "size_kb": size_kb(path)} for path in plain]}, indent=1))
        return
    removed, refused = [], {}
    for path in dict.fromkeys(args.paths):
        by_path = {os.path.realpath(e["worktree"]): e for e in worktrees(repo)}      # as it is now: HEAD may have moved
        entry = by_path.get(os.path.realpath(path))
        if entry is None:
            refused[path] = "not a worktree of this repository"
            continue
        if args.action == "done":
            reason, why = "done", why_not_done(repo, entry, protected, processes(), links)
        else:
            reason, why = judge(repo, entry, base, protected)
        if why:
            refused[path] = why
            continue
        why = remove(repo, entry["worktree"])
        if why:
            refused[path] = why
            continue
        if args.action == "done":
            print(f"removed {path}", file=sys.stderr, flush=True)
        if reason == "merged" and branch_of(entry):
            git(repo, "branch", "-d", branch_of(entry), check=False)
        removed.append(path if args.action == "remove" else
                       {"path": path, "branch": branch_of(entry), "commit": entry["HEAD"]})
    print(json.dumps({"removed": removed, "refused": refused}, indent=1))


if __name__ == "__main__":
    main()
