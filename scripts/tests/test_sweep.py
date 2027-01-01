"""The worktree sweep (worktree-sweep decisions 1, 2 and 4), through sweep_worktrees.py's command line, against
temporary repositories: `list` offers only worktrees that are clean and whose work is in the base branch (or whose
pull request is merged, for a squash merge), never the main worktree or a locked one; `remove` takes only paths that
still qualify, without force, and deletes a fully merged branch with -d. And `done` and `unused` (DoneTest)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
SWEEP = REPO / "plugin" / "skills" / "finishing-a-development-branch" / "scripts" / "sweep_worktrees.py"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e"}


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


class Repository(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        self.main = self.tmp / "repo"
        self.main.mkdir()
        git(self.main, "init", "-q", "-b", "main")
        (self.main / "a.txt").write_text("a\n")
        git(self.main, "add", "a.txt")
        git(self.main, "commit", "-qm", "base")
        self.bin = self.tmp / "bin"
        self.bin.mkdir()

    def worktree(self, name, commit=True, merge=False):
        path = self.tmp / name
        git(self.main, "worktree", "add", "-q", "-b", name, str(path), "main")
        if commit:
            (path / f"{name}.txt").write_text(name + "\n")
            git(path, "add", f"{name}.txt")
            git(path, "commit", "-qm", name)
        if merge:
            git(self.main, "merge", "-q", "--no-edit", name)
        return path

    def sweep(self, *args, gh=None, cwd=None, tools=None):   # tools: a directory to be the whole PATH
        env = {**os.environ, **GIT_ENV, "TMPDIR": str(self.tmp),
               "PATH": str(tools or f"{self.bin}{os.pathsep}{os.environ['PATH']}")}
        if gh is not None:                     # a stand-in for the gh CLI: prints what a merged-PR query returns
            (self.bin / "gh").write_text(f"#!/bin/sh\necho '{gh}'\n")
            (self.bin / "gh").chmod(0o755)
        else:
            (self.bin / "gh").write_text("#!/bin/sh\nexit 1\n")
            (self.bin / "gh").chmod(0o755)
        out = subprocess.run([sys.executable, "-B", str(SWEEP), *args, "--repo", str(self.main), "--base", "main"],
                             capture_output=True, text=True, env=env, cwd=cwd)
        return out


class SweepTest(Repository):

    def listed(self, **kw):
        out = self.sweep("list", **kw)
        self.assertEqual(out.returncode, 0, out.stderr)
        return {Path(c["path"]).name: c for c in json.loads(out.stdout)["candidates"]}

    def test_a_merged_clean_worktree_is_offered_and_the_main_one_never(self):
        self.worktree("done", merge=True)
        listed = self.listed()
        self.assertEqual(set(listed), {"done"})
        self.assertEqual(listed["done"]["reason"], "merged")
        self.assertEqual(listed["done"]["branch"], "done")

    def test_unmerged_dirty_and_locked_worktrees_are_never_offered(self):
        self.worktree("open")                                  # a commit not in main
        dirty = self.worktree("dirty", merge=True)
        (dirty / "scratch.txt").write_text("x\n")              # untracked work
        locked = self.worktree("locked", merge=True)
        git(self.main, "worktree", "lock", str(locked))
        self.assertEqual(self.listed(), {})

    def test_a_squash_merged_branch_is_offered_when_its_pull_request_is_merged(self):
        self.worktree("squashed")                              # its commit never reached main
        self.assertEqual(self.listed(gh="[]"), {})
        head = git(self.tmp / "squashed", "rev-parse", "HEAD")
        self.assertEqual(self.listed(gh=f'[{{"headRefOid":"{head}"}}]')["squashed"]["reason"], "pull request merged")

    def test_a_merged_pull_request_at_another_commit_does_not_count(self):
        # A reused branch name, or work after the merge: the merged PR's head is not this HEAD.
        self.worktree("reused")
        self.assertEqual(self.listed(gh='[{"headRefOid":"0000000000000000000000000000000000000000"}]'), {})

    def test_ignored_files_block_removal_unless_they_are_regenerable(self):
        (self.main / ".gitignore").write_text(".env\nnode_modules/\n")
        git(self.main, "add", ".gitignore")
        git(self.main, "commit", "-qm", "ignore")
        keep = self.worktree("secrets", merge=True)
        (keep / ".env").write_text("TOKEN=x\n")
        deps = self.worktree("deps", merge=True)
        (deps / "node_modules").mkdir()
        (deps / "node_modules" / "x.js").write_text("x\n")
        self.assertEqual(set(self.listed()), {"deps"})
        out = json.loads(self.sweep("remove", str(keep)).stdout)
        self.assertIn(".env", out["refused"][str(keep)])
        self.assertTrue((keep / ".env").exists())

    def test_a_fresh_worktree_at_the_base_tip_is_not_offered(self):
        self.worktree("fresh", commit=False)                   # just made, nothing done in it yet
        self.assertEqual(self.listed(), {})

    def test_work_merged_only_on_origin_is_offered(self):
        origin = self.tmp / "origin.git"
        git(self.tmp, "clone", "-q", "--bare", str(self.main), str(origin))
        git(self.main, "remote", "add", "origin", str(origin))
        path = self.worktree("remote-merged")
        git(path, "push", "-q", "origin", "remote-merged:main")
        git(self.main, "fetch", "-q", "origin")
        self.assertEqual(self.listed()["remote-merged"]["reason"], "merged")

    def test_the_current_worktree_is_never_offered_even_from_a_subfolder(self):
        path = self.worktree("here", merge=True)
        (path / "sub").mkdir()
        out = self.sweep("list", cwd=path / "sub")
        self.assertEqual(json.loads(out.stdout)["candidates"], [])

    def test_remove_takes_an_approved_merged_worktree_and_its_branch(self):
        path = self.worktree("done", merge=True)
        out = self.sweep("remove", str(path))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertFalse(path.exists())
        self.assertNotIn("done", git(self.main, "branch", "--list", "done"))
        self.assertEqual(json.loads(out.stdout)["removed"], [str(path)])

    def test_remove_refuses_a_path_that_no_longer_qualifies(self):
        path = self.worktree("done", merge=True)
        (path / "late.txt").write_text("work after the list\n")
        out = self.sweep("remove", str(path))
        self.assertTrue(path.exists())
        self.assertEqual(json.loads(out.stdout)["removed"], [])
        self.assertIn("not clean", json.loads(out.stdout)["refused"][str(path)])

    def test_remove_goes_on_when_the_repository_was_named_by_the_worktree_it_removed(self):
        path, other = self.worktree("done", merge=True), self.worktree("other", merge=True)
        out = subprocess.run([sys.executable, "-B", str(SWEEP), "remove", str(path), str(other), "--repo", str(path),
                              "--base", "main"], capture_output=True, text=True, env={**os.environ, **GIT_ENV})
        self.assertEqual(json.loads(out.stdout), {"removed": [str(path), str(other)], "refused": {}})
        self.assertEqual(git(self.main, "branch", "--list", "done", "other"), "")

    def test_an_edit_git_was_told_to_overlook_is_not_offered_and_not_removed(self):
        path = self.worktree("overlooked", merge=True)
        git(path, "update-index", "--assume-unchanged", "a.txt")
        (path / "a.txt").write_text("local settings\n")
        self.assertEqual(self.listed(), {})
        out = json.loads(self.sweep("remove", str(path)).stdout)
        self.assertIn("a.txt", out["refused"][str(path)])
        self.assertEqual((path / "a.txt").read_text(), "local settings\n")

    def test_remove_never_touches_the_main_worktree(self):
        out = self.sweep("remove", str(self.main))
        self.assertTrue((self.main / "a.txt").exists())
        self.assertIn(str(self.main), json.loads(out.stdout)["refused"])


class DoneTest(Repository):
    """`done` (clean-worktrees): the worktree of whoever is done with it goes, merged or not, and its branch stays;
    `unused` shows, for the whole repository, what `done` would take and what holds the rest."""

    def done(self, *paths, **kw):
        out = self.sweep("done", *map(str, paths), **kw)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def refused(self, path, *words, **kw):
        out = self.done(path, **kw)
        self.assertEqual(out["removed"], [])
        self.assertTrue(Path(path).exists())
        for word in words:
            self.assertIn(word, out["refused"][str(path)])

    def unused(self, *folders):
        out = self.sweep("unused", *map(str, folders))
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def process(self, *args, cwd=None):
        proc = subprocess.Popen([sys.executable, "-c", "import time; print(1, flush=True); time.sleep(60)", *args],
                                cwd=cwd or self.tmp, stdout=subprocess.PIPE)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        proc.stdout.readline()                                 # it runs, its working directory set
        return proc

    def copy(self, name):
        """A plain copy of the repository's files, which git doesn't know."""
        for file in ("b.txt", "c.txt"):
            if not (self.main / file).exists():
                (self.main / file).write_text("x\n")
                git(self.main, "add", file)
                git(self.main, "commit", "-qm", file)
        copy = self.tmp / name
        copy.mkdir(parents=True)
        for file in ("a.txt", "b.txt", "c.txt"):
            (copy / file).write_text("x\n")
        return copy

    def ignore(self, *names):
        (self.main / ".git" / "info" / "exclude").write_text("\n".join(names) + "\n")

    def test_a_clean_unmerged_worktree_goes_and_its_branch_brings_it_back(self):
        path = self.worktree("open")
        head = git(path, "rev-parse", "HEAD")
        self.assertEqual(self.done(path), {"removed": [{"path": str(path), "branch": "open", "commit": head}],
                                           "refused": {}})
        self.assertFalse(path.exists())
        self.assertEqual(git(self.main, "rev-parse", "open"), head)
        git(self.main, "worktree", "add", "-q", str(path), "open")
        self.assertEqual((path / "open.txt").read_text(), "open\n")

    def test_a_merged_worktree_goes_and_its_branch_stays_too(self):
        path = self.worktree("landed", merge=True)
        self.done(path)
        self.assertFalse(path.exists())
        self.assertIn("landed", git(self.main, "branch", "--list", "landed"))

    def test_a_path_with_spaces(self):
        path = self.tmp / "my work tree"
        git(self.main, "worktree", "add", "-q", "-b", "spaced", str(path), "main")
        proc = self.process(cwd=path)
        self.refused(path, "in use", str(proc.pid))
        proc.kill()
        proc.wait()
        self.assertEqual(self.done(path)["refused"], {})
        self.assertFalse(path.exists())

    def test_the_main_and_the_current_worktree_stay(self):
        self.refused(self.main, "main or current")
        here = self.worktree("here")
        self.refused(here, "main or current", cwd=here)

    def test_a_locked_worktree_stays(self):
        path = self.worktree("locked")
        git(self.main, "worktree", "lock", str(path))
        self.refused(path, "locked")

    def test_uncommitted_and_untracked_files_stay_and_are_named(self):
        changed, added = self.worktree("changed"), self.worktree("added")
        (changed / "changed.txt").write_text("more\n")
        (added / "notes.md").write_text("x\n")
        self.refused(changed, "not clean", "changed.txt")
        self.refused(added, "not clean", "notes.md")

    def test_ignored_files_a_build_does_not_regenerate_stay(self):
        self.ignore(".env", "*.sqlite", "node_modules/")
        secret, database, deps = self.worktree("secret"), self.worktree("database"), self.worktree("deps")
        (secret / ".env").write_text("TOKEN=x\n")
        (database / "local.sqlite").write_text("x\n")
        (deps / "node_modules").mkdir()
        (deps / "node_modules" / "x.js").write_text("x\n")
        self.refused(secret, ".env")
        self.refused(database, "local.sqlite")
        self.assertEqual(self.done(deps)["refused"], {})

    def test_an_ignored_folder_goes_when_every_file_in_it_is_throwaway_whatever_its_name(self):
        self.ignore("logs/", "odd.log/", "test-results/", "playwright-report/")
        plain, mixed, disguised, tests = (self.worktree(n) for n in ("plain", "mixed", "disguised", "tests"))
        for path in (plain, mixed):
            (path / "logs" / "night" / "__pycache__").mkdir(parents=True)
            (path / "logs" / "run.log").write_text("x\n")
            (path / "logs" / "night" / ".DS_Store").write_text("x\n")
            (path / "logs" / "night" / "__pycache__" / "data.bin").write_text("x\n")
        (mixed / "logs" / "night" / "notes.md").write_text("only here\n")
        (disguised / "odd.log").mkdir()
        (disguised / "odd.log" / "notes.md").write_text("only here\n")
        for folder in ("test-results", "playwright-report"):
            (tests / folder).mkdir()
            (tests / folder / "report.html").write_text("x\n")
        self.refused(mixed, "not clean", "logs/night/notes.md")
        self.refused(disguised, "not clean", "odd.log/notes.md")
        self.assertEqual(self.done(plain, tests)["refused"], {})

    def test_a_build_s_folder_name_inside_another_ignored_folder_proves_nothing(self):
        self.ignore("private/", "build/")
        for name, inside in (("nested", "private/target/notes.md"), ("file", "private/build")):
            with self.subTest(inside=inside):
                path = self.worktree(name)
                (path / inside).parent.mkdir(parents=True)
                (path / inside).write_text("only here\n")
                self.refused(path, "not clean", inside)
        built = self.worktree("built")
        (built / "build").mkdir()
        (built / "build" / "app.js").write_text("x\n")
        self.assertEqual(self.done(built)["refused"], {})

    def test_a_build_s_folder_name_counts_only_where_an_ignore_rule_names_it(self):
        for folder in ("private", "packages"):
            (self.main / folder).mkdir()
            (self.main / folder / ".gitkeep").write_text("")
            git(self.main, "add", f"{folder}/.gitkeep")
        git(self.main, "commit", "-qm", "keep the folders")
        self.ignore("private/*", "dist")
        swept, built = self.worktree("swept"), self.worktree("built")
        (swept / "private" / "target").mkdir()                 # git lists private/target/ itself, for the rule private/*
        (swept / "private" / "target" / "notes.md").write_text("only here\n")
        (built / "packages" / "dist").mkdir()
        (built / "packages" / "dist" / "app.js").write_text("x\n")
        self.refused(swept, "not clean", "private/target/notes.md")
        self.assertEqual(self.done(built)["refused"], {})

    def test_a_rule_that_takes_a_build_s_folder_back_in_does_not_count_as_naming_it(self):
        self.ignore("/*", "!/build/", "*.env")
        path = self.worktree("kept", commit=False)
        (path / "build").mkdir()
        (path / "build" / "prod.env").write_text("only here\n")
        self.refused(path, "not clean", "build/prod.env")

    def test_a_folder_taken_back_in_that_holds_only_an_ignored_secret_stays(self):
        (self.main / ".gitignore").write_text(".env\n!/build/\n")
        git(self.main, "add", ".gitignore")
        git(self.main, "commit", "-qm", "ignore")
        path = self.worktree("secret", commit=False)
        (path / "build").mkdir()
        (path / "build" / ".env").write_text("TOKEN=x\n")
        self.assertEqual(git(path, "status", "--porcelain", "--ignored"), "!! build/")   # git names the folder alone
        self.refused(path, "not clean", "build/.env")
        self.assertEqual((path / "build" / ".env").read_text(), "TOKEN=x\n")

    def test_the_rule_is_read_right_whatever_the_folders_are_called(self):
        odd = 'a:1:build\t"é'                                   # a colon, a tab, a quote, a letter outside ASCII
        (self.main / odd).mkdir()
        (self.main / odd / ".gitignore").write_text("build/\ntarget*/\n")
        git(self.main, "add", ".")
        git(self.main, "commit", "-qm", "odd names")
        named, other = self.worktree("named"), self.worktree("other")
        for path, folder in ((named, "build"), (other, "target")):
            (path / odd / folder).mkdir()
            (path / odd / folder / "app.js").write_text("x\n")
        self.refused(other, "not clean", "target/app.js")
        self.assertEqual(self.done(named)["refused"], {})

    def git_that(self, command, does):
        """A git that runs `does` (shell) for `command` and is the real one for everything else."""
        (self.bin / "git").write_text(f"#!/bin/sh\ncase \"$*\" in *'{command}'*) {does};; esac\n"
                                      f"exec '{shutil.which('git')}' \"$@\"\n")
        (self.bin / "git").chmod(0o755)
        self.addCleanup((self.bin / "git").unlink, missing_ok=True)

    def test_an_answer_git_did_not_give_in_full_proves_nothing(self):
        self.ignore("build/")
        path = self.worktree("unsure")
        (path / "build").mkdir()
        (path / "build" / "app.js").write_text("x\n")
        whole = r"printf '.gitignore\000001\000build/\000./build\000'"
        for command, does, why in (
                ("check-ignore", f"{whole}; exit 128", "build/app.js"),
                ("check-ignore", r"printf '.gitignore\000001\000build/\000'; exit 0", "build/app.js"),
                ("check-ignore", f"{whole}; {whole}; exit 0", "build/app.js"),
                ("check-ignore", "exit 0", "build/app.js"),
                ("status --porcelain", "echo 'warning: could not open directory' >&2; exit 0", "could not open directory"),
                ("ls-files", "exit 128", "could not be checked"),
                ("rev-parse --absolute-git-dir", "exit 128", "could not be checked")):
            with self.subTest(command=command, does=does):
                self.git_that(command, does)
                self.refused(path, why)
        (self.bin / "git").unlink()
        self.assertEqual(self.done(path)["refused"], {})

    def test_a_folder_git_could_not_read_holds_it(self):
        path = self.worktree("unread")
        sealed = path / "mine"
        sealed.mkdir()
        (sealed / "notes.md").write_text("only here\n")
        sealed.chmod(0o000)
        self.addCleanup(lambda: sealed.exists() and sealed.chmod(0o755))
        self.refused(path, "mine")
        self.assertIn(str(path), git(self.main, "worktree", "list"))

    def test_a_folder_s_name_proves_nothing_for_a_plain_file(self):
        self.ignore("venv", "build", "logs/")
        for name, file in (("one", "venv"), ("two", "build"), ("three", "logs/.cache")):
            with self.subTest(file=file):
                path = self.worktree(name)
                (path / file).parent.mkdir(exist_ok=True)
                (path / file).write_text("only here\n")
                self.refused(path, "not clean", file)

    def test_its_own_link_to_another_folder_s_packages_goes_with_it(self):
        self.ignore("node_modules")
        (self.main / "node_modules").mkdir()
        (self.main / "node_modules" / "x.js").write_text("x\n")
        path = self.worktree("linking")
        (path / "node_modules").symlink_to(self.main / "node_modules")
        self.assertEqual(self.done(path)["refused"], {})
        self.assertTrue((self.main / "node_modules" / "x.js").exists())

    def rotated(self, name, text, log=True):
        """A worktree whose ignored logs/ holds a log and what a log rotator names its record."""
        path = self.worktree(name)
        record = path / "logs" / f".{'0a' * 20}-audit.json"
        record.parent.mkdir()
        record.write_text(text)
        if log:
            (path / "logs" / "app-2026-01-01.log").write_text("x\n")
        return path

    def test_a_log_rotator_s_own_record_beside_its_logs_is_throwaway_and_no_other_json_is(self):
        self.ignore("logs/")
        # As file-stream-rotator 0.6.1 writes it: JSON.stringify(audit, null, 4).
        record = json.dumps({"keep": {"days": True, "amount": 30},
                             "auditLog": f"/srv/app/logs/.{'0a' * 20}-audit.json",
                             "files": [{"date": 1767225600000, "name": "/srv/app/logs/app-2026-01-01.log", "hash": "ab"}],
                             "hashType": "sha256"}, indent=4)
        self.assertEqual(self.done(self.rotated("rotated", record))["refused"], {})
        for name, text, log in (("alone", record, False), ("findings", '{"findings": ["only here"]}', True),
                                ("listed", '["auditLog", "files"]', True), ("broken", record[:-1], True),
                                ("elsewhere", record.replace("-audit.json", "-other.json"), True),
                                ("fewer", record.replace('"hashType": "sha256"', '"keep": {}'), True),
                                ("path", record.replace('"auditLog": "', '"auditLog": ["').replace('.json"', '.json"]'), True),
                                ("kept", record.replace('"amount": 30', '"amount": 30, "why": "only here"'), True),
                                ("noted", record.replace('"hash": "ab"', '"hash": "ab", "note": "only here"'), True),
                                ("words", record.replace('"files": [', '"files": ["only here", '), True),
                                ("twice", record.replace('"keep"', '"files": ["only here"], "keep"'), True),
                                ("deep", "[" * 200_000, True),
                                ("more", record.replace('"keep"', '"notes": "only here", "keep"'), True)):
            with self.subTest(name=name):
                self.refused(self.rotated(name, text, log), "not clean", "-audit.json")
        renamed = self.rotated("renamed", record)
        (renamed / "logs" / f".{'0a' * 20}-audit.json").rename(renamed / "logs" / "security-audit.json")
        self.refused(renamed, "not clean", "security-audit.json")

    def finder(self, name):
        """A worktree with two committed .DS_Store files, one in a folder git would read as a pattern."""
        path = self.worktree(name)
        for folder in (path, path / "a [b]*"):
            folder.mkdir(exist_ok=True)
            (folder / ".DS_Store").write_text("committed\n")
        git(path, "add", ".DS_Store", "a [b]*/.DS_Store")
        git(path, "commit", "-qm", "finder files")
        return path

    def test_committed_ds_store_files_the_mac_changed_do_not_hold_it(self):
        path = self.finder("browsed")
        hook = self.main / ".git" / "hooks" / "post-checkout"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\ntouch '{self.tmp}/hook-ran'\n")
        hook.chmod(0o755)
        (path / ".DS_Store").write_text("changed by the Mac\n")
        (path / "a [b]*" / ".DS_Store").unlink()
        self.assertEqual(self.unused()["kept"], [])
        self.assertEqual((path / ".DS_Store").read_text(), "changed by the Mac\n")      # a list changes nothing
        self.assertEqual(self.done(path)["refused"], {})
        self.assertFalse(path.exists())
        self.assertFalse((self.tmp / "hook-ran").exists())

    def test_other_changes_beside_them_hold_it_and_nothing_is_put_back(self):
        path = self.finder("working")
        (path / ".DS_Store").write_text("changed by the Mac\n")
        (path / "working.txt").write_text("real work\n")
        self.refused(path, "not clean", "working.txt")
        self.assertEqual((path / ".DS_Store").read_text(), "changed by the Mac\n")

    def test_a_staged_or_untracked_ds_store_holds_it(self):
        staged, untracked = self.finder("staged"), self.worktree("untracked")
        (staged / ".DS_Store").write_text("added on purpose\n")
        git(staged, "add", ".DS_Store")
        (untracked / ".DS_Store").write_text("x\n")
        self.refused(staged, "not clean", ".DS_Store")
        self.refused(untracked, "not clean", ".DS_Store")

    def test_a_renamed_file_holds_it_under_its_new_name(self):
        path = self.worktree("renamed")
        git(path, "mv", "a.txt", "new name.txt")
        self.refused(path, "not clean", "new name.txt")

    def test_a_commit_on_no_ref_stays_until_it_has_a_branch(self):
        path = self.worktree("loose")
        git(path, "checkout", "-q", "--detach")
        (path / "b.txt").write_text("b\n")
        git(path, "add", "b.txt")
        git(path, "commit", "-qm", "on no branch")
        head = git(path, "rev-parse", "HEAD")
        self.refused(path, head, "no branch, tag or remote")
        git(self.main, "branch", "named", head)
        self.assertEqual(self.done(path)["refused"], {})
        self.assertEqual(git(self.main, "rev-parse", "named"), head)

    def test_a_detached_worktree_on_a_commit_some_ref_keeps_goes(self):
        for name, keep in (("compared", None), ("tagged", ("tag", "kept")),
                           ("fetched", ("update-ref", "refs/remotes/origin/kept", "HEAD"))):
            with self.subTest(name=name):
                path = self.tmp / name
                git(self.main, "worktree", "add", "-q", "--detach", str(path), "main")
                if keep:
                    (path / f"{name}.txt").write_text("x\n")
                    git(path, "add", f"{name}.txt")
                    git(path, "commit", "-qm", name)
                    git(path, *keep)
                self.assertEqual(self.done(path)["refused"], {})

    def test_a_process_working_in_it_or_naming_it_holds_it(self):
        inside, named = self.worktree("inside"), self.worktree("named")
        (inside / "sub").mkdir()
        self.refused(inside, "in use", str(self.process(cwd=inside / "sub").pid))
        proc = self.process(f"file://{named}/page.html")
        self.refused(named, "in use", str(proc.pid))
        proc.kill()
        proc.wait()
        if str(named).startswith("/private/"):              # macOS: /var and /tmp are links into /private
            self.refused(named, "in use", str(self.process(str(named)[len("/private"):]).pid))

    def test_a_process_in_a_neighbour_with_a_longer_name_does_not(self):
        path, neighbour = self.worktree("tree"), self.worktree("tree-2")
        self.process(str(neighbour), cwd=neighbour)
        self.assertEqual(self.done(path)["refused"], {})

    def test_without_lsof_or_ps_use_cannot_be_checked_so_it_stays(self):
        path = self.worktree("unknown")
        for missing in ("lsof", "ps"):
            with self.subTest(missing=missing):
                tools = self.tmp / f"without-{missing}"
                tools.mkdir()
                for tool in {"git", "lsof", "ps"} - {missing}:
                    (tools / tool).symlink_to(shutil.which(tool))
                self.refused(path, "could not be checked", missing, tools=tools)

    def test_one_whose_files_other_folders_link_to_stays(self):
        holder, user = self.worktree("holder"), self.worktree("user")
        self.ignore("node_modules")
        (holder / "node_modules").mkdir()
        (holder / "node_modules" / "x.js").write_text("x\n")
        (user / "packages").mkdir()
        link = user / "packages" / "node_modules"
        link.symlink_to(holder / "node_modules")
        self.refused(holder, "link", str(link))
        link.unlink()
        self.assertEqual(self.done(holder)["refused"], {})

    def test_a_link_through_another_link_and_one_from_a_plain_copy_hold_it_too(self):
        holder, middle, last = self.worktree("holder"), self.worktree("middle"), self.worktree("last")
        self.ignore("node_modules")
        (holder / "node_modules").mkdir()
        (middle / "node_modules").symlink_to(holder / "node_modules")
        (last / "node_modules").symlink_to(middle / "node_modules")
        self.refused(middle, str(last / "node_modules"))
        self.assertEqual(self.done(last, middle)["refused"], {})   # their own links lead out: none leads in any more
        copy = self.copy("copy")
        (copy / "node_modules").symlink_to(holder / "node_modules")
        self.refused(holder, str(copy / "node_modules"))

    def test_a_link_from_the_main_checkout_into_a_worktree_inside_it_holds_it(self):
        self.ignore("node_modules", ".worktrees/")
        path = self.main / ".worktrees" / "nested"
        git(self.main, "worktree", "add", "-q", "-b", "nested", str(path), "main")
        (path / "node_modules").mkdir()
        (self.main / "node_modules").symlink_to(path / "node_modules")
        self.refused(path, "link", str(self.main / "node_modules"))

    def test_a_link_typed_in_another_case_holds_it_where_case_does_not_count(self):
        holder, user = self.worktree("holder"), self.worktree("user")
        if not (self.tmp / "HOLDER").exists():
            self.skipTest("this file system tells cases apart")
        self.ignore("node_modules")
        (holder / "node_modules").mkdir()
        (user / "node_modules").symlink_to(self.tmp / "HOLDER" / "node_modules")
        self.refused(holder, str(user / "node_modules"))

    def test_a_linked_package_holds_it_under_a_scope_too(self):
        package, user = self.worktree("package"), self.worktree("user")
        self.ignore("node_modules")
        (user / "node_modules" / "@scope").mkdir(parents=True)
        (user / "node_modules" / "@scope" / "package").symlink_to(package)
        self.refused(package, "@scope")

    def test_a_process_naming_it_by_a_relative_path_holds_it(self):
        (self.tmp / "trees").mkdir()
        path = self.worktree("trees/near", commit=False)
        self.refused(path, "in use", str(self.process("trees/near/server.js").pid))
        other = self.worktree("trees/far", commit=False)
        self.assertEqual(self.done(other)["refused"], {})

    def test_an_edit_git_was_told_to_overlook_stays(self):
        path = self.worktree("overlooked")
        git(path, "update-index", "--skip-worktree", "a.txt")
        (path / "a.txt").write_text("local settings\n")
        self.refused(path, "not clean", "a.txt")

    def test_an_overlooked_edit_to_a_file_with_a_carriage_return_in_its_name_stays(self):
        (self.main / "Icon\r").write_text("icon\n")
        git(self.main, "add", "Icon\r")
        git(self.main, "commit", "-qm", "icon")
        path = self.worktree("icon")
        git(path, "update-index", "--skip-worktree", "Icon\r")
        (path / "Icon\r").write_text("edited\n")
        self.refused(path, "not clean", "Icon\r")

    def test_one_in_the_middle_of_a_git_operation_stays(self):
        path = self.worktree("midway")
        git(path, "bisect", "start")
        self.refused(path, "BISECT_LOG")

    def test_a_removal_git_could_not_finish_is_reported_as_such(self):
        path = self.worktree("stuck")
        self.ignore("build/")
        sealed = path / "build" / "sealed"
        sealed.mkdir(parents=True)
        (sealed / "x").write_text("x\n")
        (path / "build" / "big").write_bytes(b"x" * 100_000)
        sealed.chmod(0o555)          # git can read it, not empty it
        self.addCleanup(lambda: sealed.parent.exists() and sealed.chmod(0o755))
        self.refused(path, "partly removed", str(path), "KB")

    def test_remains_the_mac_left_while_git_deleted_are_reported_and_not_deleted(self):
        path = self.worktree("remains")
        real = shutil.which("git")
        (self.bin / "git").write_text(                         # git, and the Mac writing into the folder as it goes
            "#!/bin/sh\n"
            f"'{real}' \"$@\" || exit 1\n"
            "case \"$*\" in *'worktree remove'*)\n"
            f"  mkdir '{path}'; echo x > '{path}/.DS_Store'\n"
            f"  echo \"error: failed to delete '{path}': Directory not empty\" >&2; exit 255;;\n"
            "esac\n")
        (self.bin / "git").chmod(0o755)
        self.refused(path, "partly removed", str(path), "KB", "Directory not empty")
        self.assertTrue((path / ".DS_Store").exists())
        self.assertIn("remains", git(self.main, "branch", "--list", "remains"))

    def test_a_path_given_twice_is_reported_once(self):
        path = self.worktree("twice")
        out = self.done(path, path)
        self.assertEqual((len(out["removed"]), out["refused"]), (1, {}))

    def test_unused_lists_what_done_would_take_and_what_holds_the_rest_and_removes_nothing(self):
        free, dirty = self.worktree("free"), self.worktree("dirty")
        (dirty / "notes.md").write_text("x\n")
        out = self.unused()
        self.assertEqual([(u["path"], u["branch"]) for u in out["unused"]], [(str(free), "free")])
        self.assertGreater(out["unused"][0]["size_kb"], 0)
        self.assertEqual([k["path"] for k in out["kept"]], [str(dirty)])
        self.assertIn("notes.md", out["kept"][0]["why"])
        self.assertTrue(free.exists())

    def test_plain_copies_are_reported_with_their_size_and_never_removed(self):
        beside, deeper = self.copy("unpacked"), self.copy("deep/er/unpacked")
        other = self.tmp / "other"
        other.mkdir()
        (other / "a.txt").write_text("another project\n")
        self.worktree("tree")
        out = self.unused()
        self.assertEqual([c["path"] for c in out["copies"]], [str(beside)])
        self.assertGreater(out["copies"][0]["size_kb"], 0)
        self.assertEqual({c["path"] for c in self.unused(deeper.parent)["copies"]}, {str(beside), str(deeper)})
        self.refused(beside, "not a worktree")

    def test_a_copied_checkout_is_reported_too(self):
        self.copy("unpacked")
        whole = self.tmp / "whole"
        shutil.copytree(self.main, whole)
        self.assertIn(str(whole), [c["path"] for c in self.unused()["copies"]])


if __name__ == "__main__":
    unittest.main()
