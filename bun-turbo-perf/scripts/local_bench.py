#!/usr/bin/env python3
"""Measure commands on THIS repo (published benchmarks are priors; this is the evidence that decides).
Usage: local_bench.py [--cwd DIR] [--runs 5] [--warmup 1] [--out .perf/local-bench.json] [--label NAME] -- "cmd A" "cmd B" ...
Prints median/min/max and speedup vs the first command; appends results to the JSON file so before/after can be compared.
Exit codes of commands are recorded; a non-zero exit is reported, not hidden (type errors are expected to exit 1 -- compare diagnostics separately).
Example: local_bench.py --runs 5 -- "bunx tsc6 --noEmit" "bunx tsc --noEmit" "bunx tsrs --noEmit" "bunx tsrs --noEmit --fast"
Tip: also run `turbo run build --force` vs a warm run to separate compute cost from cache effectiveness."""
import argparse, json, statistics, subprocess, time, datetime, os, shutil
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--cwd", default="."); ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--warmup", type=int, default=1); ap.add_argument("--out", default=".perf/local-bench.json"); ap.add_argument("--label", default="")
ap.add_argument("cmds", nargs="+"); a = ap.parse_args()
res = []
for c in a.cmds:
    codes, ts = set(), []
    for i in range(a.warmup + a.runs):
        t = time.perf_counter(); r = subprocess.run(c, shell=True, cwd=a.cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dt = time.perf_counter() - t; codes.add(r.returncode)
        if i >= a.warmup: ts.append(dt)
    res.append(dict(cmd=c, median=statistics.median(ts), min=min(ts), max=max(ts), runs=ts, exit_codes=sorted(codes)))
base = res[0]["median"]
print(f"{'median':>8} {'min':>8} {'max':>8} {'vs 1st':>7}  exit  command")
for r in res: print(f"{r['median']:8.3f} {r['min']:8.3f} {r['max']:8.3f} {base / r['median']:6.2f}x  {','.join(map(str, r['exit_codes'])):4}  {r['cmd']}")
out = Path(a.cwd) / a.out; out.parent.mkdir(parents=True, exist_ok=True)
hist = json.loads(out.read_text()) if out.exists() else []
hist.append(dict(date=datetime.datetime.now().isoformat(timespec="seconds"), label=a.label, cpus=os.cpu_count(), results=res)); out.write_text(json.dumps(hist, indent=1))
print(f"appended to {out}  (cache is NOT cleared between runs; warmup={a.warmup}, runs={a.runs})")
