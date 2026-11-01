#!/usr/bin/env python3
"""Compare the F3 search's reruns with the 10-30 gauntlet grid: every baseline row (all views) and the E/ECodec DE rows of
the control jobs. Fields compared: encoded bytes, sizes, margins, find flags, params, vector, and every score/gain key
present in both rows (the new rows add zensim-f3 keys). Also builds COMBINED/ for trade_gate: grid ledgers (symlinked)
plus the new jobs' DE rows aimed at zensim-f3 / zensim-f3-codec only, so no E/ECodec cell is counted twice.
usage: compare_control.py NEW_ASSEMBLED GRID_ASSEMBLED COMBINED_OUT REPORT.json
The new targets are F3 below (the 2026-11-01 search); edit it for another search."""
import ast, json, sys
from pathlib import Path
new, grid, comb, report = map(Path, sys.argv[1:5])
F3 = {"zensim-f3", "zensim-f3-codec"}

def parse(v):
    return ast.literal_eval(v) if isinstance(v, str) and v[:1] in "{[" else v

def rows(p):
    for l in open(p):
        yield json.loads(l)

def bkey(r): return (r["view"], r["codec_family"], r["quality"], r["file"])
def dkey(r): return (r["view"], r["trade_family"], r["target"], r["arm"], r["index"])
FIELDS = ("encoded_sha256", "bytes", "bpp", "find", "legacy_find", "margin", "legacy_margin", "margins", "params", "vector",
          "source", "partition", "unique_in_arm")

def diff(a, b):
    out = [f for f in FIELDS if (f in a or f in b) and parse(a.get(f)) != parse(b.get(f))]
    for f in ("scores", "gain"):
        sa, sb = parse(a.get(f)) or {}, parse(b.get(f)) or {}
        shared = set(sa) & set(sb)
        if set(sa) - set(sb) - {k for k in sa if "f3" in k}: out.append(f + ":keys")
        out += [f"{f}:{k}" for k in shared if sa[k] != sb[k]]
    return out

gb, gd = {}, {}
for d in sorted(grid.iterdir()):
    if not (d / "ledger.jsonl").exists(): continue
    for r in rows(d / "ledger.jsonl"):
        if r.get("kind") == "baseline": gb[bkey(r)] = r
        elif r.get("kind") == "de" and r["target"] in ("zensim-e", "zensim-e-codec"): gd[dkey(r)] = r
comb.mkdir(parents=True, exist_ok=False)
for d in sorted(grid.iterdir()):
    if (d / "ledger.jsonl").exists():
        (comb / f"grid__{d.name}").mkdir(); (comb / f"grid__{d.name}" / "ledger.jsonl").symlink_to(d / "ledger.jsonl")
st = dict(baseline_new=0, baseline_matched=0, baseline_differ=0, baseline_missing_in_grid=0, control_de_new=0,
          control_de_matched=0, control_de_differ=0, control_de_missing_in_grid=0, f3_de_rows=0, examples=[])
seen_b = set()
for d in sorted(new.iterdir()):
    if not (d / "ledger.jsonl").exists(): continue
    keep = []
    for r in rows(d / "ledger.jsonl"):
        if r.get("kind") == "baseline":
            st["baseline_new"] += 1; k = bkey(r); seen_b.add(k)
            if k not in gb: st["baseline_missing_in_grid"] += 1; continue
            df = diff(r, gb[k]); st["baseline_matched" if not df else "baseline_differ"] += 1
            if df and len(st["examples"]) < 20: st["examples"].append(dict(key=list(k), differ=df))
        elif r.get("kind") == "de" and r["target"] in F3:
            st["f3_de_rows"] += 1; keep.append(json.dumps(r))
        elif r.get("kind") == "de":
            st["control_de_new"] += 1; k = dkey(r)
            if k not in gd: st["control_de_missing_in_grid"] += 1; continue
            df = diff(r, gd[k]); st["control_de_matched" if not df else "control_de_differ"] += 1
            if df and len(st["examples"]) < 20: st["examples"].append(dict(key=list(k), differ=df))
    (comb / f"new__{d.name}").mkdir(); (comb / f"new__{d.name}" / "ledger.jsonl").write_text("\n".join(keep) + ("\n" if keep else ""))
st["baseline_grid"] = len(gb); st["baseline_grid_not_rerun"] = len(set(gb) - seen_b)
report.write_text(json.dumps(st, indent=1))
print(json.dumps({k: v for k, v in st.items() if k != "examples"}))
