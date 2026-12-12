# Self-improvement protocol

This skill improves in two ways: (A) refreshing published-benchmark evidence in `benchmarks.json`, and (B) calibrating against the user's own repo with `scripts/local_bench.py`. B always outranks A.

Honest limit: a skill cannot rewrite itself between conversations on its own. Claude updates the files it can write in the current environment (Claude Code / Cowork: edit in place). In claude.ai the edits live in the working copy; re-package with `package_skill` and tell the user the update is NOT saved until they install the new `.skill`.

## When to refresh (A)
Run `python3 scripts/benchmark_ledger.py stale` at the start of any task that involves choosing a tool (type checker, linter, bundler, package manager, task runner) or quoting a speedup. Refresh when ANY of these hold:
- `stale` lists an entry relevant to the question (each entry has its own `ttl_days`; type-checker entries are 45 days because tsrs/TS 7.1/Vite+ move fast).
- The user names a tool, version, or benchmark not in the ledger.
- A recommendation in SKILL.md would change if a number moved (e.g. tsrs vs tsc 7).
- The user says a recommendation did not hold on their repo (record it as a local result, see B).
Do not refresh for unrelated questions (e.g. a Dockerfile fix). Do not refresh more than once per conversation per topic.

## Watchlist (search these, standard mode first; extended only if thin)
| Topic | Queries |
|---|---|
| typecheck | "TypeScript 7.1 release", "tsrs benchmark", "tsgo vs tsc benchmark <year>", "Oxc type checker tsrs release notes", "vite-plus release notes type check" |
| lint | "Oxlint type-aware benchmark", "Biome vs Oxlint benchmark", "tsgolint release" |
| bundle/dev | "Rolldown benchmark", "Vite+ vp build benchmark", "bun build benchmark" |
| install | "bun install benchmark <year>", "pnpm vs bun workspace install benchmark" |
| task-runner | "Turborepo release notes", "Turborepo vs vite-task vs Nx benchmark" |
| naming traps | tsrs (Oxc) is NOT ts-r (Webb-Ventures) or tsc-rs (benfavre); confirm the repo/owner before recording numbers |

Fetch primary pages (release notes, benchmark READMEs, raw result files) rather than relying on snippets or summaries of them.

## Evidence rubric (decides confidence)
1. **Prefer reproducible**: published method, versions, hardware, raw data, parity/correctness gate, multiple runs. These can be `high`/`medium`.
2. **Vendor numbers** (the tool's own docs/release notes) are `medium` at best; "up to Nx" claims are best cases.
3. **Competitor-authored or aggregator** numbers are `low`, never `high` (the ledger linter enforces this).
4. **One source is never enough to flip a recommendation.** Require two independent sources, or one reproducible source plus a local measurement.
5. **Conflicts stay visible**: when sources disagree (e.g. warm-install bun vs pnpm), record both in `metrics` and keep confidence `low`.
6. Record the *comparison baseline*. "5x faster than tsgolint" and "10x faster than tsc 6" are different claims; never merge them.
7. Check that speedups are measured with cache/incremental state stated; cached-run numbers say nothing about compute cost.
8. Date everything. Prefer sources from the last 60 days for fast-moving topics.

## Update steps
1. `benchmark_ledger.py stale` → pick entries/topics to refresh; run the watchlist searches; fetch primary sources.
2. For each finding, build an entry with every required field (`benchmark_ledger.py lint` lists them) and run:
   `python3 scripts/benchmark_ledger.py add '<json>' --note "what changed and why"` (replaces by id, re-lints, stamps changelog, re-renders `benchmarks.md`).
3. For entries re-checked with no change, update only `checked` (use `add` with the same JSON and the new date).
4. Compare new evidence to the decision rules in SKILL.md §3 ("Choosing a type checker"). If a rule changes, edit the rule text in SKILL.md and cite the ledger id; never paste raw numbers into SKILL.md.
5. Run `benchmark_ledger.py lint`. Summarize to the user: what changed, which recommendation moved (if any), which sources were weak.
6. Package and deliver the updated skill if the environment cannot persist edits.

## Local calibration (B)
Before recommending a switch, measure on the user's repo:
```bash
python3 scripts/local_bench.py --cwd <repo> --runs 5 --label "before" -- \
  "bunx tsc6 --noEmit" "bunx tsc --noEmit" "bunx tsrs --noEmit" "bunx tsrs --noEmit --fast"
```
Also compare diagnostics (not just time): save each checker's output and diff file/line/code. A faster checker that reports different errors is not a drop-in.
Results append to `<repo>/.perf/local-bench.json` (add `.perf` to `.gitignore`). On later runs, read that file first: if a past local measurement contradicts a ledger entry, say so, trust the local number, and add a `third-party`/`independent-reproducible`-style note in the ledger only if the user agrees the repo is shareable.

## Guardrails
- Never delete a ledger entry because it is inconvenient; lower confidence or add a caveat.
- Never present vendor figures as guarantees. Say "reported", give the baseline, and name the source.
- Do not run installs of unvetted packages on the user's repo while benchmarking; use a branch or temp directory and pin versions (nothing published in the last 14 days for CI use).
