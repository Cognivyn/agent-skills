# CI and Docker (verify against your versions)

## GitHub Actions
```yaml
name: ci
on: { pull_request: {}, push: { branches: [main] } }
concurrency: { group: ci-${{ github.ref }}, cancel-in-progress: true }
env:
  TURBO_TOKEN: ${{ secrets.TURBO_TOKEN }}
  TURBO_TEAM: ${{ vars.TURBO_TEAM }}
jobs:
  ci:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }          # required for --affected
      - uses: oven-sh/setup-bun@v2
        with: { bun-version-file: package.json }   # reads packageManager; else pin bun-version
      - uses: actions/cache@v4
        with:
          path: ~/.bun/install/cache
          key: bun-${{ runner.os }}-${{ hashFiles('bun.lock') }}
          restore-keys: bun-${{ runner.os }}-
      - run: bun install --frozen-lockfile
      - run: bunx turbo run build check-types lint test --affected
```
Add `--summarize` and upload `.turbo/runs` as an artifact when debugging cache misses. For pushes to `main`, drop `--affected` (or keep it with a correct base) so main always warms the remote cache for PRs.

## Dockerfile with turbo prune
```dockerfile
# syntax=docker/dockerfile:1.7
FROM oven/bun:1 AS pruner
WORKDIR /app
COPY . .
RUN bunx turbo prune @scope/api --docker

FROM oven/bun:1 AS builder
WORKDIR /app
COPY --from=pruner /app/out/json/ .
RUN --mount=type=cache,target=/root/.bun/install/cache \
    bun install --frozen-lockfile
COPY --from=pruner /app/out/full/ .
ARG TURBO_TOKEN
ARG TURBO_TEAM
RUN bunx turbo run build --filter=@scope/api

FROM oven/bun:1-slim AS runner
WORKDIR /app
COPY --from=builder /app/apps/api/dist ./dist
USER bun
CMD ["bun", "dist/index.js"]
```
- Pass `TURBO_TOKEN` as a BuildKit secret in real pipelines instead of a build arg.
- Keep `.dockerignore`: `node_modules`, `.turbo`, `**/dist`, `.git`.
- If `turbo prune` does not support your lockfile format in your Turborepo version, copy all `package.json` files + lockfile manually for the install layer.
