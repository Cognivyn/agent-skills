#!/usr/bin/env python3
"""Static audit of a Bun + Turborepo + TypeScript monorepo for performance pitfalls.
Usage: audit_monorepo.py [repo-root]    Exit code 0 always; prints findings by severity."""
import json, re, sys, glob, os
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
F = []  # (severity, area, message)
def add(sev, area, msg): F.append((sev, area, msg))

def jload(p):
    try:
        t = Path(p).read_text()
        t = re.sub(r'(?m)^\s*//.*$', '', t)                 # line comments
        t = re.sub(r'(?<![:"\w])//[^\n"]*$', '', t, flags=re.M)
        t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)         # block comments
        t = re.sub(r',(\s*[}\]])', r'\1', t)                # trailing commas
        return json.loads(t)
    except Exception as e:
        return None

pkg = jload(root / "package.json")
if not pkg: sys.exit(f"No readable package.json in {root}")

# --- Bun / workspace ---
pm = pkg.get("packageManager", "")
if not pm.startswith("bun@"): add("HIGH", "bun", f'packageManager is "{pm or "unset"}"; set "bun@<exact-version>" so Turborepo resolves the workspace/lockfile.')
elif not re.match(r"bun@\d+\.\d+\.\d+$", pm): add("LOW", "bun", f"packageManager {pm} is not an exact version.")
if (root / "bun.lockb").exists() and not (root / "bun.lock").exists():
    add("MED", "bun", "Binary bun.lockb found; migrate to text bun.lock (bun install --save-text-lockfile) for better tooling/prune support.")
if not (root / "bun.lock").exists() and not (root / "bun.lockb").exists(): add("HIGH", "bun", "No Bun lockfile found.")
ws = pkg.get("workspaces")
wsl = ws.get("packages", []) if isinstance(ws, dict) else (ws or [])
if not wsl: add("HIGH", "bun", "No workspaces defined in root package.json.")
has_catalog = isinstance(ws, dict) and ("catalog" in ws or "catalogs" in ws) or "catalog" in pkg
pkg_files = []
for pat in wsl:
    pkg_files += [Path(p) for p in glob.glob(str(root / pat / "package.json"))]
pkg_files = [p for p in pkg_files if "node_modules" not in p.parts]
print(f"Workspaces: {len(pkg_files)} packages")

# version drift across packages
vers = {}
for p in pkg_files + [root / "package.json"]:
    j = jload(p) or {}
    for sect in ("dependencies", "devDependencies", "peerDependencies"):
        for n, v in (j.get(sect) or {}).items():
            if not v.startswith(("workspace:", "catalog:")): vers.setdefault(n, set()).add(v)
drift = {n: v for n, v in vers.items() if len(v) > 1}
if drift:
    top = ", ".join(f"{n} ({len(v)} versions)" for n, v in sorted(drift.items(), key=lambda x: -len(x[1]))[:6])
    add("MED", "bun", f"{len(drift)} deps have mismatched versions across workspaces: {top}." + ("" if has_catalog else " Use Bun catalogs to dedupe."))
if not has_catalog and len(pkg_files) > 3: add("LOW", "bun", "No catalog configured in root workspaces.")

# --- turbo.json ---
tj = jload(root / "turbo.json")
if tj is None: add("HIGH", "turbo", "turbo.json missing or unparseable.")
else:
    if "pipeline" in tj: add("HIGH", "turbo", '"pipeline" is the Turborepo 1.x key; Turborepo 2 uses "tasks".')
    tasks = tj.get("tasks", tj.get("pipeline", {}))
    for g in tj.get("globalDependencies", []):
        sev = "HIGH" if re.search(r"\.env|lock", g) else "MED"
        add(sev, "turbo", f'globalDependencies has "{g}": invalidates every task in every package. Prefer per-task inputs.')
    if tj.get("globalEnv"): add("LOW", "turbo", f'globalEnv {tj["globalEnv"]} busts all caches when any changes; confirm each is needed globally.')
    for e in (tj.get("globalEnv", []) + [x for t in tasks.values() for x in t.get("env", [])]):
        if e in ("CI", "USER", "HOME", "PWD", "PATH", "TERM"): add("HIGH", "turbo", f'env "{e}" differs per machine and will destroy cache hits.')
    if tj.get("envMode") == "loose": add("MED", "turbo", 'envMode "loose" hides undeclared env deps (stale cache risk).')
    for name, t in tasks.items():
        base = name.split("#")[-1]
        dep = t.get("dependsOn", [])
        if t.get("cache") is False and not t.get("persistent") and base not in ("dev", "start", "clean"):
            add("MED", "turbo", f'Task "{name}" has cache:false; confirm it is intentionally uncached.')
        if re.search(r"build|compile|bundle", base) and not t.get("outputs") and t.get("cache", True):
            add("HIGH", "turbo", f'Task "{name}" has no "outputs": cache hits will restore nothing.')
        if re.search(r"type|tsc", base) and "^build" in dep:
            add("HIGH", "turbo", f'"{name}" dependsOn ^build: typecheck waits on builds. Use a "transit" node (dependsOn ["^transit"]) unless packages need built .d.ts.')
        if re.search(r"lint|test", base) and "^build" in dep:
            add("MED", "turbo", f'"{name}" dependsOn ^build: confirm dependencies\' built output is truly required.')
        if base == "dev" and not t.get("persistent"): add("MED", "turbo", '"dev" task should set persistent:true and cache:false.')
        if "inputs" not in t and re.search(r"build|test|lint|type", base):
            add("LOW", "turbo", f'Task "{name}" has no "inputs"; doc/story/test edits will invalidate it.')
gi = root / ".gitignore"
if not gi.exists() or ".turbo" not in gi.read_text(): add("LOW", "turbo", ".turbo is not in .gitignore.")

# --- TypeScript ---
tscfgs = [p for p in root.rglob("tsconfig*.json") if "node_modules" not in p.parts and "dist" not in p.parts]
flags = {"skipLibCheck": 0, "incremental": 0, "isolatedModules": 0}
paths_use, bundler, composite, n = 0, 0, 0, len(tscfgs)
for p in tscfgs:
    co = (jload(p) or {}).get("compilerOptions", {})
    for k in flags:
        if co.get(k) is True: flags[k] += 1
    if co.get("paths"): paths_use += 1
    if str(co.get("moduleResolution", "")).lower() == "bundler": bundler += 1
    if co.get("composite"): composite += 1
txt = " ".join((jload(p) or {}).get("extends", "") if isinstance((jload(p) or {}).get("extends", ""), str) else "" for p in tscfgs)
print(f"tsconfig files: {n}")
if n:
    if flags["skipLibCheck"] == 0: add("HIGH", "ts", "skipLibCheck is not enabled in any tsconfig (verify it isn't inherited from an extended package config).")
    if flags["incremental"] == 0 and composite == 0: add("MED", "ts", "No incremental/composite builds; set incremental + tsBuildInfoFile and add it to task outputs.")
    if flags["isolatedModules"] == 0: add("MED", "ts", "isolatedModules not set; needed for fast per-file transpilers.")
    if paths_use: add("MED", "ts", f'{paths_use} tsconfig(s) use "paths". Prefer workspace deps + package "exports".')
    if composite and tj and tj.get("tasks"): add("LOW", "ts", f"{composite} tsconfig(s) use composite/project references alongside Turborepo; confirm both are needed.")


# TypeScript version
ts_specs = {v for p in pkg_files + [root / "package.json"] for sect in ("dependencies", "devDependencies")
            for n_, v in ((jload(p) or {}).get(sect) or {}).items() if n_ == "typescript"}
cat = (ws.get("catalog", {}) if isinstance(ws, dict) else {}) or pkg.get("catalog", {})
if "typescript" in cat: ts_specs.add(cat["typescript"])
def _major(v):
    m = re.search(r"(\d+)\.\d+", v); return int(m.group(1)) if m else None
if ts_specs and all((_major(v) or 0) < 7 and "native" not in v for v in ts_specs):
    add("HIGH", "ts", f"TypeScript {sorted(ts_specs)} is the JS compiler. TypeScript 7 (native) is ~8-12x faster for type-checking; Bun does not type-check. See references/typescript7-migration.md.")
if any("native-preview" in str(v) for v in [pkg.get("devDependencies", {}), cat]):
    add("LOW", "ts", "@typescript/native-preview in use; TS 7 stable ships under the 'typescript' package.")

# fast-checker adoption hint
alldeps = " ".join(json.dumps(jload(p) or {}) for p in pkg_files + [root / "package.json"])
if '"tsrs"' not in alldeps and '"vite-plus"' not in alldeps and '"oxlint"' not in alldeps:
    add("LOW", "ts", "No tsrs/Oxlint/Vite+ found. After moving to TypeScript 7, consider tsrs as a parity-checked fast checker (see references/benchmarks.md; measure with scripts/local_bench.py).")
try:
    import subprocess, sys as _s
    led = Path(__file__).resolve().parent / "benchmark_ledger.py"
    out = subprocess.run([_s.executable, str(led), "stale"], capture_output=True, text=True).stdout.strip().splitlines()
    st = [l for l in out if l.startswith("STALE")]
    if st: add("LOW", "skill", f"{len(st)} benchmark ledger entries are stale; refresh per references/self-improvement.md before quoting speedups.")
except Exception: pass

# barrel files
barrels = []
for p in root.rglob("index.ts*"):
    if any(x in p.parts for x in ("node_modules", "dist", ".next", ".turbo")): continue
    try: lines = [l for l in p.read_text().splitlines() if l.strip() and not l.strip().startswith("//")]
    except Exception: continue
    if len(lines) >= 5 and sum(l.lstrip().startswith("export *") for l in lines) / len(lines) > 0.8: barrels.append(p)
if barrels: add("MED", "ts", f"{len(barrels)} barrel index files (export * heavy), e.g. {barrels[0].relative_to(root)}. Large barrels inflate tsc/bundler graph.")

# workspace protocol
bad = []
names = {(jload(p) or {}).get("name") for p in pkg_files}
for p in pkg_files:
    j = jload(p) or {}
    for sect in ("dependencies", "devDependencies"):
        for n_, v in (j.get(sect) or {}).items():
            if n_ in names and not v.startswith("workspace:"): bad.append(f"{j.get('name')}->{n_}")
if bad: add("MED", "bun", f'Internal deps without workspace: protocol: {", ".join(bad[:5])}.')

order = {"HIGH": 0, "MED": 1, "LOW": 2}
print()
if not F: print("No static issues found. Measure with: turbo run build --summarize --profile=profile.json")
for sev, area, msg in sorted(F, key=lambda x: order[x[0]]): print(f"[{sev:4}] {area:5} {msg}")
print(f"\n{len(F)} finding(s). Static checks only; confirm impact with timings (turbo --summarize, tsc --extendedDiagnostics).")
