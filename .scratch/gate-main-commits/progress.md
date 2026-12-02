# Gate main-session commits overnight (opt-in)

Status: done
Stage: built
Updated: 2026-12-02
Branch: seams/gate-main-commits (worktree /Users/gabrieltutor/wt-seams-gate-main-commits, from origin/main c782360)
Next: the owner reviews and merges the pull request; a release (version bump, install) is the owner's.

## Review (independent seams:reviewer, read-only)

No blocking finding. Fixed: (1) the gate suite now clears SEAMS_GATE_MAIN_COMMITS like SEAMS_UNATTENDED (it failed 2 tests with the switch set in the shell; now 133/133 either way); (3) session start announces the switch and rules.md names it; (4) the ADR says pull, rebase and merge count as commits, so a lead does not set it; (5) the refusal says "this session". (2) kept as designed and documented: the steps are read from the session's whole record, as for a subagent.

## Verification

- scripts/tests: 439 tests OK. With SEAMS_GATE_MAIN_COMMITS=1 set in the shell, test_gate + test_unattended 133 OK.
- Red first: the gate test failed (allow, expected deny) before the condition; the announcement test failed before the session-start line.

## Ask

A team that runs Seams unattended on its own builders launches each builder as a main session, not a subagent. The overnight commit rule (`decide_pre_tool_use`, `commit = overnight and bool(agent_id) and _commits(event)`) only gates a subagent's commit, so those builders' code commits are never held to the design step, `implement` and `tdd`. Asked for: one opt-in switch, off by default, under which a main session's own code commit overnight is held to the same rule as a subagent's (`missing_for_commit`).

## Decisions (unattended: each is the recommended option, recorded under Auto-answered)

1. The switch is `SEAMS_GATE_MAIN_COMMITS`, on only when it is exactly `1`, read like `SEAMS_UNATTENDED` from the environment the hooks inherit.
2. It takes effect only in unattended mode. By day the user confirms each step, so nothing changes there.
3. With it on, a main session's code commit overnight checks `missing_for_commit(ledger, None)`: the main conversation's own record. Everything else stays as the subagent path has it: the route must be declared, and a documentation-only commit needs only a route. The refusal text is the existing `overnight_commit_reason`.
4. Off (unset, empty or any other value) nothing changes for anyone.
5. Test seam: `seams_gate.decide_pre_tool_use` in `scripts/tests/test_gate.py`, the seam every existing overnight-commit test uses.
6. Documented in `docs/adr/0007-unattended-mode.md` beside the unattended switch.
7. No version bump, no release, no install: a pull request for the owner.
8. Text stays project-agnostic (no team, product or ticket names).

## Auto-answered

- Q: switch value? A: exactly "1" (Recommended; matches SEAMS_UNATTENDED).
- Q: by day too? A: no, unattended only (Recommended; by day the user confirms each step).
- Q: where do tests go? A: decide_pre_tool_use in scripts/tests/test_gate.py (Recommended; the existing seam).
- Q: release? A: no; pull request only (Recommended; releasing is the owner's).
- Q: build where? A: worktree on seams/gate-main-commits (Recommended).

## Facts

- plugin/hooks/seams_gate.py:262 `commit = overnight and bool(agent_id) and _commits(event)`.
- plugin/hooks/seams_ledger.py:310 `unattended()` reads `SEAMS_UNATTENDED == "1"`.
- `seams_ledger.ran_by(ledger, None)` is the main conversation's record.
