# bun-turbo-perf

Diagnose and speed up a TypeScript monorepo that uses Bun workspaces and Turborepo — slow installs, slow builds, low cache hit rate, slow `tsc`/typecheck, choosing a faster type checker (TypeScript 7 / tsgo / tsrs / Oxlint / Vite+ `vp check`), slow lint/test, slow CI, and bloated Docker images.

## Use it when

Ask an agent to **speed up a Bun + Turborepo monorepo**, **fix low Turborepo cache hit rate**, **make typecheck faster**, **decide between tsc 7, tsrs, or Vite+ for type checking**, **set up remote caching**, **speed up CI for a monorepo**, or **shrink a Docker image built from a Bun workspace**. Also use it when scaffolding a new Bun + Turborepo + TypeScript monorepo that should be fast from the start.

## Approach

Measure first, then fix in order of leverage:

1. **Evidence ledger** — `scripts/benchmark_ledger.py stale` checks whether published speedup claims are still fresh before any tool recommendation.
2. **Measure** — `scripts/audit_monorepo.py` audits static config; `turbo run --summarize` / `--dry=json` / `--profile` and `scripts/local_bench.py` produce the baseline numbers every recommendation must move.
3. **Cache correctness** — declared `outputs`, narrowed `inputs`, correct `env`/`passThroughEnv`, trimmed `globalDependencies`, deterministic builds, remote cache. The biggest lever in most repos.
4. **Cheap TypeScript** — JIT vs compiled vs project-references package strategy, `transit`-based `check-types` that doesn't wait on `^build`, tsconfig flags (`skipLibCheck`, `isolatedDeclarations`, `moduleResolution: bundler`), and TypeScript 7 (Go-native `tsc`) as the default fast checker with `tsrs`/`vp check` as measured alternatives.
5. **Run less** — `--affected`/`--filter` in CI, sane `--concurrency`, a task graph that doesn't serialize unnecessarily.
6. **Bun install/runtime** — `--frozen-lockfile`, bun cache in CI, catalogs, `workspace:*`, measured linker choice.
7. **Docker** — `turbo prune --docker` with correct layer ordering and BuildKit cache mounts.

## Safety & honesty rules

- Published benchmarks are priors, not proof — local measurement always overrides them, and every speedup claim cites a ledger id and source type.
- Verify before/after and report which changes had no measurable effect; revert speculative config.
- Mark version-dependent behavior (Turborepo 2.x, Bun, TS 5.5+/7) and confirm against installed versions.

## Contents

- [`SKILL.md`](../../../bun-turbo-perf/SKILL.md) — authoritative workflow
- `references/` — benchmark ledger (`benchmarks.md`/`.json`), type checker migration notes, turbo.json templates, CI/Docker guide, self-improvement protocol
- `scripts/` — `audit_monorepo.py` (static audit), `benchmark_ledger.py` (evidence ledger), `local_bench.py` (local A/B timing)
