# Moving type-checking from TypeScript 6 `tsc` to TypeScript 7 (native)

Facts (from Microsoft's TypeScript 7.0 announcement, July 2026 — re-check the docs for your version):
- TS 7 is a native (Go) port: shared-memory parallelism, reported ~8–12x faster full builds on large OSS repos (e.g. vscode 125.7s → 10.6s), 6–26% less memory.
- Same type-checking behavior as TS 6.0, but flags/constructs deprecated in 6.0 are hard errors in 7.0.
- Installed as the normal `typescript` package; binary is `tsc`. Early/preview releases used `@typescript/native-preview` + `tsgo`.
- **No programmatic API in 7.0** (new API expected in 7.1). Tools that `import "typescript"` need the 6.x compatibility package `@typescript/typescript6` (binary `tsc6`).
- Bun does not type-check at all. There is no `bun check`; Bun only strips types.

## Rollout

1. **On TS 6.0 first.** Remove `ignoreDeprecations`, fix every deprecation error. This is most of the migration work.
2. **Decide: single or dual install.**
   - *Single* — nothing in the repo needs the TS JS API: 
     ```json
     // root package.json workspaces.catalog
     "typescript": "^7.0.2"
     ```
   - *Dual* — typescript-eslint, tsup/rollup-plugin-dts, vue-tsc, ts-morph, framework plugins, etc. still need the API:
     ```json
     "devDependencies": {
       "typescript": "npm:@typescript/typescript6@^6.0.2",
       "@typescript/native": "npm:typescript@^7.0.2"
     }
     ```
     Then `bunx tsc --version` should print 7.x and `bunx tsc6 --version` 6.x. If `tsc` resolves to the wrong one with Bun's linker, call the binary explicitly from the aliased package or add scripts: `"check-types": "tsc --noEmit"`, `"check-types:ts6": "tsc6 --noEmit"`.
3. **Canary in CI**: add a non-blocking job running `tsc6 --noEmit` vs `tsc --noEmit` per package; diff errors. Switch `check-types` to TS 7 when clean; keep TS 6 only for API-dependent tools.
4. **Editor**: use the TypeScript 7 / native language-server extension; check any editor plugin dependencies.
5. **Turborepo**: no config change needed, but typescript version changes the hash through the lockfile, so expect one full cold run. Keep `outputs` for tsbuildinfo only if you still emit it.

## Package scripts
```json
{ "scripts": { "check-types": "tsc --noEmit" } }
```
Declaration emit for libraries: confirm `tsc --emitDeclarationOnly` behavior and `isolatedDeclarations` support on 7 before relying on them; fall back to `tsc6` for `.d.ts` emit if a bundler plugin needs the old API.

## Risks / things to verify
- Plugins and custom transformers (TS language-service plugins, `ts-patch`, Next/Vue/Svelte/Astro type plugins) may not work under 7.0.
- Any script importing `typescript` directly breaks unless it uses the TS 6 alias.
- Project-reference (`tsc -b`) behavior and incremental flags: re-measure.
- Report error-set differences honestly; "same semantics" is the vendor claim, so verify on your repo.

## Adding tsrs (Oxc's Rust port of TS 7) as a fast checker
- Install: `bun add -D tsrs`; run `bun run tsrs --noEmit` (or `bunx tsrs --noEmit`). `tsrs --init` is currently unsupported. Editor: `"js/ts.tsdk.path": "./node_modules/tsrs/tsdk"`.
- tsrs targets TypeScript 7.1 beta/rc, so diagnostics can differ from stable 7.0; compare against `tsc` at the commit shown by `bunx tsrs --version`.
- Legacy options removed in TS 7 (e.g. `baseUrl`) must be migrated first.
- Oxlint >= 1.92 uses tsrs automatically for type-aware lint when installed; `oxlint --type-aware --type-check` reports compiler diagnostics only for files Oxlint lints, so keep a whole-project `tsrs --noEmit`/`tsc --noEmit` in CI.
- `--fast` is opt-in and may diverge from upstream; use locally, not as the only gate.
- Rollout: parity canary job (`tsc` vs `tsrs`, diff file/line/code per package) → promote tsrs to PR feedback → keep `tsc` 7 as the release gate until diffs stay empty. See ledger ids `vue-typecheck-bench`, `tsrs-oxc-docs`, `viteplus-1-7-0`.
