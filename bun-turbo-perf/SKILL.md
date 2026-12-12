---
name: bun-turbo-perf
description: Diagnose and speed up a TypeScript monorepo that uses Bun workspaces and Turborepo — slow installs, slow builds, low cache hit rate, slow tsc/typecheck, switching to a faster type checker (TypeScript 7 / tsgo / tsrs / Oxlint / Vite+ `vp check`), asking which tool is fastest or what benchmarks say, slow lint/test, slow CI, bloated Docker images. Use this whenever the user mentions turbo.json, turbo run, monorepo caching, bun workspaces, bun.lock, remote cache, "monorepo is slow", "cache miss", "typecheck takes forever", "CI takes too long", tsconfig project references, internal packages, or turbo prune — even if they don't say "performance" explicitly. Also use when creating a new Bun + Turborepo + TypeScript monorepo and the user wants it fast from the start.
---

# Bun + Turborepo + TypeScript monorepo performance

Goal: make the **second** run of anything nearly free (cache), make the **first** run touch as little as possible (task graph, filtering), and make each task itself cheap (TypeScript/Bun config).

Work in this order. Do not skip step 1 — most "slow monorepo" complaints are one or two specific causes, and guessing wastes time.

## Step 0 — Check the evidence ledger (keeps this skill current)

Tool choice in this space (TypeScript 7, tsrs, Vite+/Oxlint, Bun, Turborepo alternatives) changes monthly. Before recommending a tool or quoting a speedup:

```bash
python3 <skill-dir>/scripts/benchmark_ledger.py stale    # which evidence is past its re-check date
```
- Relevant entries stale, or the user names a tool/version not in `references/benchmarks.md`? Follow `references/self-improvement.md`: search the watchlist, fetch primary sources, grade them with the rubric, and record them with `benchmark_ledger.py add`.
- Otherwise use the ledger as it stands, and cite entries by id and source type ("reported by the vendor", "independent reproducible benchmark").
- Published numbers are priors. A local measurement (`scripts/local_bench.py`) always overrides them.
- A skill cannot persist its own edits in every environment; say whether the update was saved or needs re-installing.

## Step 1 — Measure before changing anything

Run the audit script, then collect real numbers:

```bash
python3 <skill-dir>/scripts/audit_monorepo.py <repo-root>      # static config findings
turbo run build typecheck lint test --summarize                  # writes .turbo/runs/*.json (hit/miss per task, hash inputs)
turbo run build --dry=json > /tmp/dry.json                       # per-task hash + cache status without running
turbo run build --profile=/tmp/profile.json                      # Chrome-trace; open in chrome://tracing or Perfetto
time bun install --frozen-lockfile                               # install cost (cold = delete node_modules first)
cd packages/<big-pkg> && bunx tsc --noEmit --extendedDiagnostics # check time, files, memory
```

Record: cold vs warm wall-clock, cache hit %, slowest 3 tasks, install time, tsc time per package. Report these as a baseline table. Every later recommendation must name which number it should move. If the user cannot run commands, ask for the output of the above, or work from their `turbo.json`, root/per-package `package.json`, and `tsconfig*.json`.

Quick triage from the numbers:

| Symptom | Most likely cause | Go to |
|---|---|---|
| Warm run still rebuilds everything | hash instability (env, inputs, globalDependencies, generated timestamps) | §2 |
| "cache hit" but outputs missing/stale | `outputs` not declared or too narrow | §2 |
| Typecheck waits on full builds | `check-types` has `dependsOn: ["^build"]` | §3 |
| `tsc` slow everywhere | running TS 6 JS compiler | §3: move check-types to TypeScript 7 |
| One package dominates `tsc` time | slow types, missing `skipLibCheck`, barrels, huge unions, no incremental | §3 |
| Everything runs on every PR | no `--affected` / `--filter` | §4 |
| Install slow in CI | no bun cache, not `--frozen-lockfile`, binary lockfile issues | §5 |
| Docker build reinstalls the world | no `turbo prune --docker`, copy order busts layer cache | §6 |

## Step 2 — Fix cache correctness and hit rate (biggest lever)

A task is only cached if its **hash** is stable and its **outputs** are declared. Checklist for `turbo.json` (Turborepo 2.x uses `tasks`, not `pipeline`):

1. **Declare `outputs` for every cacheable task.** Missing outputs = cache hit restores nothing. Build: `["dist/**", ".next/**", "!.next/cache/**"]`. Typecheck with incremental: include the `.tsbuildinfo` path. Tests with coverage: `["coverage/**"]`. Tasks that produce nothing (lint) need no outputs but should stay cached.
2. **Narrow `inputs`** so unrelated edits don't bust the hash. Use `["$TURBO_DEFAULT$", "!**/*.md", "!**/*.test.ts"]` for build; for test, include test files. Exclude docs, stories, and other packages' generated files.
3. **Declare env vars that affect output** with `env` (hashed) — and only those. Undeclared vars are not hashed (stale cache risk); over-declared per-developer vars (`USER`, `PWD`, `CI`) kill hit rate. Use `passThroughEnv` for vars needed at runtime but not part of output. Keep default `envMode: "strict"`.
4. **Trim `globalDependencies` / `globalEnv`.** Anything here invalidates *every* task in *every* package. Prefer per-task `inputs` instead. Never put `**/.env*` or the lockfile in globalDependencies (Turborepo already slices the lockfile per package).
5. **Find non-deterministic outputs**: build timestamps, random IDs, absolute paths, `new Date()` baked into bundles. Compare two `--summarize` runs: if a task's hash is identical but downstream hashes differ, that task's *outputs* are non-deterministic. If its own hash differs, inputs/env changed.
6. **Dev servers**: `"dev": { "cache": false, "persistent": true }`. Never cache them. Long-running watchers in `dependsOn` chains will hang the graph.
7. **Enable remote cache** (largest CI win, also shares between teammates): `bunx turbo login && bunx turbo link`, or in CI set `TURBO_TOKEN` + `TURBO_TEAM` (and `TURBO_API` for self-hosted). Confirm with a second CI run showing `FULL TURBO`.
8. Add `.turbo` to `.gitignore`.

Template with all of the above: `references/turbo-templates.md`.

## Step 3 — Make TypeScript cheap

Three package strategies; pick per package, not globally:

| Strategy | How | Best for | Cost |
|---|---|---|---|
| **Just-in-time (JIT) internal package** | `exports` points at `.ts` source; consumer's bundler/Bun compiles it | UI/shared libs consumed by apps with a bundler; Bun apps (Bun runs TS natively) | No build step, no dist; but each consumer re-parses source and typechecks it |
| **Compiled package** | `tsc`/`tsup`/`bun build` emits `dist/` + `.d.ts` | Libraries with many consumers, anything published, large packages | Build step, but cached by Turborepo and consumers type-check cheap `.d.ts` |
| **Project references** | `composite: true` + `references` + `tsc -b` | Large graphs where you want one `tsc -b` entrypoint | Extra config to keep in sync; Turborepo already provides graph + caching, so often redundant |

Default recommendation: JIT for small leaf packages and config packages; compiled (declaration-only or full) for large shared packages. Avoid mixing project references *and* Turbo-orchestrated per-package builds unless there is a measured reason.

**Typecheck should not depend on build.** Use a `transit` node so type-checking depends on the *dependency graph* but not on build outputs:

```jsonc
"transit": { "dependsOn": ["^transit"] },
"check-types": { "dependsOn": ["transit"] }
```
This lets `check-types` run in parallel with `build` rather than after it. For JIT packages this is exactly correct (consumers read source). For compiled packages whose `.d.ts` come from `dist/`, either keep `^build` for them or point `types` at source in dev via `exports` conditions.

**tsconfig flags that matter** (shared base in a `packages/tsconfig` or `tooling/typescript` package):

- `"skipLibCheck": true` — often the single largest typecheck win.
- `"incremental": true` (still useful for builds/`-b` under TS 7; verify tsbuildinfo behavior for your version) with `"tsBuildInfoFile": ".cache/tsbuildinfo"` per package, and list it in the task `outputs`.
- `"isolatedModules": true`, `"verbatimModuleSyntax": true` — enables fast per-file transpilers (Bun, esbuild, swc) and removes whole-program transpile dependencies.
- `"moduleResolution": "bundler"`, `"module": "preserve"` (or `"esnext"`) — matches Bun/bundlers, avoids Node16 dual-resolution cost.
- `"noEmit": true` for typecheck-only packages (apps); use `emitDeclarationOnly` for compiled libs.
- `"isolatedDeclarations": true` (TS 5.5+) for libraries: lets tools emit `.d.ts` per file in parallel without full type inference. Needs explicit return/export types.
- Narrow `include`/`exclude` — never let a package's tsconfig glob into `node_modules`, other packages' `dist`, or the repo root.
- Avoid `paths` aliases across packages; use workspace dependencies + `exports` so resolution is by package boundary (also required for correct Turbo hashing).
- Prefer `import type` for types.

**Code patterns that make tsc slow** (find with `tsc --generateTrace /tmp/trace` and read the trace in Perfetto; also `--extendedDiagnostics`):
- Barrel files (`export * from`) in large packages — force loading the whole module graph. Import from subpaths exposed via `exports`.
- Huge inferred types (zod/drizzle/trpc router inference): annotate exports explicitly, split routers, use `satisfies` with named types.
- Deep conditional/recursive types and big unions.
- Duplicate copies of `@types/*` or `typescript` across workspaces — pin versions in one place (Bun `catalog:`).

**Use the native compiler (TypeScript 7) for type-checking — the single biggest typecheck speedup.**
Bun has no type checker: `bun run`/`bun build` strip types and never report type errors, and there is no `bun check`. So the faster option is TypeScript 7, the Go-native port of `tsc` (stable since July 2026; Microsoft reports roughly 8–12x faster full builds, lower memory, same type-checking semantics as TS 6.0). Details, aliasing and rollout: `references/typescript7-migration.md`. Summary:

1. Get on TS 6.0 first and fix deprecation errors — TS 7 turns deprecated flags/constructs into hard errors.
2. Simplest path (no tool in the repo imports the `typescript` JS API): `typescript@^7` in the Bun catalog; `check-types` stays `tsc --noEmit`.
3. If typescript-eslint, tsup/dts plugins, vue-tsc, ts-morph, Next.js type plugins etc. need the JS API (TS 7.0 ships no API; a new one is expected in 7.1): alias `typescript` to `npm:@typescript/typescript6` for those tools, and install TS 7 under another alias so `tsc` resolves to 7. Verify with `bunx tsc --version` and `bunx tsc6 --version`.
4. Run `tsc6` and `tsc` (7) side by side in CI for a week on a branch; diff the error output; then drop TS 6 from the check path.
5. Keep Turborepo caching on top: native tsc makes the *miss* cheap, Turbo makes the *hit* free. Do both.
6. Before TS 7 stable was available, the same binary was `tsgo` from `@typescript/native-preview`; use that only if you are pinned to an older setup.

**Choosing a type checker** (evidence ids refer to `references/benchmarks.md`; re-verify with Step 0):

| Option | What it is | Evidence | Use when |
|---|---|---|---|
| `tsc` 6 (JS) | Baseline | — | Only for API-dependent tools via the `typescript6` alias |
| `tsc` 7 (Go-native) | Official, stable, same semantics as 6.0 | `ts7-official` (vendor, high) | Default authoritative CI gate; biggest single win over TS 6 |
| `tsrs` (Oxc, Rust port of TS 7; `bun add -D tsrs`, `bun run tsrs`, `tsrs --noEmit`) | Faster, lower-memory checker; targets TS 7.1 beta/rc so diagnostics can differ | `vue-typecheck-bench` (reproducible: ~1.2–2.6x vs TS 7.1, ~0.3–0.4x memory), `tsrs-betterstack`, `tsrs-oxc-docs`, `viteplus-1-7-0` | Fast local/PR feedback and type-aware lint; run as a parity canary next to `tsc` 7 |
| `tsrs --fast` | Opt-in preset; may diverge from upstream behavior | `vue-typecheck-bench` (up to ~2x extra on one pipeline, ~1.07x on another) | Local loops only, never the sole CI gate |
| `vp check` / Oxlint `--type-aware --type-check` (Vite+) | Lint + format + typecheck in one pass, tsrs backend since Vite+ 1.7.0 | `viteplus-1-7-0` (vendor) | Repos already on Vite+/Oxlint; note it only checks files Oxlint lints, so keep `tsrs --noEmit`/`tsc --noEmit` for whole-project diagnostics |
| `ts-r`, `tsc-rs` | Different Rust projects (not Oxc's tsrs) | `ts-r-webb` (low) | Watch only |

Decision rules: (1) get from TS 6 to TS 7 first. (2) Add `tsrs` in parallel and compare diagnostics (file, line, code) on your repo; promote it to the gate only after parity holds across your packages and a few releases. (3) Never choose a checker from vendor numbers alone; run `scripts/local_bench.py`. (4) Keep Turborepo caching regardless: the same ledger shows runner swaps (Turbo vs vx/vite-task/Nx) change cached-run overhead by fractions of a second (`taskrunner-vx`, competitor-authored, low confidence), so cache hit rate matters far more than which runner you use.

**Lint/format**: ESLint with type-aware rules is often slower than `tsc`. Consider Biome or Oxlint for the bulk of rules, keeping typed ESLint rules only where needed. Run lint as a per-package cached task, not one root-level script, so it is cacheable and filterable.

## Step 4 — Run less

- **CI on PRs**: `turbo run build test lint check-types --affected` (needs git history: `fetch-depth: 0`, or at least the base branch fetched). Older equivalent: `--filter="...[origin/main]"`.
- **Local**: `turbo run dev --filter=@scope/web...` (the app plus its deps); `--filter=./apps/*`; `--filter=!@scope/docs`.
- **Parallelism**: `--concurrency=100%` on beefy CI; default is 10 tasks. On low-RAM runners, lower it — swap thrash is slower than queueing.
- **Task graph shape**: split large packages. A package that everything depends on invalidates the world on every edit. Move rarely-changing code (config, types, constants) away from frequently-changing code (UI, features).
- Use `^build` only where a dependency's *output* is needed. Over-broad `dependsOn` serializes the graph. Inspect with `turbo run build --graph` or `--dry=json`.
- `turbo.json` per package (`"extends": ["//"]`) for package-specific overrides instead of loosening the root config.

## Step 5 — Bun install and runtime

- Install-speed claims are mostly vendor/aggregator numbers (`bun-install-vendor`, `bun-install-agg`); after caching and `--frozen-lockfile`, installs are rarely the bottleneck, so measure before switching linker or package manager.
- `packageManager` in root `package.json` must be set (`"bun@<exact-version>"`) so Turborepo resolves the workspace and lockfile correctly. Verify your installed Turborepo version supports your Bun lockfile format (text `bun.lock` is the current default; legacy binary `bun.lockb` has weaker tooling support — migrate with `bun install --save-text-lockfile` on a current Bun).
- CI: `bun install --frozen-lockfile` (fails on drift, skips resolution work). Cache `~/.bun/install/cache` keyed on the lockfile hash. Use `oven-sh/setup-bun` with a pinned `bun-version` (read from `packageManager` or `.bun-version`).
- Use **catalogs** (`"catalog"` in root `package.json` workspaces config, `"dep": "catalog:"` in packages) to dedupe versions across the repo — fewer duplicate installs, one place to bump TypeScript/React.
- Use `workspace:*` for internal deps so Bun links instead of fetching.
- Consider `linker = "isolated"` (strict, pnpm-style) in `bunfig.toml` if phantom dependencies cause hash/cache surprises; `hoisted` is faster to install but leaks undeclared deps. Measure both on your repo.
- Run tools under Bun's runtime where they support it (`bun --bun run <script>` / `bunx --bun`) for faster startup; do not force it for tools that depend on Node-only internals.
- Prefer `bun test` over Jest/Vitest for pure-TS packages where compatibility allows; it needs no transpile step. Keep Vitest/Playwright where you need their features.
- Bundling libraries: `bun build` or `tsup`; run `tsc --emitDeclarationOnly` (or `isolatedDeclarations`) for types in parallel.
- Do not run `bun install` inside tasks. Install once at the root before `turbo run`.

## Step 6 — Docker and deployment

Use `turbo prune <app> --docker` to emit a minimal workspace: `out/json` (package.json files + lockfile) for the dependency layer and `out/full` for sources. Copy `out/json` first, `bun install --frozen-lockfile`, then copy `out/full` and build — so editing source doesn't invalidate the install layer. Use BuildKit cache mounts for `~/.bun/install/cache`. Details and a Dockerfile: `references/ci-docker.md`. Confirm your Turborepo version's `prune` support for the Bun lockfile before relying on it.

**Measuring TS 7:** `hyperfine 'bunx tsc6 --noEmit' 'bunx tsc --noEmit'` per package, plus a full `turbo run check-types --force`. Compare error output, not just time. TS 7 exposes checker/builder parallelism controls (see its docs / `tsc --help`); lower them on small CI runners if memory is tight.

## Step 7 — Verify and report

Re-run the Step 1 measurements and present a before/after table (cold and warm wall-clock, cache hit %, install time, slowest tasks, tsc time). State plainly which changes had no measurable effect and revert them — do not leave speculative config in place. Call out any correctness risks introduced (e.g. narrowed `inputs` that could cause stale cache hits; `skipLibCheck` hiding broken `.d.ts` in dependencies) and how they were mitigated.

## Output expectations

- Lead with the measured bottleneck, then ordered fixes with expected impact. No generic checklists unrelated to the numbers.
- Give exact diffs for `turbo.json`, `tsconfig`, `package.json`, CI YAML.
- Cite ledger ids and source types for any speedup claim; say 'reported by <source>' and name the baseline. Refresh the ledger per Step 0 when it is stale.
- Mark anything version-dependent ("Turborepo ≥ 2.x", "Bun ≥ 1.x", TS ≥ 5.5) and tell the user to confirm against their installed versions; when unsure of current behavior, check official docs (turborepo.com/docs, bun.sh/docs, typescriptlang.org/tsconfig) rather than guessing.
