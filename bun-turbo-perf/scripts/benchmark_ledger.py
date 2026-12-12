#!/usr/bin/env python3
"""Manage references/benchmarks.json, the evidence ledger behind this skill's tool recommendations.
  stale [--days N]   list entries past their ttl_days (or older than N days)
  lint               validate required fields / enums; exit 1 on problems
  render             regenerate references/benchmarks.md from the JSON
  add '<json>'       append or replace (by id) an entry, stamp changelog; use --note "why"
  list               one line per entry
Dates are ISO (YYYY-MM-DD). Never edit numbers by hand in benchmarks.md; edit the JSON then run render."""
import json, sys, datetime, argparse
from pathlib import Path
P = Path(__file__).resolve().parent.parent / "references"
J, M = P / "benchmarks.json", P / "benchmarks.md"
REQ = ["id","topic","claim","metrics","source_url","source_type","published","checked","ttl_days","versions","method","caveats","confidence","decision_impact"]
ST = {"vendor","third-party","independent-reproducible","competitor","aggregator"}
CF = {"high","medium","low"}
today = lambda: datetime.date.today().isoformat()
load = lambda: json.loads(J.read_text())
def save(d): J.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")

def stale(d, days=None):
    t = datetime.date.fromisoformat(today()); out = []
    for e in d["entries"]:
        age = (t - datetime.date.fromisoformat(e["checked"])).days
        lim = days if days is not None else e["ttl_days"]
        if age > lim: out.append((e["id"], age, lim, e["topic"]))
    return out

def lint(d):
    errs = []; ids = set()
    for e in d["entries"]:
        for k in REQ:
            if k not in e or e[k] in ("", None): errs.append(f'{e.get("id","?")}: missing {k}')
        if e.get("id") in ids: errs.append(f'duplicate id {e["id"]}')
        ids.add(e.get("id"))
        if e.get("source_type") not in ST: errs.append(f'{e.get("id")}: source_type must be one of {sorted(ST)}')
        if e.get("confidence") not in CF: errs.append(f'{e.get("id")}: confidence must be one of {sorted(CF)}')
        if not str(e.get("source_url","")).startswith("http"): errs.append(f'{e.get("id")}: source_url must be http(s)')
        # evidence rule: a single vendor/competitor/aggregator source cannot be high confidence
        if e.get("confidence") == "high" and e.get("source_type") in {"competitor","aggregator"}: errs.append(f'{e.get("id")}: {e["source_type"]} source cannot be high confidence')
        try: datetime.date.fromisoformat(e["checked"])
        except Exception: errs.append(f'{e.get("id")}: checked must be YYYY-MM-DD')
    return errs

def render(d):
    L = ["# Benchmark evidence ledger", "", f"Generated from benchmarks.json (last full refresh {d['last_full_refresh']}). Do not hand-edit; run `scripts/benchmark_ledger.py render`.", "",
         "Evidence grades: **independent-reproducible** > third-party > vendor > competitor/aggregator. Published numbers are priors; your own measurements (scripts/local_bench.py) override them.", ""]
    for topic in sorted({e["topic"] for e in d["entries"]}):
        L += [f"## {topic}", ""]
        for e in [x for x in d["entries"] if x["topic"] == topic]:
            L += [f"### {e['id']} ({e['source_type']}, confidence {e['confidence']})", f"- **Claim:** {e['claim']}", f"- **Numbers:** {e['metrics']}",
                  f"- **Source:** {e['source_url']} (published {e['published']}; checked {e['checked']}; re-check after {e['ttl_days']}d)",
                  f"- **Versions:** {e['versions']}", f"- **Method:** {e['method']}", f"- **Caveats:** {e['caveats']}", f"- **Decision impact:** {e['decision_impact']}", ""]
    L += ["## Changelog", ""] + [f"- {c['date']}: {c['note']}" for c in d["changelog"]]
    return "\n".join(L) + "\n"

ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["stale","lint","render","add","list"]); ap.add_argument("arg", nargs="?")
ap.add_argument("--days", type=int); ap.add_argument("--note", default="entry added/updated")
a = ap.parse_args(); d = load()
if a.cmd == "stale":
    s = stale(d, a.days)
    for i, age, lim, t in s: print(f"STALE {i} [{t}] checked {age}d ago (limit {lim}d)")
    print(f"{len(s)} stale of {len(d['entries'])}"); sys.exit(0)
if a.cmd == "list":
    for e in d["entries"]: print(f"{e['id']:22} {e['topic']:12} {e['source_type']:25} {e['confidence']:6} checked {e['checked']}")
elif a.cmd == "lint":
    errs = lint(d); print("\n".join(errs) or "ledger OK"); sys.exit(1 if errs else 0)
elif a.cmd == "render":
    M.write_text(render(d)); print(f"wrote {M}")
elif a.cmd == "add":
    e = json.loads(a.arg); d["entries"] = [x for x in d["entries"] if x["id"] != e["id"]] + [e]
    errs = lint(d)
    if errs: print("\n".join(errs)); sys.exit(1)
    d["last_full_refresh"] = max(d["last_full_refresh"], e["checked"]); d["changelog"].append({"date": today(), "note": f'{e["id"]}: {a.note}'})
    save(d); M.write_text(render(d)); print("saved + rendered")
