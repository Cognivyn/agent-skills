# Benchmark evidence ledger

Generated from benchmarks.json (last full refresh 2026-12-13). Do not hand-edit; run `scripts/benchmark_ledger.py render`.

Evidence grades: **independent-reproducible** > third-party > vendor > competitor/aggregator. Published numbers are priors; your own measurements (scripts/local_bench.py) override them.

## install

### bun-install-vendor (vendor, confidence medium)
- **Claim:** Bun's own benchmark shows bun install 5-33x faster than npm/pnpm/yarn across six scenarios.
- **Numbers:** Next.js app, medians of 3, Linux x64: first install bun 1.41s vs npm 18.12s / pnpm 13.49s; CI no cache 951ms vs npm 4.92s / pnpm 11.69s; CI warm cache 210ms vs pnpm 1.92s / yarn 1.76s / npm 4.45s; reinstall no changes 12ms vs 211-400ms. Peak RAM 12MB vs pnpm 1.4GB (warm CI).
- **Source:** https://bun.sh/package-manager (published unknown (page lists bun v1.4, pnpm v11.21.0, npm v12.0.2); checked 2026-12-13; re-check after 60d)
- **Versions:** bun 1.4, pnpm 11.21.0, npm 12.0.2, yarn 1.22.22
- **Method:** Single Next.js app, defaults, medians of 3.
- **Caveats:** Vendor benchmark on a single app, not a large workspace; isolated vs hoisted linker not stated.
- **Decision impact:** Install speed is rarely the bottleneck after cache fixes; keep Bun installs with --frozen-lockfile and a restored cache.

### bun-install-agg (aggregator, confidence low)
- **Claim:** Aggregator articles report large monorepo gains for Bun but disagree on warm installs.
- **Numbers:** 800-dep monorepo cold (Techsy via tech-insider): npm 134.2s, yarn 52.3s, pnpm 28.6s, bun 4.8s; warm: bun 0.3s vs pnpm 1.8s. Another source (PkgPulse) lists warm bun ~0.8s vs pnpm ~0.76s. Aube (new PM) self-benchmark: CI warm cache aube 139ms, bun 416ms, pnpm 1.01s.
- **Source:** https://tech-insider.org/?p=18135 (published 2026-08; checked 2026-12-13; re-check after 60d)
- **Versions:** not captured
- **Method:** Secondary roundups; methods not verified.
- **Caveats:** Sources conflict on warm installs; Aube figures are by its own promoters.
- **Decision impact:** Do not quote these as fact; measure `bun install --frozen-lockfile` on your lockfile cold and warm.

## task-runner

### taskrunner-vx (competitor, confidence low)
- **Claim:** Competitor-authored benchmarks show Turborepo within ~0.1-0.9s of alternatives on cached runs and ~10-20% on cold runs; runner overhead is small next to task time and cache hit rate.
- **Numbers:** Turborepo restore 0.17-0.92s vs vx 0.15-0.45s on real repos (trpc, react-email, vercel/ai); cold trpc 9.29s vs 7.48s. Synthetic 3,270 tasks fully cached: Turbo 463ms, vx 393ms, Nx 6.45s (daemon off). Synthetic 9,603 tasks: Nx 25.96s no-change vs vx +958ms; Turborepo 2.11.7, Nx 23.3.0, vite-task 1.1.0.
- **Source:** https://dev.to/vzn-vx/vx-on-real-repos-wall-times-4odj (published 2026-10 (run dated 2026-10-09 in related post); checked 2026-12-13; re-check after 60d)
- **Versions:** Turborepo 2.9.14/2.10.12/2.11.7, Nx 23.x, vx, vite-task 1.1.0
- **Method:** vx authors' harness on repos converted to vx config; synthetic graphs with uniform task times.
- **Caveats:** Written by the vx author (a competing tool). Cold-run differences may reflect config/cache semantics, not runner speed.
- **Decision impact:** Do not migrate off Turborepo for runner speed. Fix hash stability, outputs, inputs, remote cache first.

## typecheck

### ts7-official (vendor, confidence high)
- **Claim:** TypeScript 7 (Go-native tsc) is ~8-12x faster than TS 6 on full builds, with 6-26% less memory.
- **Numbers:** vscode 125.7s->10.6s (11.9x); sentry 139.8->15.7s (8.9x); bluesky 24.3->2.8s (8.7x); playwright 12.8->1.47s (8.7x); tldraw 11.2->1.46s (7.7x). Slack CI typecheck ~7.5min->1.25min (reported by Microsoft).
- **Source:** https://devblogs.microsoft.com/typescript/announcing-typescript-7.0/ (published 2026-07-08; checked 2026-12-13; re-check after 120d)
- **Versions:** TypeScript 6.0 vs 7.0
- **Method:** Microsoft-run full builds on large OSS repos; customer figures are self-reported via Microsoft.
- **Caveats:** Vendor numbers. 7.0 ships no JS API (new API expected in 7.1). Deprecated TS 6 flags become hard errors.
- **Decision impact:** Moving check-types from TS 6 to TS 7 is the largest single typecheck win; do it before evaluating anything else.

### tsrs-betterstack (third-party, confidence medium)
- **Claim:** tsrs (Rust port of TS 7, from Oxc) was ~2.3x faster than tsgo/TS7 and ~23x faster than the JS compiler on the TypeScript repo (793 files, ~380k LOC) in one third-party comparison.
- **Numbers:** valid project: JS ~7s, Go ~0.7s, Rust ~0.3s; single error: 6.6/0.6/0.2s; broken central type: 13/2.2/0.5s; deep recursive type: 7/0.8/0.4s.
- **Source:** https://betterstack.com/community/guides/scaling-nodejs/typescript-rust-compiler/ (published 2026-11 (approx, ~33 days before check); checked 2026-12-13; re-check after 45d)
- **Versions:** not captured in snippet; verify in article
- **Method:** Single codebase (the TypeScript repo), four conditions; hardware/runs not captured.
- **Caveats:** Sub-second absolute numbers are sensitive to startup and noise; one project; tool versions unknown.
- **Decision impact:** tsrs vs TS 7 gain is real but should be validated on your repo; do not promise 2x+ without measuring.

### tsrs-oxc-docs (vendor, confidence medium)
- **Claim:** Oxc states tsrs-backed type-aware Oxlint ran up to 5x faster than with tsgolint v7.0.2007 and used ~70% less memory.
- **Numbers:** 'up to 5x' and '~70% less memory' vs tsgolint 7.0.2007. tsrs targets TypeScript 7.1 beta.
- **Source:** https://oxc.rs/docs/guide/usage/typechecker.html (published unknown; checked 2026-12-13; re-check after 45d)
- **Versions:** Oxlint >=1.92.0, tsrs (targets TS 7.1 beta), tsgolint 7.0.2007
- **Method:** Vendor benchmarks linked from docs; not independently reproduced here.
- **Caveats:** 'Up to' figure is a best case. Standalone `tsrs --noEmit` is recommended when CI needs diagnostics for every project file; `--fast` may diverge from upstream TS behavior; `tsrs --init` unsupported; legacy options like baseUrl need migration.
- **Decision impact:** Use tsrs first for lint+typecheck feedback loops; keep an authoritative tsc 7 gate until parity is proven on your repo.

### viteplus-1-7-0 (vendor, confidence medium)
- **Claim:** Vite+ 1.7.0 moved type-aware lint and type-check to tsrs, reporting 18-53% less time and about half the peak memory vs the previous backend on two projects.
- **Numbers:** Vite+ Full vp check 2.09->1.70s (-19%), 1.46->0.70GiB (-52%); vinext Full vp check 4.73->2.20s (-53%), 3.72->1.82GiB (-51%); vinext type-aware rules+typecheck 3.41->1.73s (-49%).
- **Source:** https://github.com/voidzero-dev/vite-plus/releases/tag/v1.7.0 (published 2026-11-16; checked 2026-12-13; re-check after 45d)
- **Versions:** vite-plus 1.7.0, tsrs targets TS 7.1.0-beta
- **Method:** Release-note benchmark on two projects (Vite+ itself, vinext).
- **Caveats:** Diagnostics can change vs previous backend; run `vp check --fix --continue-on-error` after upgrading. Gains are vs tsgolint-based backend, not vs tsc.
- **Decision impact:** If the repo already uses Vite+/Oxlint, upgrading gives a free speedup; otherwise adopt tsrs standalone.

### vue-typecheck-bench (independent-reproducible, confidence medium)
- **Claim:** Reproducible third-party Vue benchmark: tsrs is 1.2-2.6x faster than TS 7.1 beta in like-for-like lanes, ~4-20x faster than vue-tsc+TS6, and uses ~0.3-0.4x the memory.
- **Numbers:** 2,500 SFCs, median of 5 cold runs: Vize+tsrs 1.245s (20.3x vs vue-tsc), Vize+TS7.1 3.180s, Vue mapper+tsrs 5.957s (4.2x), Vue mapper+TS7.1 7.118s, vue-tsc+TS6 25.233s. tsrs --fast: Vize 0.610s (41x), Vue mapper 5.570s. Peak RSS: vue-tsc 3.68GiB, tsrs lanes 1.08-1.55GiB, TS7.1 2.65-2.81GiB.
- **Source:** https://github.com/MatesEngineer/vue-typecheck-benchmark (published 2026-12-07; checked 2026-12-13; re-check after 45d)
- **Versions:** tsrs 7.1.0-rc.1, TS 7.1.0-beta, vue-tsc 3.3.14 (TS 6.0.3), vize 0.857.0, Node 26.13.1
- **Method:** Apple M5 Pro 48GiB; no warmup, 5 fresh-process runs, commands rotated, exact diagnostic-parity gate on 12 seeded errors; no incremental/Vite+ cache.
- **Caveats:** Synthetic Vue corpus; Vue tooling is alpha/beta; --fast may diverge from TS behavior; other processes active during run.
- **Decision impact:** Versus TS 7 the tsrs gain is modest (~1.2x) to substantial (~2.6x) depending on pipeline; versus TS 6 it is large. Prioritize TS 6->7 first, tsrs second.

### ts-r-webb (vendor, confidence low)
- **Claim:** ts-r (Webb-Ventures, a different Rust project from tsrs) claims 2-7x faster type-checking than tsc 7 on its benchmark repos.
- **Numbers:** check-trpc 410ms vs 969ms (2.4x); check-date-fns 889ms vs 1.76s (2.0x); check-rxjs 980ms vs 6.53s (6.7x). 13% of conformance tests still differ.
- **Source:** https://github.com/Webb-Ventures/typescript-rust (published unknown; checked 2026-12-13; re-check after 45d)
- **Versions:** unknown
- **Method:** Project README benchmark.
- **Caveats:** Preview status; NOT the same as Oxc's tsrs. Naming collision risk (also tsc-rs by benfavre).
- **Decision impact:** Watch only. Do not recommend for CI gating.

## Changelog

- 2026-12-13: Initial ledger from web research: TS7 release, tsrs (Oxc), Vite+ 1.7.0, Vue typecheck benchmark, Bun install benchmarks, task-runner comparisons.
