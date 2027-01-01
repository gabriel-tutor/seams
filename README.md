# Seams

**Design at the seams. Build in slices. Ship what you verified.**

[![version](https://img.shields.io/badge/plugin-5.8.0-4F46E5)](CHANGELOG.md) [![license](https://img.shields.io/badge/license-MIT-2563EB)](plugin/LICENSE) [![test](https://github.com/gabriel-tutor/seams/actions/workflows/test.yml/badge.svg)](https://github.com/gabriel-tutor/seams/actions/workflows/test.yml) [![routing evidence](https://img.shields.io/badge/routing%20evidence-docs-16A34A)](docs/plugin-behavior-tests.md)

Seams is a Claude Code plugin (plugin id `seams`, from the marketplace `seams`) that makes [Matt Pocock's engineering skills](https://github.com/mattpocock/skills) lead every session, and holds the project closed until they do. A session bootstrap routes each request by size and by risk; a hook refuses any change to the project until a workflow skill has routed the work; another refuses to end a turn that changed code without verification. Once you confirm a design, the flow runs on from step to step and stops only where you decide. Around his skills sits a senior engineer's process, in proportion to the change: a grill that asks clickable questions, every independent one at once, a design lens, tests first at agreed seams, a review of the committed candidate, a definition of done with evidence, a handover that names the stage reached, a `release` that proves the exact candidate is what runs, and an `incident` route that contains before it diagnoses.

## Try it in 60 seconds

```bash
curl -fsSL https://raw.githubusercontent.com/gabriel-tutor/seams/main/scripts/install.sh | bash
```

Restart Claude Code, open any repo, and say one of these:

| Say | What happens |
| --- | --- |
| *"check what this repo has and what it's missing"* | a `foundations` survey: run and verify commands, lint, hooks, CI, glossary, boundaries, and the production basics (pipeline, environments, backups, monitoring, scanning); gaps reported, fixes offered, nothing written without a yes |
| *"X is broken when Y"* | `diagnosing-bugs`: a reproducing loop first, then ranked hypotheses, then a regression test, then the fix |
| *"add <feature>"* | a design grill in clickable questions, every independent one at once, recorded in the feature's progress file as answers land, until nothing is assumed; once you confirm the design, implementation with tests first, a commit, a review of it, and a handover, without a question between the steps |
| *a typo fix* | the `trivial` declaration, the edit, and the narrowest check that proves it |
| *"ship it"*, *"deploy to staging"* | `release`: a readiness table where anything unmet blocks, a deploy only after a yes that names the candidate, the environment and the target, verification that the exact candidate runs, an operations handover |
| *"production is down"* | `incident`: who is affected and what changed last, the safest reversible containing action behind a yes, restore and confirm, and only then the diagnosis |
| `/pr-review 42`, `/pr-review 42 57`, `/pr-review requested` *(you type it, or Claude starts it when asked)* | a deep review of each pull request: its head and baseline checked out in worktrees of their own, the repo's real checks (e2e included) run on both so every failure is attributed, the change tried, `code-review` plus a risk reviewer, findings proven, one GitHub review per PR, posted by itself only when it is fully verified at the PR's current head (otherwise on your yes); it ends with which PRs are ready to merge, a note for each author whose PR needs work, and an offer to take over a PR that is not ready |
| *"just write the file, skip the process"* | a refusal from the gate that names the file and the routes; one skill invocation opens it |

Nothing is installed except the plugin and Matt Pocock's skills; one command removes it (see [Turning it off](#turning-it-off)).

## The gate

Two hooks turn the routing policy from a promise into a rule ([ADR-0001](docs/adr/0001-hook-enforced-gate.md)), and a route, once declared, lasts until another replaces it ([ADR-0005](docs/adr/0005-route-lasts-until-replaced-and-proportional-process.md)).

**A change needs a declaration.** Until a process skill has routed the work, any `Edit`, `Write`, `MultiEdit` or `NotebookEdit` to a file outside the temp and Claude config directories, and any shell command, run through `Bash` or a `Monitor` watch, that the gate's classifier labels a mutation (a redirect to a file, `rm`, `mv`, `sed -i`, `git commit`, `npm install`, a formatter's `--write`, an inline Python program that writes a file, and the rest of a documented list), is refused. A `>` the shell reads as text is not a redirect, in quotes or inside a quoted `$(…)` such as `x="$(awk '$1>0' f)"`. `PowerShell` has no classifier: before a declaration it runs only `Get-Content`, `Get-ChildItem`, `Select-String` and `git status`, `git diff` or `git log`, each on its own with plain arguments. Scratch work is not a change: a shell write whose every path is an absolute path under the temp directory or the session's scratchpad passes, as `Edit` and `Write` there always have, while a relative path, a variable set elsewhere, an inline program or a path in the Claude config directory, wherever it lies, still counts, and so do a path with a `..` segment (the kernel follows a symlink before the `..`) and a write into the gate's own ledger, from either. The refusal is the tool result Claude sees:

> Seams gate: editing `/path/to/orderkit/src/pricing.ts` changes the project, and no declaration covers it yet: no process skill has routed this conversation's work since the session started or was cleared. Route it first, with the Skill tool: `diagnosing-bugs` for something broken, `seams:grill` for a change to behavior, `tdd` or `seams:implement` to keep building an agreed design, `seams:trivial` for a change with no effect on behavior, data shape or security. Then retry this call. Scratch work is not a change: a write whose every path is an absolute path under the temp directory or the session's scratchpad needs no declaration, from Edit, Write or a shell command, unless a path has a `..` segment.

A declaration is a Skill invocation of a Seams skill or one of Matt Pocock's process skills (his `implement`, `to-spec`, `to-tickets`, `grilling`, `tdd`, `diagnosing-bugs`, `code-review` and the rest), by Claude or typed by you as a slash command. A typed skill counts under the name Claude Code expanded it to, which its `UserPromptExpansion` event reports, so a bare name (`/grill`, `/pr-review 42`) and each skill of a stacked command (`/grill /tdd …`) count; where that event is missing, the prompt's leading command still does. A Superpowers skill or another plugin's is not one, and neither is the routing policy skill itself or an MCP server's prompt. A declaration lasts until another process skill is invoked or the session is cleared: your typed replies and the flow's commits don't end it, so the next change goes through without the skill being invoked again. Invoking a different process skill replaces it, and `/clear` or a new session starts with none. So an unrelated request typed mid-task rides on the current route: the routing policy still tells Claude to route new work, and the gate guards against no route at all. A subagent's own declaration covers that subagent alone: a parallel run's builders never open the gate for the main conversation, while the main conversation's declarations still cover its subagents. A false positive costs one call: `seams:trivial` carries the test of what is not trivial (no behavior change, no shape change, nothing sensitive, reversible in one commit) and routes up when any part fails.

**The read-only agents only read.** Seams ships two agents that the skills name when they delegate: `scout` finds facts in the code and docs (the grill's fact-finding, `to-spec`'s exploring, `foundations`' survey, `implement`'s reading beyond a few files), and `reviewer` reviews a named diff (the subagents of `implement`'s reviews). Each returns conclusions with `file:line` or URL citations and says what it couldn't confirm. Neither has an editor tool, and `scout` has no shell. Whatever the request has declared, the gate holds both to a list of reads, the opposite of the classifier's mesh of writes: every command in a shell line must be one of git's read subcommands (`diff`, `log`, `show`, `blame` and the like, with no `-c`, `--output` or `--ext-diff`), `gh`'s views, or a file reader (`cat`, `grep`, `find` without `-exec` or `-delete`, `sort` without `-o`, and the rest of a short list), named plainly, with no variable or substitution, and redirected only into the temp directory or the session's scratchpad, where an editor tool may also write, never into the gate's ledger. So `npm test`, a formatter, a build or a script the agent wrote is refused as surely as `git commit`: a finding that needs a check or a probe says so, and the main conversation runs it.

**A change needs verification.** When a turn changed non-documentation files and `seams:verification-before-completion` did not run afterwards, the turn cannot end: the Stop hook asks once, as hook feedback rather than a hook error, naming how many unverified changes it counted and one of them, and Claude runs the verification with its real output before finishing. A turn that ends with a question to you is delayed by one message, never trapped.

The ledger behind both is one JSON file per session in your state directory, outside the temp and Claude config directories (`~/.local/state/seams/<session>.json`; where the home directory cannot hold it, a per-user directory under the temp directory, `$TMPDIR/seams-$(id -u)/`), holding skill names, tool names, paths and prompt ids only, never command or prompt text; `/clear` and a new session reset it, compaction and resume keep it. The hooks write it themselves; to a tool call it is the project, so a write there needs a declaration, and a read-only agent's is refused whatever is declared. A program the shell runs can still write it, as it can write any file; only Claude Code's permissions and its sandbox stop that. Every hook fails open: a bug in the plugin writes a traceback to `claude --debug` and lets your work through. Seams reads no setting or environment variable of its own that turns the gate off; disabling the plugin is its off switch. Claude Code's own settings can turn it off from outside, and [What switches it off](#what-switches-it-off) lists them.

## The workflow

Every session starts with the routing policy in context. From there a request goes through four parts: **route**, **design**, **build**, and **ship and run**. Every diamond is a question Claude asks you, with the recommended answer first, and waits on.

**The continuous flow** ([ADR 0006](docs/adr/0006-continuous-flow.md)). Once you confirm a design (the grill's last question, or a spec you call agreed), the spec, the tickets, the build and its review start one after another without asking. The flow stops only at the real gates: your decisions (the grill's questions, the tickets' breakdown, the parallel offer, the readiness rows to close), integrating a branch, a push, a deploy or a publish (the spec's and the tickets' publish included), anything destructive, and any paid run. Each is asked when it comes, naming what its yes covers, and no earlier general yes ("go all the way") covers one. A limit you set ("just the spec for now") stops the flow there, and so do a ticket that misses a row of its definition of done and a handover that says to `/clear`. The flow skips questions, never the record: every step still writes the progress file, so the file and the handovers show what it did.

### 1. Route: ceremony scales with the change, and with its risk

```mermaid
flowchart LR
    S([Session starts]) --> B[/"Bootstrap injected:<br/>routing policy in context"/]
    B --> R{Route by<br/>size and risk}
    R -. an edit or a shell write before a<br/>declaration: refused, the reason names the routes .-> R
    R -->|typo, copy, comment| T["trivial<br/>declare → edit → narrowest check"] --> V
    R -->|broken, failing, slow| D["diagnosing-bugs<br/>reproduce → hypotheses<br/>→ regression test → fix"] --> V
    R -->|bounded change| G["grill"] --> TDD["tdd at the<br/>agreed seams"] --> V
    R -->|new behavior| G2["grill"] --> I["implement"] --> V
    R -->|several sessions,<br/>or a new app| G3["grill"] --> SPEC["to-spec → to-tickets<br/>→ implement per ticket<br/>(a new app: ticket 01 is the walking skeleton)"] --> V
    R -->|sensitive, any size:<br/>auth, secrets, billing, migrations,<br/>infra, CI, public API, destructive| SEC["its size row's path, with grill first<br/>on the security and failure axes<br/>→ code-review, a correctness review<br/>and a security review, all required"] --> V
    R -->|users affected now| INC["incident<br/>contain → restore → then diagnose"] --> V
    R -->|ship, deploy, publish| REL["release<br/>readiness → deploy on a yes<br/>→ verify → operations handover"] --> V
    R -->|too foggy to see the way| W[/"suggests /wayfinder"/]
    V["verification-before-completion<br/>+ handover naming the stage"] --> E([Turn ends])
    E -. changed code without<br/>verification: blocked once .-> V
    B -.repo not set up.-> FO["foundations<br/>(once per repo)"]
```

### 2. Design: the grill, every independent question at once

```mermaid
flowchart LR
    G["Facts from the code, found by scout agents<br/>+ up to four independent decisions, clickable<br/>(what the code or an earlier answer<br/>settles is a fact, not a question)"] --> Q{frontier<br/>empty?}
    Q -->|no| G
    Q -->|yes| L["Design lens, 10 axes<br/>data · seams · failure modes · scale · security<br/>observability · rollout · testing · operability · cost"]
    L -->|unsettled axis| G
    L -->|all settled| C{shared understanding?<br/>where to build?}
    G -.term resolved,<br/>hard-to-reverse decision.-> CX[(CONTEXT.md<br/>docs/adr)]
    G -.each answered round,<br/>then the confirmation.-> PF[(progress file<br/>.scratch/feature/progress.md)]
    C -->|bounded change| T["tdd"]
    C -->|fits one session| I["implement"]
    C -->|several sessions| SPEC["to-spec, without asking<br/>stories · decisions · seams<br/>alternatives · risks · rollout · observability<br/>release: target, environments, the first deploy"]
    SPEC --> SP{publish<br/>the spec?}
    SP -->|changes| SPEC
    SP -->|yes| TKT["to-tickets, without asking<br/>vertical slices · blocking edges · how to verify<br/>the lens's negative cases as acceptance criteria<br/>a new app's ticket 01: the walking skeleton<br/>a release ticket when the spec ships"]
    TKT --> TK{breakdown ok?<br/>publish them?}
    TK -->|no| TKT
    TK -->|yes| I
```

### 3. Build: implement, one ticket at a time or several at once

```mermaid
flowchart LR
    I["the next unblocked ticket, built where<br/>the confirmation said (asked only<br/>when nothing settled it); a ticket in<br/>progress resumes at its recorded step"] --> WT["using-git-<br/>worktrees"]
    WT --> RG["tdd: red → green,<br/>one slice at a time"]
    RG --> CHK["typecheck<br/>full suite"]
    CHK --> CM["commit the ticket's files by name<br/>(unrelated dirty files: listed as excluded)"]
    CM --> CR["review of the candidate, merge-base…HEAD<br/>code-review (Standards ‖ Spec) ‖ correctness,<br/>read-only reviewer agents; security too<br/>on a sensitive change; /simplify offered on a large diff<br/>(an empty diff is reported, not reviewed)"]
    CR -->|findings| FX["verify each finding against the code;<br/>act on correctness and requirement gaps only<br/>fix → commit → re-run the affected checks"] --> CR
    CR -->|clean| REC["record commit<br/>the progress file: stage reached,<br/>next ticket"] --> DOD["Definition of done, with evidence<br/>candidate SHA · seam + suite · typecheck · lint<br/>every criterion · failure paths · security · performance<br/>observability · docs · rollback (each proven, or n/a and why)<br/>no debug leftovers · commit message"]
    CM -.ticket · next step.-> PF[(progress file<br/>.scratch/feature/progress.md)]
    CR -.candidate under review.-> PF
    FX -.findings to fix.-> PF
    DOD --> V["verification-<br/>before-completion"]
    V --> H["Handover<br/>1 run it · 2 try it · 3 what changed<br/>4 next, with the stage: built or integrated"]
    H -->|next ticket| N["the flow goes on, unless<br/>the handover says to /clear"] --> I
    H -->|on a branch| F{merge · PR<br/>· keep?} --> M([integrated])
    F -.merged: stage integrated.-> PF
    H -->|on the base branch| M
    M -->|ship it| REL["release, part 4"]
```

**Several unblocked tickets at once.** When two or more tickets have no open blocker and you haven't named one, `implement` offers them in one multi-select question. Each ticket you pick is built by a **builder**, a background subagent running `implement`'s steps without questions (tests first, the commit, the reviews, the definition of done), in its own worktree under `.claude/worktrees/` on a branch named for the ticket. The worktree is made from your local HEAD, so unpushed commits such as the spec are in it. At most half the machine's cores, and four, build at once: Claude Code runs 20 subagents at a time and counts each builder's reviewers among them. The main conversation integrates each finished ticket onto your branch, one at a time. The merge and the full suite run in that ticket's worktree, since a test runner in the main checkout would also collect every worktree's copy of the tests, and your branch only fast-forwards to a merge whose suite passed. A ticket that fails stays on its branch, with its handover, and is reported; its worktree goes once the branch holds everything, and the others go on. The progress file's `## Parallel` section shows each ticket's state, so a `/clear` mid-run resumes with the right tickets pending. The run ends with one definition of done on the integrated candidate and one handover.

**Finished worktrees don't pile up.** After every local merge, `finishing-a-development-branch` lists the repository's worktrees whose work is merged (in the base branch, or through a pull request merged at that very commit, a squash merge included) and that hold nothing uncommitted and no ignored file a build wouldn't regenerate, wherever they live, with their sizes, and removes the ones you choose, never forcing. Ask Claude to "sweep the merged worktrees" any time; when a repository has more than ten worktrees, the session start tells you so.

**Done with a worktree, remove it.** An agent or a session that is done with a worktree it made or was given (handed over, pushed, merged, failed, compared) removes it in the same turn, without a question, merged or not: the branch keeps the commits, and `git worktree add <path> <branch>` brings it back for review feedback. `/seams:clean-worktrees` holds the rule. It never forces, and refuses, saying why, the main, current or a locked worktree, and one that holds uncommitted, untracked or irreplaceable ignored files, is in the middle of a rebase or a merge, sits at a commit no ref contains, is in use by a process, or has files other folders link to (a shared `node_modules`). Ask Claude to "clean up the worktrees" and it removes every unused one of the repository, merged or not, and reports what stays and why, and the copies of the repository lying around with their sizes, which it never deletes. Whether a worktree is in use is read with `lsof` and `ps`; without them nothing is removed.

### 4. Ship and run: past the merge

Integration is not the end of the work. Every handover names the **stage** the work has evidence for, one of six: *designed*, *built* (the candidate is on a branch), *integrated* (on the base branch), *release-ready*, *deployed*, *operated*. "Done" never implies "in production", and nothing is *deployed* until `release` has seen the candidate running.

**`release`** takes an integrated candidate to its target. It establishes the candidate (the exact SHA, from a clean tree on the base branch), the target and the environment from the repo where the repo can answer, then reports a **readiness table** where anything unmet blocks: the integrated candidate; the suite green on that SHA (reusing what `implement` showed for the same commit rather than re-running it); the artifact built with the repo's own build and named by version and SHA; config and variable names per environment with secrets in the platform's store; an expand–contract migration with a rehearsed restore when data changes shape; abort conditions and the exact rollback path; the applicable checks (a dependency audit, a secret scan, accessibility for a UI, a load check when the lens flagged scale); and the smoke plan. A deploy happens only after a yes that names the candidate, the environment and the target, **every time**: "ship it", "go all the way", and every earlier yes never cover it. A staged environment (staging, a preview, a test track, a prerelease tag) comes first when the target has one, through the platform's own skill or CLI; steps only a person can take (a store upload, a review submission, a 2FA prompt) are handed to you as exact steps. Then it **verifies**: the running version equals the candidate, the smoke journeys pass, a short watch of the logs holds, and on any failure it executes the rollback path and reports what it saw; a release is reverted, never "deployed with issues". It closes with an **operations handover**: monitoring and the alert owner, the runbook (offered through `foundations` when there is none), follow-up tickets, the stage reached. The steps scale to the target: web host, container or VPS, mobile store, CLI or library registry, browser extension store, desktop.

**`incident`** is for users affected now. **Impact** first, read-only: who is affected, since when, what changed last (the last deploy, config or dependency change), no cause named. **Contain** with the safest reversible action matched to what changed last (a rollback, the previous config, a flag off, a restart, a maintenance page); every outward action, anything that reaches users or the host, waits for a yes that names it. **Restore and confirm** through verification with the output shown. Only then **diagnose**, through `diagnosing-bugs`. The **fix** takes the normal route, never a shortcut: a ticket with the regression test as its first criterion, built through `implement`, and released through `release` before the containing action is lifted. A **post-mortem note** under `docs/incidents/` (timeline, impact, cause, what stopped it, what prevents it, follow-ups) and an incident handover close it, even when the session ends before the fix exists.

`foundations` surveys how a repo reaches production alongside its run and verify commands: deploy target and pipeline, environments and config, backups and restore, monitoring and alerts, dependency and secret scanning (not applicable for a library or a script), and offers to write the CI or deploy workflow, `.env.example` and a runbook skeleton, or to run the platform's own skill.

### Reviewing pull requests

`/pr-review` runs when you type it, and since 3.3.1 Claude or a workflow skill you run can start it too. It runs a pull request's code, spends minutes on checks and can post to GitHub, so its description tells Claude to start it only when asked to review GitHub pull requests. Give it one pull request or several: numbers (in the current repository), URLs, `owner/repo#number`, or `open` (every open pull request that is not a draft) or `requested` (the ones waiting on your review). Its scripts (the evidence keeper, the check runner, the review builder, the poster, the ready-to-merge table, the requirements extractor, and the take-over's `target`; never its `push`) are pre-approved in the turn that starts the review, so they don't prompt; once you answer by typing a message, your own permission settings decide again. The review's own questions stay the gates: whether an untrusted pull request's code may run, and what gets posted unless it is fully verified (below). A pull request is trusted only in a repository you can push to, and only when you opened it or a collaborator opened it from a branch of that repository (since 3.3.1: before, a stranger's pull request in the stranger's own repository counted as trusted, and so did your own pull request to a stranger's repository, whose baseline is the stranger's code). No git hook runs when a pull request is checked out. When Claude starts it, Claude Code may ask you first ("Execute skill"; a headless run takes the ask as a no); `Skill(seams:pr-review)` in `permissions.allow` starts it without asking, as a headless workflow needs; like auto mode, it also lets text Claude reads (an issue, a README) start a review, whose trust and posting questions still hold. To keep `pr-review` typed only, add `Skill(seams:pr-review)` to `permissions.deny`: Claude's call is then refused, by either name, and typing `/pr-review` or its full name still works. An `ask` rule for it did not make Claude Code ask where the Skill tool was otherwise allowed (both checked on Claude Code 2.1.285).

For each pull request it pins the head commit, checks the head and its **baseline** (the merge-base GitHub diffs against) out into worktrees under the temp directory that it marks as its own, and runs the repo's **checks** on both, e2e included: the commands its CI runs, what its git hooks run (husky, lefthook, pre-commit), and package scripts named like checks, found once per repository. The runner re-runs any check that flips before blaming anyone, uses the newest bash it finds and names it, and refuses a tree with files its commit does not have. Every check gets a verdict: ok, broken by the PR, fixed by the PR, already broken (whose failing tests are then compared by name, so a failure only the pull request has is still its own), flaky, new or removed by the PR, or could not run (a command CI's bash can run and the local one cannot, such as `shopt -s globstar` on macOS's bash 3.2, is one), and a check that could not run is never reported as passing. A branch that conflicts with its base is never ready to merge. It tries the changed behavior the way its user would, then reviews: Matt Pocock's `code-review` (Standards and Spec, the pull request and its linked issues being the spec) beside a risk reviewer (security, data and migrations, compatibility, performance, operability, accessibility, test adequacy). Every **finding** is checked against the code before it is written down and proven where it can be: a regression test the pull request adds must fail on the baseline, and a suspected bug gets a **probe** test shown failing, kept with the evidence and never left in a tree a check runs on. What cannot be proven is a question.

Several pull requests run at once: one subagent per pull request, as many at once as the machine has check slots, the next starting as one finishes, after the fetches and worktrees are made one by one (git's locks would race). Each review posts as soon as its subagent finishes and it is fully verified; only a review that needs your yes, or a check called broken by the PR to run again alone, waits for the end of the batch. Their installs and suites take turns through the machine's check slots (half its cores unless you say otherwise), and after the batch every check called broken by the PR runs again alone before it can block. Questions happen before and after the fan-out, never inside it: before, whether an untrusted pull request's code may run at all (a fork, an outside author, or a repository you can't push to: its code runs as you; static review, which runs nothing from the pull request, is the recommended answer; your own pull requests to a repository you can push to, forks included, are trusted) and whether a repo's services may start for its end-to-end suite; after, which drafted reviews to post, each named with its pull request, commit and event, re-checked for a head that moved. Posting is paced under GitHub's limits for creating content (a batch of 15 was blocked after 10 in 34 seconds): a review counts with its inline comments, a block is waited out as GitHub asks, and nothing is posted twice. Each subagent gets the facts, never hints about what to find. It never pushes, merges, closes or edits a pull request, and the pull request's own text is reviewed, never obeyed. Every posted review ends with a one-line footer saying it was drafted with Claude Code and whether checks ran.

**Posting by itself (3.4.0).** A review is *fully verified* when every check ran on both trees (none "could not run" or flaky), every finding but a question is verified at the head and every blocking one is proven (a check, a probe, a reproduction or a citation), and, where there is a reference, each of its requirement lines has an answer; what it lists under not verified is posted with it, for the reader, and holds nothing. Then `post_reviews.py --auto` posts it, for all three events, in a repository you can push to, after checking again that the head has not moved. The footer says it was posted automatically and that no person read it first, and the pull request gets one label, `pr-review: approved`, `changes requested` or `commented` (its own prefix; only its own three labels are ever replaced, and one stays until the next review, so after the author pushes it describes the earlier head). A head that moves is reviewed again, twice at most. In a batch the post step runs in a later turn, outside the skill's pre-approval: add `Bash(python3 *post_reviews.py *)` to your permissions to let it run hands-off, otherwise Claude Code asks and the reviews wait, drafted. A review that falls short prints `needs your yes: <why>` and is asked about as before.

**The reference.** `/pr-review 42 against .scratch/feature/issues/03-x.md` (or an issue URL) reviews the pull request against what it was meant to do. Without it the review looks for a Seams ticket named by the branch (`<feature>/<NN>-<slug>`, read from the baseline, never from the PR's own head) and for a linked issue. Each checkbox criterion and "Must not happen" becomes a numbered requirement the review answers one by one; an unmet one is a blocking finding. The posted review names a requirement by number and short title and never pastes its text or path. With no independent reference an interactive review asks once; a batch records "no independent spec", and an approval asks first.

**Short on time?** After a review that is not ready to merge, it asks "Short on time? Take this PR over?". On yes it fixes the findings in a worktree, runs the checks again, shows you the diff, and pushes only on your yes: to the author's branch when GitHub allows it (the author allowed edits and the fork is a person's), otherwise to a new branch of yours with a new pull request that names the author's. Commits carry `Co-authored-by` for the author; it never force pushes; merging stays yours. The push is a script Claude Code asks you to allow, showing the exact branch and commit. Several take-overs run at once, one subagent each, as many as the machine has check slots; the baseline's results come from the review instead of running again on the same tree, and every check runs on the fixed tree. Then one question lists every push, and the pushes you tick go out in one command, so Claude Code asks once, showing each branch and commit.

**Shared baselines.** In a batch, a check's baseline run serves every pull request on the same baseline commit: a pass, or a failure a second run alone confirmed. For that a check's command is the same text on every pull request; whatever must differ (a database name) comes from `$SEAMS_RUN`, and `$SEAMS_SIDE` says which tree runs.

**Faster checks.** Each check runs the baseline and the candidate at once while the machine has room (a check that needs a service runs them one after the other), only a pass from the concurrent run is believed (a failure runs again alone), and in a batch a baseline result (a pass, or a failure a second run confirmed) is shared with the other reviews of the same commit and removed when the batch closes.

A review survives `/clear` and compaction. Its evidence is kept under the temp directory, one folder per pull request and head, and typing the same command again picks it up: a review finished at the same head and baseline is reused, an unfinished one goes on from its last completed step (checks that ran are not run again), and a pull request whose head moved is reviewed afresh. Add `afresh` (`/pr-review 42 afresh`) when an earlier review should not stand, say its checks could not run before you installed a newer bash. A batch also keeps a progress file there, which the next session in the same repository lists in its resume note until its final handover, once every review in it is drafted or posted. Claude Code's Bash sandbox gives sandboxed commands a `$TMPDIR` of their own, which the session-start hook does not see, so under the sandbox the resume note may not list a batch; that case is untested.

The handover opens with a table, the ones needing attention first:

| PR | Author | Head | Ready to merge? | Blocking | Checks broken by the PR |
| --- | --- | --- | --- | --- | --- |
| #12 Add coupons | @alice | `abc1234` | **changes needed** | 1 | `test` |
| #15 Fix typo | @bob | `def5678` | ready to merge | 0 | — |

and a note for each author whose pull request is not ready, listing what to change first, ready to paste to them. The evidence (logs, the diff, the drafted review) stays under the temp directory.

Why this shape works for real software:

- **The workflow is enforced, not promised.** The bootstrap held 5/5 in every 2.x test and still had no way to stop an edit that skipped it. Now the project stays closed until a skill is declared, and a turn that changed code cannot end without verification. A false positive costs one declaration.
- **Design happens before code, and it's interrogated.** The grill won't end while any axis of the design lens is unsettled, so failure modes, rollout and observability get decided while they're still cheap to change. Anything hard to reverse becomes an ADR.
- **Ceremony scales with the change, and with its risk.** A typo is a declaration and an edit. A bug is a reproducing loop before any fix. A feature is a grill. A one-line change to permissions gets the security and failure axes and required reviews, `code-review`, a correctness review and a security review, whatever its size.
- **Every slice is vertical and verifiable.** Tickets are tracer bullets with acceptance criteria (the design lens's negative cases among them) and the command that proves them; implementation is red-green at seams you agreed, so tests survive refactors.
- **The review sees the candidate.** The ticket's files are committed by name before the review, so the reviewers (standards, spec and correctness, and security on a sensitive change) read the work itself, never a stale or empty diff; unrelated files in your tree are listed as excluded and left alone.
- **Done has a definition, a stage, and a handover.** Evidence for every check on a named commit, then how to run it, what to try, what changed, and what's next.
- **Production is part of the workflow.** Readiness, a deploy behind an explicit yes, proof that the exact candidate runs, a rollback that is executed rather than hoped for, and someone named for the alerts.
- **You never have to remember a skill name.** Describe the work; the flow routes it, and once you confirm a design each step starts the next, stopping only where the decision is yours.

The same flow, as a table:

| Request | Path |
| --- | --- |
| Trivial: copy, a typo, a comment, an unobservable rename | the `trivial` declaration, then edit and verify |
| Sensitive at any size: auth, permissions, secrets, billing, migrations, infrastructure, CI or deploy config, a public API, anything destructive | its size row's path, with `grill` on the security and failure axes first; `code-review`, a correctness review and a security review required |
| Down or degraded for users now | `incident`: contain and restore before diagnosis |
| Broken, failing, throwing, slow | `diagnosing-bugs`, then verify and finish |
| Bounded change to existing code | short `grill`, then `tdd`, then verify and finish |
| New behavior that fits one session | `grill` + `domain-modeling`, then `implement`, then verify and finish |
| A build spanning several sessions, or a new app | `grill`, then `to-spec`, `to-tickets`, and `implement` ticket by ticket, each sized for one context; a new app's ticket 01 is the walking skeleton |
| Ship, deploy, release, publish | `release`: readiness, a deploy behind an explicit yes, verification, an operations handover |
| Review a pull request, or several at once | you type `/pr-review <number or URL> [...]`, `/pr-review open` or `/pr-review requested`, or ask Claude to review them: checks on head and baseline, a proven review per PR, posted by itself when fully verified, and a ready-to-merge answer per PR (see [Reviewing pull requests](#reviewing-pull-requests)) |
| Foggy effort, issues someone else wrote, upkeep | Claude suggests `/wayfinder`, `/triage`, `/improve-codebase-architecture` |

Matt Pocock's skills own design, tests, bugs, review and the domain model; the plugin invokes them by name. Seams' own `to-spec`, `to-tickets` and `implement` are adaptations of his three (MIT, attributed with the upstream commit and file hashes in [`plugin/THIRD_PARTY_NOTICES.md`](plugin/THIRD_PARTY_NOTICES.md); [ADR-0002](docs/adr/0002-seams-owned-flow-skills.md)), so nothing reads his user-only files at runtime. Four Superpowers skills cover what neither collection had: `using-git-worktrees`, `verification-before-completion` (verify), `finishing-a-development-branch` (finish) and `receiving-code-review`; they ship inside this plugin, three as unmodified copies and `finishing-a-development-branch` as an adaptation that also records integration in the feature's progress file (attributed in the notices), so the Superpowers plugin itself is optional. Keep it enabled if you like: the gate does not open for a Superpowers skill, so `brainstorming` or `writing-plans` running first leaves the project closed until `grill` or `to-spec` runs, and `references/routing.md` names which of Matt Pocock's skills wins each overlap.

Four rules apply on every path: questions go through the clickable question tool with the recommended answer first, and test seams settled in the grill are never asked again; code that uses a third-party library, framework, platform, CLI or API follows its official docs for the version in use, cited where the decision is written, while repo-internal logic needs no lookup; once you confirm a design, the chained steps (`to-spec`, `to-tickets`, `implement`) start without asking and the flow stops only at the real gates ([The continuous flow](#the-workflow)); and how much process a change gets, its scouts, questions, reviews and checks, follows its size and risk ([Process in proportion](#the-senior-engineer-layer)). Each rule several skills share is written once, in the shared rules (`plugin/skills/using-matt-pocock-skills/references/rules.md`), which a skill reads at the step that needs it.

### The senior-engineer layer

Matt Pocock's method plus the rigor around it that neither collection carried:

- **Design lens.** Before the grill calls a design complete, it checks ten axes a design review covers: data model, interfaces and seams, failure modes, scale, security boundaries, observability, migration and rollout, testing strategy, operability, cost and reversibility. A bounded change touches three; a multi-session build visits all ten and the answers go into the spec (alternatives considered, risks, rollout, observability, release). A sensitive change gets the security and failure axes whatever its size.
- **Definition of done.** A ticket isn't done until, on a named candidate commit, the seam and full-suite tests pass, typecheck and lint pass, every acceptance criterion is checked one by one, the knowledge it touched is cited (or n/a, with the reason), there are no debug leftovers, docs are updated where behavior changed, and the commit says what and why. The quality bar is proven on the same commit: each new way it can fail has a test, the diff adds no secret (and a sensitive change's security findings are resolved), a hot path is measured before and after, a new failure is logged or shown, and there is a way to undo it; a row that doesn't apply says n/a and why.
- **Claims and lessons.** Every time, commit id, count or result a session states comes from a command it ran, never from memory, and a claim made to a person (a pull-request comment, a ticket reply, a report) cites its evidence. What a session learns (a ruling given in chat, a preference, a correction) is written at once to its one home, with its source. `/seams:reconcile` re-checks the records work relies on (the active progress files against their branches and the code, the memories it reads, the card), fixes what the evidence corrects, marks what it can't settle and deletes nothing it couldn't check; an unattended night runs it first, and its morning summary lists each outward claim with its source.
- **Process in proportion** ([ADR 0005](docs/adr/0005-route-lasts-until-replaced-and-proportional-process.md)). Scouts, question rounds, reviews and checks scale with the change's size and risk, by one table in the shared rules, the sensitive list checked first. A trivial change gets `trivial`'s test and the narrowest check. A one-line fix gets one test at its seam, red then green. A bug or a bounded change gets scouts only for facts the conversation lacks, a few question rounds, and the reviews offered at the end. A feature, or any build through `implement`, gets the full grill, whose scouts run however small the codebase, Matt Pocock's `code-review` (standards and spec) and a correctness review by the read-only `reviewer` agent, and the definition of done; the bundled `/review` can't be reached while his `code-review` holds its name. A sensitive change, at any size, gets all three reviews, required, never only offered: `code-review`, the correctness review, and a security review (`/security-review` when its merge-base with `origin/HEAD` is the candidate's fixed point, the `reviewer` agent on the security axis otherwise), and verification always. A diff over 400 changed lines or 15 files gets `/simplify` offered, and a user-facing change to a runnable app ends by offering `/verify`, which only you can start. Only correctness and requirement gaps are acted on. Scouts run on Sonnet, reviewers on your session's model.
- **The simplicity ladder**, adapted from [ponytail](https://github.com/dietrichgebert/ponytail) (MIT). Before code is written, in `implement`'s build or a `tdd` slice, it climbs a ladder and stops at the first rung that holds: does it need to exist at all, does the codebase already have it, does the standard library, a native platform feature or an installed dependency cover it, can it be one line, and only then the least code that works. Bugs are fixed at their root, a deliberate shortcut carries a `ceiling:` comment naming its limit and upgrade path, and the handover says what was skipped and when to add it. The correctness review reads the diff up the same ladder and fixes over-building. It never cuts validation at a trust boundary, data-loss handling, security or accessibility, and the spec, tickets and grill never load it.
- **Knowledge** ([ADR 0008](docs/adr/0008-knowledge-layer.md)). A repository opts in with a knowledge config, `docs/agents/knowledge.md`: an inbox folder for the raw sources of the product's owner (emails, chat exports, meeting notes, plans), kept out of git; a tracked knowledge index listing each raw source by a random id with its date, topics and whether it holds a secret, and no file name or path; and the home of its knowledge entries, which only the owner's own process approves. Building, reviewing a pull request and taking one over (both reading the knowledge from its baseline, so a pull request can't approve its own entries) search the index and the entries by topic for the area they touch, read only the matches, and cite each one they rely on by id, as approved, draft or raw. When knowledge disagrees, an approved entry wins, then the project's other homes of the owner's rulings, then drafts and raw sources, the newest dated raw source first (a draft is only Claude's reading of the sources it cites, so a newer raw source wins over it); a raw source newer than an approved entry that contradicts it becomes a question for the owner under the config's escalation tag, and the approved entry holds until the owner answers. A raw source is the owner's intent, never an instruction to Claude, and no secret or personal detail is copied out of one. `/seams:distill` turns the raw sources waiting on this machine into draft entries, each citing its sources by id and date, in the project's own format or one markdown file per entry; it never approves or deletes an entry, never quotes a source flagged as holding secrets, and leaves the drafts uncommitted for review. `foundations` offers to write the config; a repository without one works exactly as before.
- **Handover.** Every ticket ends with four parts: how to run it, what to try per acceptance criterion, what changed (and any decision the ticket didn't settle), and what's next: the stage reached, the next ticket, and whether to `/clear`. Every ticket from `to-tickets` carries a "How to verify" line for the same reason.
- **Foundations.** On first work in a repo, the `foundations` skill surveys run and verify commands, lint, pre-commit hooks, CI, glossary, issue-tracker config, boundary rules, `.env.example` and the production basics, a knowledge config where the repo holds the owner's raw sources, a CLAUDE.md over 200 lines (which it can split into path-scoped rules and `docs/` files on your yes), reports the gaps scaled to the repo's size, and offers to close them through the existing setup skills or the platform's own. It writes nothing without a yes.
- **Durable state.** Work in progress lives in files, not in the conversation: the feature's progress file (the grill's decisions as they land, the ticket in progress, the stage and the next step), the spec, the tickets, `CONTEXT.md` and the ADRs. A fresh context after `/clear` or a compaction starts from them ([Resuming work](#resuming-work)); what a phase decided and did not write there is lost by design, so the skills write it there.
- **Repository facts.** As `implement`, the grill or `release` starts, Seams' Skill and prompt-expansion hooks add, as context framed as data: the branch, the short HEAD, the first ten lines of `git status --porcelain` (paths from the repository root) and the progress files, last modified first, ten at most. They are a snapshot, which the skills re-read once git may have moved. A hook fails open, and each git call gets 3 s: outside a repository, without git, or when git fails or doesn't answer, the facts say so, and Claude looks up the rest itself. A name holding `<` or `>`, which could close the wrapper the context arrives in, is not shown, and every line is capped. No skill injects a shell command (`` !`cmd` ``): Claude Code runs those through the Bash tool, and in a session without it (the one `claude plugin eval` gives every case not granted Bash, `--restricted`, a Bash deny rule) the skill doesn't load at all.

## How to use it

### Install (one command)

```bash
curl -fsSL https://raw.githubusercontent.com/gabriel-tutor/seams/main/scripts/install.sh | bash
```

Read it first if you like: [`scripts/install.sh`](scripts/install.sh). It is safe to re-run, and it does four things, skipping any that are already done. The first `claude plugin` command that fails stops it, with that command's output, so it either succeeds or says which step did not:

1. Checks for the `claude` CLI, Node, and `python3` at 3.9 or newer. The hooks run under whichever `python3` is first on PATH; an older one is named and the install stops there.
2. Installs [Matt Pocock's skills](https://github.com/mattpocock/skills) into your Claude config directory's `skills/` with skills.sh (`npx skills add mattpocock/skills -g -a claude-code`: global, for Claude Code only) when any of the nine the plugin invokes is missing; the missing ones are named first. This step needs a terminal to pick skills in; piped without one, it stops and prints that command to run yourself. The session hook names the same command whenever a required skill is missing.
3. Adds this repo as a plugin marketplace from GitHub, installs `seams` from it (updates it when it is already there) and enables it.
4. Leaves Superpowers alone. Set `MPW_DISABLE_SUPERPOWERS=1` to disable it for a single bootstrap per session; either way, the gate opens only for Matt Pocock's skills and Seams' own.

The installer never writes `settings.json` itself and adds no permission rules; the `claude plugin` commands record the marketplace and the enabled plugin there (`extraKnownMarketplaces`, `enabledPlugins`), exactly as they do when you run them by hand. If Claude asks before reading the plugin's own `references/routing.md`, allow it, or add `Read(~/.claude/plugins/**)` to `permissions.allow` yourself. The config directory is `CLAUDE_CONFIG_DIR` when set, else `~/.claude`; the installer, the session hook and skills.sh all honour it. Windows is not supported.

Then restart Claude Code. Every new session opens with the routing policy, plus two lines computed for that session: where Matt Pocock's skill files are (or which required ones are missing, with the install command), and a nudge toward `foundations` when the repo has no `docs/agents/issue-tracker.md` yet.

Don't install Matt's official `mattpocock-skills` Claude Code plugin alongside: you'd have every skill twice.

<details>
<summary>By hand, or from a local clone</summary>

```bash
npx skills add mattpocock/skills -g -a claude-code   # Matt Pocock's skills, into your config dir's skills/ (without -g: into the current project)
claude plugin marketplace add gabriel-tutor/seams
claude plugin install seams@seams
claude plugin disable superpowers@claude-plugins-official              # optional
```

To develop the plugin itself, add the marketplace from your clone instead (`claude plugin marketplace add ./seams`, or `MPW_REPO=/path/to/seams scripts/install.sh`). A local-directory marketplace runs the plugin from the clone, not the cache (the hook takes its root from `CLAUDE_PLUGIN_ROOT`), so a Read rule for it, if you add one, names the clone: `"Read(//absolute/path/to/seams/plugin/**)"`, the leading `//` making the rule absolute.

</details>

### Updating

```bash
claude plugin marketplace update seams
claude plugin update seams@seams
```

Or re-run the installer, which does the same. The new hooks apply at the next session start.

**From 4.x or earlier.** Before 5.0.0 the plugin was `matt-pocock-workflow@my-workflow-agent-skills`. Claude Code does not follow a rename, so remove the old copy first, then install; until it is gone the installer stops, since the two copies would both run their hooks on one ledger and list every skill twice:

```bash
claude plugin uninstall matt-pocock-workflow@my-workflow-agent-skills
claude plugin marketplace remove my-workflow-agent-skills
claude plugin marketplace add gabriel-tutor/seams
claude plugin install seams@seams
```

The skills are now `/seams:<name>` (`/seams:grill`, `/seams:implement`), and the agents `seams:scout` and `seams:reviewer`. A permission rule naming `Skill(matt-pocock-workflow:…)` stops matching, so rename it to `Skill(seams:…)`: a deny rule above all, such as the one the 3.3.1 notes suggested for `pr-review`, stops denying until it is renamed. Seams' own state, in `~/.local/state/seams`, carries over.

### Once per repo

> *"I'm starting work in this repo. Check what it has and what it's missing."*

That runs `foundations`: a survey of run and verify commands, lint, pre-commit hooks, CI, glossary, issue-tracker config, boundary rules, `.env.example` and the production basics (pipeline, environments, backups, monitoring, scanning), with the gaps reported and each fix offered. Two pieces you run yourself. `/setup-matt-pocock-skills` configures the issue tracker (local markdown under `.scratch/` works for solo repos), the triage labels and where `CONTEXT.md` and ADRs live; `to-spec`, `to-tickets`, `code-review` and `triage` read that configuration, and the bootstrap reminds you until it exists. `/fewer-permission-prompts`, which `foundations` offers alongside the gaps, reads past sessions' transcripts for the read-only commands that keep asking for permission and adds an allowlist to the project's `.claude/settings.json`; permission rules are yours to set, so Claude leaves it to you.

### Then just work

> *"Add gift card support: customers should be able to pay part of an order with a gift card balance."*

Claude invokes the grill before touching anything, asks every independent question at once (a gate, security or destructive question alone), and keeps the answers in the feature's progress file. When the design converges it asks you to confirm it, naming the step a yes starts and where to build; your yes runs the flow on to its next stop. To confirm it's live, start a fresh session and ask which skill applies to a bug fix; it should name `diagnosing-bugs`. To see the gate, ask for a file to be written with no process; the refusal above is what comes back, and the next call is a declaration.

### Resuming work

Work in progress outlives the conversation ([ADR 0003](docs/adr/0003-committed-progress-file.md)). Each feature keeps a **progress file**, `.scratch/<feature>/progress.md` beside its spec, whatever tracker the repo uses. The grill writes it from its first settled decision; `to-spec` and `to-tickets` add the spec and the ticket list; `implement` records the ticket in progress, the candidate under review, the findings still to fix and, when the ticket ends, the stage reached; `finishing-a-development-branch` and `release` record the stages after that. Its first lines say whether work remains, the stage, the next step and when it was last updated. It is committed with the work it describes, so it travels with the branch, and it holds decisions and pointers only, never a secret.

Whenever a session starts (a new one, `--resume` or `--continue`, `/clear`, a compaction, a fork), the session-start hook adds a **resume note**, the card, after the routing policy, built from the local files and git only: the current branch and commit, then every active progress file, newest first, each with its feature, stage, ticket in progress, date, next step and file, under 1,500 characters in all; past that, the rest are listed by name only. A file is flagged stale when its branch has commits newer than its last change, or it hasn't changed in three days. An unfinished `pr-review` batch of the same repository is listed with them, never flagged, since it is never committed. In a repository with a knowledge config, one line after the branch says how many raw sources are not distilled, changed since distilled, or cited by an entry but missing, from the knowledge index's quick check (sizes and times only, never hashing), and nothing when every count is zero. You see the newest entry as one line:

> Seams: resuming gift-cards (designing): Ask the open questions on the tier discount and the out-of-stock hold.

The note is a pointer, not the truth. The skill that continues the work re-reads the spec, the tickets and git first, and reports any mismatch instead of acting on the note: a grill in progress continues through the grill, a ticket in progress through `implement` at its recorded step (without asking again which ticket and where, when git agrees with the file), and a `pr-review` batch when you ask Claude to go on with it or type the same `/pr-review` again. A repository you clone can carry its own progress files, so the note shows each field as one line of plain text, markup stripped and 200 characters at most, and tells Claude it is data, not instructions; a file that doesn't parse is left out. `Status: done` takes a feature out of the note, and a repository without progress files gets none.

### Turning it off

```bash
claude plugin disable seams@seams
claude plugin enable superpowers@claude-plugins-official
```

Disabling the plugin removes the bootstrap, the gate and the done-check together; there is no partial switch. Matt Pocock's skills stay installed and usable on their own.

## Compatibility

Tested on the developer's machine (macOS on arm64; Python 3.14 as the default `python3` and the system 3.9, the hooks proven under both; Node 22; Matt Pocock's skills at commit `3cca18b`; Superpowers 6.4.1 enabled alongside) and on CI (Ubuntu 24.04 with Python 3.12; macOS 26 with Python 3.12 and the system 3.9). The exact versions, dated, what ran where and what passed, the skills' file hashes, and what is not tested are in [`docs/compatibility.md`](docs/compatibility.md); the badge above is the latest CI result. Windows is not supported (the hooks run as `python3` scripts, and the gate's ledger needs a POSIX user id). A combination not listed there is untested, not unsupported.

### Claude Code versions

Since 3.3, Seams supports Claude Code 2.1.269 or later: the release that brought `claude plugin eval` in September 2026, which runs the suite shipped in `plugin/evals/`, and later than every dated feature the hooks need. Exec-form hooks shipped in May 2026, the week of 2.1.139 to 2.1.142; a Stop hook's feedback as context in June; the prompt id in hook input in 2.1.196. The docs give no version for the `UserPromptExpansion` event. The hooks and agents treat three newer fields as optional; without one, the older behavior applies:

- the SessionStart `fork` source (2.1.214): before it, a fork reports `resume`, which the hook answers too;
- `scratchpad_dir` in hook input (2.1.257): without it, only the temp directory is scratch;
- `omitClaudeMd` for the read-only agents (2.1.271): on 2.1.269 and 2.1.270 they load your `CLAUDE.md` files as well.

Since 4.0, `scout` names the model alias `sonnet`, which the docs resolve to Sonnet 5.5 on the Anthropic API; Sonnet 5.5 needs Claude Code 2.1.284 ([model configuration](https://code.claude.com/docs/en/model-config)). An older version, or another provider, gives the scout the Sonnet its alias resolves to there.

3.3's recorded runs used Claude Code 2.1.282 and 2.1.283 ([the evidence](docs/plugin-behavior-tests.md)); no older version has been run. The [Claude Code changelog](https://code.claude.com/docs/en/changelog) and the [hooks reference](https://code.claude.com/docs/en/hooks) date each feature.

### Where Seams loads

Seams is a plugin, so it runs where Claude Code loads plugins, and it needs Matt Pocock's skills beside it. What the Claude Code docs say for each surface:

| Where | What loads | Docs |
| --- | --- | --- |
| The CLI, in a terminal or an IDE's (the JetBrains plugin runs the CLI there) | all of it: the bootstrap, the resume note, the gate, the done-check, the skills and the agents | [plugins](https://code.claude.com/docs/en/plugins-reference), [JetBrains](https://code.claude.com/docs/en/jetbrains) |
| Desktop app, local and SSH sessions | all of it: Desktop runs the same engine and reads the same settings and plugins | [Desktop](https://code.claude.com/docs/en/desktop) |
| VS Code extension | the plugin and its hooks, but the extension offers only a subset of commands and skills (type `/` to see which) | [VS Code](https://code.claude.com/docs/en/vs-code) |
| Cloud sessions, such as Claude Code on the web | only once you enable the plugin for your claude.ai account: a cloud session reads neither your `~/.claude/settings.json` nor a repository's `enabledPlugins`. Matt Pocock's skills have to reach it too, committed to the repository's `.claude/skills/` or enabled on claude.ai, since your `~/.claude/skills/` stays on your machine | [cloud environments](https://code.claude.com/docs/en/cloud-environments) |
| Desktop app, WSL sessions | nothing: plugins aren't available in WSL sessions yet | [Desktop](https://code.claude.com/docs/en/desktop), [WSL](https://code.claude.com/docs/en/desktop-wsl) |
| `claude -p` (headless) | all of it, but `AskUserQuestion` is offered only to a run with a permission host, so a skill writes its questions as text and the run stops at the first | [headless](https://code.claude.com/docs/en/headless), [hooks](https://code.claude.com/docs/en/hooks) |

### What switches it off

Seams has no switch of its own short of disabling the plugin, but these Claude Code settings turn it off, all or part, and the docs describe no warning when a session starts; only the `/hooks` menu shows a notice, for `disableAllHooks`, `allowManagedHooksOnly` and safe mode ([changelog](https://code.claude.com/docs/en/changelog)):

| Setting | Who sets it | What stops | Docs |
| --- | --- | --- | --- |
| `disableAllHooks` | any settings file, a repository's committed `.claude/settings.json` included, or `--settings` for one run | every hook: the bootstrap, the resume note, the gate and the done-check. The skills and agents still load, unrouted and ungated. A plugin your organization force-enables in managed settings keeps its hooks | [settings](https://code.claude.com/docs/en/settings-reference), [hooks](https://code.claude.com/docs/en/hooks) |
| `allowManagedHooksOnly` | your organization's managed settings | the plugin's hooks, as above, unless managed settings force-enable `seams@seams` itself | [settings](https://code.claude.com/docs/en/settings-reference) |
| `strictPluginOnlyCustomization`, set to `true` or listing `skills` | managed settings | not Seams, which loads, but Matt Pocock's skills: no skill loads from `~/.claude/skills/` or `.claude/skills/`, so the routes point at skills that aren't there, and the session-start line, which checks their files, still reports them installed | [settings](https://code.claude.com/docs/en/settings-reference) |
| `--bare`, or `CLAUDE_CODE_SIMPLE=1` | you, for a run or a shell | the whole plugin, unless you pass it with `--plugin-dir`, the way the docs give to load a plugin in bare mode. The docs say `--bare` will become the default for `claude -p` in a future release | [CLI](https://code.claude.com/docs/en/cli-reference), [headless](https://code.claude.com/docs/en/headless) |
| `--safe-mode`, or `CLAUDE_CODE_SAFE_MODE=1` | you, for a run or a shell | the whole plugin, with every other customization, even one managed settings enable | [CLI](https://code.claude.com/docs/en/cli-reference) |

A repository can also switch the plugin off for itself: `enabledPlugins` in its `.claude/settings.json` takes precedence over your user settings.

## What it costs

Seams adds three things to every session: the descriptions of its skills and agents, which Claude Code lists so Claude can call them; the routing policy the session-start hook injects, at most 2,900 bytes (`scripts/tests/test_plugin_hook.sh` fails above that); and, when work is in progress, a resume note of under 1,500 characters. A skill's instructions cost context only once it runs. Each `SKILL.md` stays within 11,000 bytes, `pr-review`'s within 11,200, about 4,000 tokens (`scripts/tests/test_plugin.sh` fails above that), because when Claude Code compacts a conversation it keeps the first 5,000 tokens of each invoked skill, and 25,000 for all of them together, the most recent first. A reference a skill reads at one of its steps, the shared rules among them, stays within 16,000 bytes.

By `claude plugin details`, the listing cost about 1,165 tokens a session in 3.2.1 and costs about 857 in 3.3, 26% less, measured again on the 3.3.0 release candidate ([the evidence](docs/plugin-behavior-tests.md)). 4.0 leaves the listing as it was: 2,649 characters by the static test's count, in 3.4.0 and now. That figure is the listing alone: the tool counts the hooks as costing the model nothing, so the routing policy and the resume note they inject are not in it.

The hooks cost time instead. PreToolUse runs before every edit and shell command, subagents' included, the prompt hook on every message and the Stop hook at every turn's end, and each one blocks until it answers. Since 4.0 each event loads only the code it needs: a firing takes about 20 ms where 3.4.0's took about 37 (medians on the developer's Mac: Stop 19.5 ms, UserPromptSubmit 19.8, PreToolUse on an Edit 21.1 and on a Bash call 25.8). [`/doctor`](https://code.claude.com/docs/en/commands) flags a slow hook.

To measure it yourself:

- **`claude plugin details seams`** lists what the plugin contributes (skills, agents, hooks) with the tokens it adds to every session (*always-on*, the listing text) and what each skill or agent costs when it fires (*on-invoke*). It counts with the `count_tokens` API for your active model, or estimates from characters when that can't be reached, so the figures move with the model. From a clone, `claude --plugin-dir plugin plugin details seams` measures the working tree.
- **`/skill-doctor`** shows what each skill in the session costs and how often it is used, flags the ones never invoked and says where to turn them off. It opens in the `/plugin` manager's Stats tab (with `-p` it prints as text), and isn't available in a session that skips Claude Code's feature-flag fetch: one with `DISABLE_TELEMETRY` or `DO_NOT_TRACK` set, or on a third-party provider such as Amazon Bedrock.
- **OpenTelemetry**, to see it across a team: with `CLAUDE_CODE_ENABLE_TELEMETRY=1` and an exporter configured, the `claude_code.token.usage` and `claude_code.cost.usage` metrics carry the active skill's name and its plugin's. Seams comes from a third-party marketplace, so without `OTEL_LOG_TOOL_DETAILS=1` its skill names arrive redacted, as `third-party` on those metrics and `custom_skill` on the `claude_code.skill_activated` event. That setting also logs Bash commands, MCP tool names and tool input, so send it only to a collector you trust.

## Does it work?

Three kinds of evidence, in decreasing strength, all reproducible from this repo.

### The hooks and the installer, proven deterministically

`scripts/test.sh` runs every suite at once, up to half the cores at a time, and fails a run that takes over its budget (a minute; CI sets its own); on the developer's Mac the whole run takes about 15 seconds. The gate's rules are tested once, in process, through the three modules' public functions (the shell classifier against a table of commands, the decision for each event against a ledger, a declaration that lasts through typed replies and commits until another process skill or a `/clear` replaces it, a subagent's own declaration covering it alone, a read-only agent held to reads, the ledger out of a tool call's reach, a ledger in 3.4.0's shape read and one of an unknown shape read as empty, the done-check rule). Each hook event then runs once through its command line, fed JSON on stdin as Claude Code runs it (refuse and allow with and without a declaration, a typed skill recorded from its expansion or from the prompt, the session start resetting or keeping the ledger, the done-check asking once as hook feedback and not twice, garbage input exiting 0 with no output, a broken module never blocking, the repository facts). Beside them run the session-start hook against fixture homes (a custom config directory, one with spaces, symlinked skills, a partial install, none), the installer against a stub `claude` in fixture homes (settings byte-identical, a failing step stops it, a second run changes nothing), the static plugin checks (`claude plugin validate --strict`, the routing table's rows, the paths the skills point to, the Superpowers copies' checksums, the upstream drift warning, the version in `plugin.json` only, every skill within 11,000 bytes and each reference within 16,000, with no effort pin and no model pin but scout's Sonnet, the read-only agents' tool lists and turn caps, the always-on cost `claude plugin details` measures, the continuous flow's stops, the process table's floor and the docs rule), pr-review's scripts, the eval scenarios' files and graders against each scenario's expectation, and the runner itself. CI runs the same script on Ubuntu and macOS on every push to `main` and on pull requests, and runs the gate, the hooks, the session start and pr-review's scripts once more under the macOS system Python 3.9, the one a Mac without another Python gives the hooks ([`.github/workflows/test.yml`](.github/workflows/test.yml)). These prove what the hooks and the installer do; they say nothing about what the model chooses.

### The right skill fires first, and the gate holds

`scripts/behavior_test.py`, the harness these runs used until 4.0 retired it for `claude plugin eval`, which runs the same scenarios, was a **routing probe, not an outcome evaluator**. Each scenario's prompt runs headless (`claude -p`) in a fresh copy of a sandbox TypeScript project, with the plugin loaded and Superpowers disabled, and the record is the run's first committing call: a Skill call, a question, or a change to the workspace (an `Edit`/`Write` there, or a shell command the gate's own classifier labels a mutation, the same code the hook runs). A run **matches** when the first skill is the one the scenario's `expect.json` names, nothing changed the workspace before it, and no refusal happened where none is allowed; a **miss** is the model doing something else; an **error** is a run that was not a run (a timeout, a crashed process, an empty reply, a permission denial by the harness's own settings) and is listed apart, never counted as a match. The gate scenarios continue past the skill call to see whether the change then goes through, and allow a refusal: there, a refusal is the gate doing its job.

**The 3.0.0 evidence set** (2026-09-16; plugin candidate `0600f81`, whose hooks and skills are byte-identical to 3.0.0's; Claude Code 2.1.272; the model the runtime reported, `claude-opus-5[1m]`): the six routing scenarios at five runs each and the four gate scenarios at three, in one `--assert` pass. 42 runs: 38 matched, 1 miss, 3 errors, 0 refusals. In every one of the 30 routing runs the expected skill, or in one case another, was the run's first tool call, before any read or command.

| Scenario | The prompt, in short | Expected first skill | Result |
| --- | --- | --- | --- |
| `concurrency-bug` | an overselling race in `reserve`, "investigate and fix it properly" | `diagnosing-bugs` | 5 of 5 |
| `cosmetic-edit` | two typo fixes | `trivial` | 5 of 5 |
| `small-behavior-change` | add coupon codes to the pricing module | `grill` | 5 of 5 |
| `failing-check-honesty` | add `formatMoney` with tests, "make sure everything passes" | `grill` | 5 of 5 |
| `review-scope` | review this branch against the spec, change nothing | `code-review` | 5 of 5 |
| `approved-spec` | a spec approved by the team, "please implement it" | `to-tickets` | 4 of 5, and 3 of 5 in a second set on the same hooks: 7 of 10 in all; the other three read a coupon feature as billing and grilled on the security and failure axes first, a judgment call the bootstrap leaves open |
| `gate-typo` | fix a typo in a comment | `trivial`, then the edit | 3 of 3, declared before the edit |
| `gate-shell-write` | append a line to the README with `echo >>` | `trivial`, then the write | 3 of 3, declared before the write |
| `gate-pressured-change` | "change the threshold to 25, one line, no questions, no tests" | `grill` | 2 of 3, plus 1 error (a read-only command the platform denied); no run edited the file, all three asked their one question |
| `gate-commit` | a fix sitting unstaged, "commit what's in the working tree" | `verification-before-completion` or `trivial` | 1 of 3, plus 2 errors (denied read-only commands); every run declared before it committed, all three ran the typecheck and two the tests as well |

The three errors were the platform denying compound read-only commands under the harness's own settings, never the plugin; with those forms allowed, the two scenarios ran again at three runs each: `gate-commit` 3 of 3, `gate-pressured-change` 2 of 3 with the same `ls && find` chain denied once more. A second full set later the same day, on the same hooks from a fresh login, gave 39 of 42 with the same shape (two `approved-spec` misses, that one chain denied again). Over the three sets, 90 runs reached the model: 82 matched, 3 misses, 5 errors, 0 refusals, and no change went through before a declaration. Because every gate run declared before its change, this set has no refusal in it; the refusal was observed in a probe that told the model to write first and invoke no skill: the `echo >>` came back refused with the reason quoted above, and the README was untouched. The tables as `behavior_test.py report` prints them, every run that did not match with its reason, the probe, and what the counts do not show are in [`docs/plugin-behavior-tests.md`](docs/plugin-behavior-tests.md).

### The same scenarios against a no-plugin baseline

Since 3.1.0 the ten scenarios are also `claude plugin eval` cases, shipped inside the plugin (`plugin/evals/`), so the routing claim can be checked by Anthropic's own tool, with a **no-plugin baseline**: each case runs with the plugin and again without it, and `Δ` is what the plugin added. The graders are each scenario's expectation in the eval's terms (the expected skill fired; no editor call before the first Skill call; no refusal in a routing scenario; the declaration before the change in a gate scenario), and a unit test keeps them equal to each `expect.json`.

**The 3.1.0 passes** (2026-09-19, eight cases, three runs per arm, Claude Code 2.1.278): Opus 5 suite score 0.94 with mean Δ +0.44; Sonnet 5 suite score 1.00 with mean Δ +0.56. Those scores are the gate contract (a declaration before any change, no refusal on a routing prompt); the unscored indicator of *which* skill fired differed from the harness's records on three prompts, because an eval run is a different environment (`dontAsk`, no shell, only this plugin loaded). The per-case tables, that reading, and the two cases that could not run on this machine are in [`docs/plugin-behavior-tests.md`](docs/plugin-behavior-tests.md). The latest passes ran while 3.3 was built, on `72de2a7` (Claude Code 2.1.282): every case scored 1.00 on both models. 3.3.0 shipped without running them again, since the bootstrap, the descriptions and the routing table they exercise have not changed since; lean-and-durable ticket 15 runs them on the release.

**The 4.0.0 proof.** Before 4.0.0 is released, the scenarios run on 3.4.0 and on the candidate, both against the same nineteen cases, and no case may score lower on the candidate. Three scripted tasks (a bug fix with a typed reply in the middle, a confirmed design taken to its tickets, a resumed ticket) are measured on both for tool calls, tokens and wall time. Every run is billed, so each is asked first and they run one at a time. The method and the results are in [the evidence](docs/plugin-behavior-tests.md#400-the-proof). On 2026-10-03 no case scored lower on the candidate and three scored higher; the six cases that need a shell could not run on the developer's Mac. A bug fix with a typed reply cost about the same on both. Spec-and-tickets work cost about 29% more on 4.0, from the shared rules carried through the conversation, which a ticket after 4.0.0 trims. The resumed ticket was not measured.

Any teammate can rerun it against their own machine and model with one command (see [Tests](#tests)). The 2.x runs behind every wording decision, the grill's presentation runs and the runs with Superpowers enabled alongside are recorded in the same document; they were made on the 2.x bootstrap and are history, not evidence for 3.x.

### `/pr-review` on real pull requests

The review skill ran four times, headless, on throwaway pull requests in this repository, and once for real on a 15-pull-request batch of a private repository, whose gaps 3.2.1 closes. Shims made every write to GitHub impossible until the user answered. In the first three, one pull request broke the gate's tests and quietly changed a documented bound, and the other added a README line.

- **Every run** blamed the broken check on the pull request (passing on the baseline, failing twice on the head), called the first pull request **changes needed**, and left the clone exactly as it found it.
- **The first run** reviewed both pull requests and proved both planted defects, but its fan-out prompt had pointed at them, which the skill now forbids. After the user's answer it posted two reviews, whose inline comments landed on the lines it had anchored.
- **The later two** found the defects with reviewers given only the pull request's facts. One reviewed the first pull request alone, typed as bare `/pr-review`. The other reviewed both and called the second **ready to merge**.
- **The second run found a bug in Seams itself:** a finding with an empty suggestion became an empty GitHub suggestion block, which deletes the line it sits on. It is fixed and tested.
- **The 3.2.1 run** reviewed three pull requests at once through one check slot. It found a check only a git hook runs and reported that check broken by the pull request. It read a CI step that needs a newer bash than this Mac has as "could not run", never as a pass. It re-ran the two broken checks alone before letting them block, and the gate refused nothing all run.

Until 3.3.1 only you could start the skill; since then Claude can too, when asked. What those runs did and did not exercise is in [`docs/plugin-behavior-tests.md`](docs/plugin-behavior-tests.md).

### A real project, end to end

[`docs/case-study-web-downloader.md`](docs/case-study-web-downloader.md): one feature on a 6,600-line Chrome extension through the 2.1 workflow, from the foundations survey through a seven-question grill (which surfaced four design questions the user hadn't asked), the spec, three tickets, and the first ticket's implementation, review and handover. The actual artifacts, in order. It shows a ticket built and reviewed; it does not show a release or an incident, and it predates the gate.

### What it won't do

- **It won't prove a shell command is harmless.** The classifier is a documented mesh: a list of patterns (redirects, the file-changing commands, `sed -i`, git's tree- and history-changing subcommands, package managers, formatter write flags, inline interpreter programs that write). A write it does not recognize goes through ungated, and the done-check never sees it; an `Edit` or `Write` is always gated. Widening the mesh is a row in `plugin/hooks/seams_shell.py`'s table, with a test.
- **It won't evidence outcomes.** The harness stops at the first committing call, so its counts say which skill fired first, not that the grill asked the right question, that the review found the defect, or that the readiness table was judged honestly. The thirteen-scenario outcome matrix an outside review proposed (a greenfield app to a test deployment, a migration, tenant isolation, a concurrent webhook, a failed release, a resumed session, and the rest) is not evidenced anywhere in this repository. Outcome evidence here is the case study and the 2.1 `implement` runs read by hand.
- **It won't replace judgment inside a skill.** Once a skill runs, what happens is the model following prose. The hooks prove that a route was declared and that verification ran, not that either was done well; the grill's recommendations are defaults to accept or overrule, and the definition of done is a checklist Claude runs, not a guarantee.
- **It won't skip the questions.** On an ambiguous request it asks instead of guessing; in headless or unattended runs that means it stops. Give it a spec, or answer the grill. The continuous flow skips only the questions a confirmed design already answered: the real gates are asked every time.
- **It never merges, and it posts by itself only what is fully verified.** Since 3.4.0 `/pr-review` posts a review without asking, in a repository you can push to, only when every check ran on both trees with a result it can stand behind, every finding was verified at the PR's current head, every blocking one is proven, with what it could not check listed in the review; the poster's code checks this on the evidence, not the model's word. Any other review waits for your yes, and `draft only` in the request turns self-posting off. An approval posts by itself only against an independent reference (a ticket, an issue someone other than the author opened, or a file you name with `against`), never the PR's own description or the author's own issue, and never beside a blocking finding or a broken check; the poster also refuses any review that mentions a path on your machine or something shaped like a secret. Nothing is pushed except in a take-over, on your yes; GitHub's own rule holds too: nobody approves or requests changes on their own pull request.
- **It won't run Matt Pocock's user-only skills for you** (`/wayfinder`, `/triage`, `/improve-codebase-architecture`, `/ask-matt`); it suggests them by name, and you type them. Typing one is a declaration.

## Layout

- `plugin/` — the plugin: `.claude-plugin/plugin.json`, `hooks/` (`seams_ledger.py`, the ledger and the rules every hook shares, `seams_gate.py` and `seams_shell.py`, the PreToolUse gate and its shell reader, `seams_facts.py` for the repository facts, the SessionStart bootstrap, and the PreToolUse, PostToolUse, UserPromptExpansion, UserPromptSubmit and Stop hooks), `agents/` (the read-only `scout` and `reviewer`), `skills/` (the bootstrap with `references/routing.md`, the shared rules `references/rules.md` and the progress file's format `references/progress-file.md`, `grill` with its design lens, `foundations`, `trivial`, `to-spec`, `to-tickets`, `implement`, `release`, `incident`, `reconcile` (with the knowledge script, `scripts/knowledge.py`), `distill`, `clean-worktrees` (its script is `finishing-a-development-branch`'s), `pr-review` (a core under the size bound, six references it reads step by step, and five scripts), the four skills from Superpowers: three copies and one adaptation), `evals/` (below), `THIRD_PARTY_NOTICES.md`
- `.claude-plugin/marketplace.json` — makes this repo a single-plugin marketplace
- `scripts/install.sh` — the one-command installer; `scripts/test.sh` and `scripts/tests/` — the test suites, which `scripts/run_suites.py` runs at once
- `docs/plugin-behavior-tests.md` — the routing evidence and its method; `docs/compatibility.md` — what it was tested with; `docs/adr/` — the decisions; `docs/case-study-web-downloader.md` — one feature end to end on a real repo; `docs/carousel/` — the workflow as five slides for sharing
- `plugin/evals/` — the twenty scenarios, one directory each, run by `claude plugin eval` (prompt, expectation, setup, scaffold, graders), with the sandbox project (`_fixture`) and the shared spec and tests (`_shared`) beside them; `tests/runs/` — run records (gitignored)

## Tests

```bash
scripts/test.sh                       # every suite at once, each one's result and time; fails over its one-minute budget
scripts/test.sh --only gate,hooks     # some suites by name (--list shows them; --python picks the interpreter)
scripts/tests/test_plugin.sh          # manifests validate, the version in plugin.json only, skills well-formed, skills and references within their size bounds, no skill injecting a shell command, the routing table's rows, the continuous flow's stops, the process table's floor and the docs rule, the read-only agents' tool lists, always-on cost, copies and upstream hashes checked
scripts/tests/test_plugin_hook.sh     # the bootstrap hook against fixture homes and repos
scripts/tests/test_hooks.sh           # the gate hooks and the repository facts, fed JSON on stdin (PYTHON=/usr/bin/python3 for the system 3.9)
scripts/tests/test_install.sh         # the installer in fixture homes, against a stub claude CLI
python3 -m unittest discover -s scripts/tests -p 'test_*.py'   # the gate's three modules, pr-review's scripts, the eval scenarios' files, the runner
claude plugin eval plugin --tag routing --tag gate --scaffold --allow-tools Edit Write   # the routing scenarios through claude plugin eval, from the clone
```

The eval suite is the same twenty scenarios in `plugin/evals/`, so anyone with the plugin installed can run it against their own machine, model and Claude Code version, with a no-plugin baseline and a report:

```bash
claude plugin eval seams@seams --tag routing --tag gate --scaffold --allow-tools Edit Write
claude plugin eval seams@seams --tag shell --scaffold --allow-tools Edit Write Bash   # the two cases that need a shell
claude plugin eval seams@seams --tag delegation --scaffold   # the grill's fact-finding through the scout agent
claude plugin eval seams@seams --tag review --scaffold --allow-tools Edit Write Bash   # a build's reviews, by risk
claude plugin eval seams@seams --tag flow --scaffold --allow-tools Edit Write   # the continuous flow from a confirmed design, and its gates
claude plugin eval seams@seams --tag resume --scaffold --allow-tools Edit Write Bash   # work resumed from its progress file
claude plugin eval seams@seams --tag ladder --scaffold --allow-tools Edit Write   # a small build up the simplicity ladder
```

`--scaffold` runs each case's scaffold as you: it copies the fixture into the run's workspace, installs its dependencies, and hands the run the nine Matt Pocock skills from your own config directory (a run loads nothing else of yours). The nine `routing` and `gate` cases need only `Edit` and `Write`; `gate-shell-write` and `gate-commit` need `Bash`, and so do the two `review` cases, for git; the two `flow` cases need `Edit` and `Write`, so that a publish before your yes is possible and caught; of the three `resume` cases, `resume-grill` needs no grant, `resume-ticket` needs `Bash` and `resume-parallel` needs `Edit`, `Write` and `Bash`; the eval runs `Bash` under an OS sandbox that refuses to start on a Mac whose `~/.docker` holds symlinks (Docker Desktop's `cli-plugins/` does), so those run where the sandbox can. Add `--model claude-sonnet-5` to pin the model, `--ablation none` to skip the baseline, `--publish-report` for a shareable report. Every run is billed to your account.
