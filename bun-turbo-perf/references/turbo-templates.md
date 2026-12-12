# Templates (verify against your installed Turborepo/Bun versions)

## Root package.json
```json
{
  "private": true,
  "packageManager": "bun@1.3.0",
  "workspaces": {
    "packages": ["apps/*", "packages/*", "tooling/*"],
    "catalog": {
      "typescript": "^5.9.0",
      "react": "^19.0.0"
    }
  },
  "scripts": {
    "build": "turbo run build",
    "check-types": "turbo run check-types",
    "lint": "turbo run lint",
    "test": "turbo run test",
    "dev": "turbo run dev"
  },
  "devDependencies": { "turbo": "^2", "typescript": "catalog:" }
}
```
Pin `bun@` to the exact version you run (`bun --version`). Per-package: `"typescript": "catalog:"`, internal deps `"@scope/ui": "workspace:*"`.

## turbo.json (fast defaults)
```jsonc
{
  "$schema": "https://turborepo.com/schema.json",
  "envMode": "strict",
  "globalDependencies": [],          // keep empty unless truly global
  "globalEnv": [],
  "tasks": {
    "transit": { "dependsOn": ["^transit"] },

    "build": {
      "dependsOn": ["^build"],
      "inputs": ["$TURBO_DEFAULT$", "!**/*.md", "!**/*.test.*", "!**/*.stories.*"],
      "outputs": ["dist/**", ".next/**", "!.next/cache/**"],
      "env": ["NODE_ENV"]            // only vars that change the output
    },

    "check-types": {
      "dependsOn": ["transit"],
      "inputs": ["$TURBO_DEFAULT$", "!**/*.md"],
      "outputs": [".cache/tsbuildinfo"]   // matches tsBuildInfoFile
    },

    "lint": {
      "dependsOn": ["transit"],
      "inputs": ["$TURBO_DEFAULT$", "!**/*.md"]
    },

    "test": {
      "dependsOn": ["transit"],
      "inputs": ["$TURBO_DEFAULT$"],
      "outputs": ["coverage/**"]
    },

    "dev": { "cache": false, "persistent": true }
  }
}
```
Notes: `lint`/`test` use `transit` so they don't wait on builds (valid for JIT packages and source-level tests). If a test needs a built artifact from a dependency, use `"dependsOn": ["^build"]` for that task only.

Root-level one-off tasks: `"//#format": { "cache": true, "inputs": ["**/*.{ts,tsx,json,md}"] }`.

Package override (`packages/foo/turbo.json`):
```json
{ "extends": ["//"], "tasks": { "build": { "outputs": ["dist/**", "generated/**"] } } }
```

## Shared tsconfig (tooling/typescript/base.json)
```json
{
  "$schema": "https://json.schemastore.org/tsconfig",
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023"],
    "module": "Preserve",
    "moduleResolution": "bundler",
    "strict": true,
    "skipLibCheck": true,
    "isolatedModules": true,
    "verbatimModuleSyntax": true,
    "resolveJsonModule": true,
    "noUncheckedIndexedAccess": true,
    "incremental": true,
    "tsBuildInfoFile": ".cache/tsbuildinfo",
    "noEmit": true
  }
}
```
Library override: `"noEmit": false, "emitDeclarationOnly": true, "declaration": true, "isolatedDeclarations": true, "outDir": "dist"`.

## JIT internal package (package.json)
```json
{
  "name": "@scope/utils",
  "type": "module",
  "exports": { ".": "./src/index.ts", "./date": "./src/date.ts" },
  "scripts": { "check-types": "tsc --noEmit", "lint": "biome check .", "test": "bun test" }
}
```
Expose subpath exports instead of one barrel `index.ts`.

## Compiled internal package (package.json)
```json
{
  "name": "@scope/core",
  "type": "module",
  "exports": { ".": { "types": "./dist/index.d.ts", "default": "./dist/index.js" } },
  "files": ["dist"],
  "scripts": {
    "build": "bun build src/index.ts --outdir dist --target node --packages external && tsc --emitDeclarationOnly --declaration --outDir dist",
    "check-types": "tsc --noEmit"
  }
}
```
For compiled packages, `check-types` in consumers needs `^build` (or an exports condition pointing to source in dev).
