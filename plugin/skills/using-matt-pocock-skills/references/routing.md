# Routing reference

Read this file when the bootstrap's table is not enough: the path is unclear, a phase has just ended, or the question is how Matt Pocock's skills fit together. The bootstrap's rules still apply, and the shared rules are `rules.md` beside this file.

## Matt Pocock's main flow (from `ask-matt`)

1. **Grill.** Run `grill`, plus `domain-modeling` when working in a repo (together they are Matt's `/grill-with-docs`). The interview sharpens the idea. Resolved terms go into `CONTEXT.md`, and hard-to-reverse decisions become ADRs.
2. **Prototype detour.** Take it when a question needs a runnable answer (state, logic, or UI). `prototype` builds throwaway code and keeps it on a `prototype/<name>` branch as a primary source.
3. **One session or several?**
   - **One:** run `implement` right here.
   - **Several:** run `to-spec`, then `to-tickets` (vertical slices with blocking edges), then `implement` one ticket at a time. Each ticket ends with a handover that says whether to `/clear` before the next.
4. **What `implement` does.** It runs `tdd` one slice at a time at the agreed seams, then typecheck, the full suite, a commit, the reviews its row names (shared rules: Process by size and risk) on the candidate (the diff from the fixed point to HEAD), the definition of done, and a handover naming the stage reached.
5. **Past the merge.** `release` takes the integrated candidate to its target (readiness, a deploy behind an explicit yes, verification that the exact candidate runs, an operations handover). An outage goes to `incident`: contain and restore before diagnosis.

Keep grill → spec → tickets in one context window. The spec and the tickets build on the grilling verbatim.

## The continuous flow

Once the user confirms a design, the flow runs on to the real gates (shared rules: The continuous flow).

## Greenfield

A new app starts with `foundations` (the run and verify commands, CI, the production rows), then the grill and `to-spec` with a Release section (target, environments, the first deploy). `to-tickets` makes ticket 01 the walking skeleton: one trivial path through build, CI, deploy and a smoke check, taken through `release` to the first environment the Release section names, before any feature ticket. Every later ticket then ships on a pipeline that already works.

## On-ramps

- **Issues someone else wrote** → `/triage` (user-only). It moves issues to `ready-for-agent`, which `implement` later picks up. Never triage tickets that `to-tickets` produced.
- **A hard bug** → `diagnosing-bugs`. First build a tight feedback loop that goes red on this bug, then form 3–5 ranked hypotheses. Without the loop, don't form a theory. If there is no correct seam for the regression test, suggest `/improve-codebase-architecture`.
- **Down or degraded for users now** → `incident`. Impact, then the safest reversible containing action behind a yes, restore, and only then `diagnosing-bugs`.
- **A huge, foggy effort** → `/wayfinder` (user-only). It charts a map of decision tickets and resolves one per session. When the way is clear, it hands off to `to-spec`.
- **Unsure where to start** → suggest `/ask-matt` (user-only), Matt's own routing.
- **A GitHub pull request to review, or several** → `seams:pr-review` with their numbers, URLs or `owner/repo#n`, when the user or a skill they run asks for it (the user can type `/seams:pr-review` or bare `/pr-review` too, and `open` or `requested` take a batch); a local branch, commits or uncommitted work go to `code-review`. It runs the repo's checks on each pull request's head and baseline, reviews with `code-review` and a risk reviewer, proves its findings, posts by itself only a review that is fully verified at its head (otherwise it asks), and ends by saying which pull requests are ready to merge.

## Upkeep

Run `/improve-codebase-architecture` (user-only) every few days. It reports deepening opportunities as an HTML file. Grill the candidate the user picks, and design it with `codebase-design` (its design-it-twice pattern explores alternative interfaces).

When a record may have drifted from git or the code (a progress file, a memory, the card), or when the user asks, run `seams:reconcile`: it re-checks them, fixes what the evidence corrects and marks what it can't settle. An unattended night runs it first (shared rules: Unattended mode).

When raw sources wait to be distilled (the card counts them), or when the user asks, run `seams:distill`: it drafts knowledge entries from them, citing each source, for the owner to approve; it never approves one.

## Support skills

The four skills from Superpowers (three copies, and `finishing-a-development-branch` adapted to record integration in the progress file), named with their prefix because the Superpowers originals share their names and are not declarations:

- **Worktrees:** `seams:using-git-worktrees` when feature work needs isolation from the current workspace; `implement` offers it at its gate, and a parallel run makes its own, one per ticket under `.claude/worktrees/` (shared rules: Worktrees). Whoever makes one, or is given one, owes its removal: `seams:clean-worktrees` (Seams' own) the moment they are done with it, merged or not, and when the user asks to clean up worktrees or the disk.
- **Review feedback:** `seams:receiving-code-review` before acting on any review finding: verify it against the code, then fix or push back with reasons.
- **Verify** and **finish** are in the bootstrap: `seams:verification-before-completion` before any claim, `seams:finishing-a-development-branch` on a branch.

## Durable state

The durable state is the spec, the tickets, `CONTEXT.md`, the ADRs (`docs/agents/issue-tracker.md` says where the first two live) and the feature's progress file, `.scratch/<feature>/progress.md`: what the work has settled so far, its stage and its next step, in the format `progress-file.md` beside this file describes. Every flow skill keeps it at its own step (`progress-file.md` says which) and commits it with the work it describes. At every session start the resume note lists the active ones: a grill in progress continues through `grill`, a ticket or a parallel run in progress through `implement`. Work resumed in a fresh context reads them and never relies on chat memory; what a phase decided and did not write down there is lost by design, so write it down there.

## Phase boundaries

A phase ends when its work is done: the grilling, a ticket, or a review. At that point, ask these questions in order. The first yes wins.

1. **Continue** if the next phase needs this conversation: the spec needs the grilling verbatim, the tickets need the spec, a review fix needs the review.
2. **`/clear`** if the durable state holds what comes next and this context is mostly exploration and tool output.
3. **`/handoff`** only for a new harness, a new directory, a colleague, or a side task forked mid-phase.
4. **Subagent** if the task can run while the user is away (review, research).
5. **`/compact`** otherwise, with an instruction about what to keep.

Mid-phase there is no decision to make: continue, or split the remaining work into subagents.

## Per-path notes

- **Scouts, questions, reviews and checks** for each row (shared rules: Process by size and risk).
- **BUG:** show the ranked hypotheses before testing them. Write the regression test before the fix, at a seam that reproduces the real bug pattern.
- **FEATURE:** `implement` starts in a worktree via `seams:using-git-worktrees`. `code-review` uses the branch's merge-base as its fixed point.
- **BIG:** each ticket is sized for one fresh context window. When all tickets are done, `seams:finishing-a-development-branch` integrates the work.
- **Standalone skills:**
  - `research`: a background agent that reads primary sources and writes a cited Markdown file.
  - `resolving-merge-conflicts`: use when already mid-conflict. Resolve by intent, and never `--abort`.
  - `wizard`: a script for the steps only a human can take.
  - `prototype`, `codebase-design`, `domain-modeling`.

## Alongside Superpowers

If Superpowers is also enabled, these win: `grill` over `brainstorming`, `tdd` over `test-driven-development`, `diagnosing-bugs` over `systematic-debugging`, `to-spec`/`to-tickets` over `writing-plans`, `code-review` over `requesting-code-review`. The gate enforces the precedence: a Superpowers skill is not a declaration, so the project stays closed until one of these has routed the work.

## Precondition

Run `foundations` once per repo. It surveys what a well-run repo has (run and verify commands, lint, pre-commit hooks, CI, glossary, issue-tracker config, boundary rules, `.env.example`, a CLAUDE.md under 200 lines, the production rows), reports the gaps, and offers to close them through `/setup-matt-pocock-skills`, `setup-pre-commit` and `setup-ts-deep-modules`. `to-spec`, `to-tickets`, `code-review` and `triage` read `docs/agents/issue-tracker.md`.
