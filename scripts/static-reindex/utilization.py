#!/usr/bin/env python3
"""Per-machine utilization of its reserved ISRE (input) and OSRE (output) cells
(Machines#557; owner request 2027-01-02).

Input cell i of a machine (perceptualMapping.input.offset + i) is USED when at
least one element i of any CES event is not the don't-care {"value": -1}.
Output cell j is USED when at least one outputEvents vector writes a non-zero
value to it (every output event writes the whole vector, so "written" would be
100% everywhere; a cell only ever written 0 carries no signal). Input cell i is
a SIGNAL cell, the stricter input measure, when some event requires more of it
than 0: a non-zero letter, or a comparatorType/threshold element. OBSERVED output
use, when a corpus:full shard is given, is a cell that committed a value other
than 0 or -1 at least once in that recording.

  python3 scripts/static-reindex/utilization.py [--shard corpus-full.json[.gz]] [--json OUT]
"""
from __future__ import annotations
import argparse, collections, glob, gzip, json, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def machines():
    for f in sorted(glob.glob(str(ROOT / "machines/domains/*/**/*.json"), recursive=True)):
        yield "corpus", Path(f).relative_to(ROOT / "machines/domains").parts[0], f
    for f in sorted(glob.glob(str(ROOT / "machine_factory/domains/energyInfrastructure/**/*.json"), recursive=True)):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if isinstance(d, dict) and isinstance(d.get("machine"), dict) and "perceptualMapping" in d["machine"]:
            yield "factory", "energy-infrastructure", f

def dont_care(x):
    return x.get("value") == -1 and "threshold" not in x and "comparatorType" not in x

def analyse(m):
    pm = m["perceptualMapping"]; L, O = pm["input"]["length"], pm["output"]["length"]
    inp, sig, out, ev, oev = [False] * L, [False] * L, [False] * O, 0, 0
    for s in m.get("sequences", []):
        for e in s.get("events", []):
            ev += 1
            for i, x in enumerate(e.get("elements", [])[:L]):
                if not dont_care(x):
                    inp[i] = True
                    if x.get("value") not in (0, -1) or "comparatorType" in x or ("threshold" in x and x.get("threshold") not in (0, None)):
                        sig[i] = True
            for o in e.get("outputEvents", []) or []:
                oev += 1
                for j, v in enumerate(o.get("vector", [])[:O]):
                    if isinstance(v, (int, float)) and v != 0:
                        out[j] = True
    return L, O, sum(inp), sum(sig), sum(out), ev, oev

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--shard"); ap.add_argument("--json"); a = ap.parse_args()
    shard = {}
    if a.shard:
        op = gzip.open if a.shard.endswith(".gz") else open
        shard = json.load(op(a.shard, "rt"))["machines"]
    rows = []
    for kind, dom, f in machines():
        m = json.load(open(f))["machine"]
        L, O, ui, us, uo, ev, oev = analyse(m)
        obs = None
        if m["name"] in shard and kind == "corpus":
            c = shard[m["name"]].get("committed") or []
            seen = [False] * O
            for step in c:
                for j, v in enumerate((step or [])[:O]):
                    if isinstance(v, (int, float)) and v not in (0, -1):
                        seen[j] = True
            obs = sum(seen)
        rows.append(dict(kind=kind, domain=dom, machine=m["name"], file=str(Path(f).relative_to(ROOT)),
                         inputReserved=L, inputUsed=ui, inputSignal=us, outputReserved=O, outputUsed=uo, outputObserved=obs,
                         events=ev, outputEvents=oev))
    def pct(u, r): return 100.0 * u / r if r else 0.0
    def summarise(rs, label):
        ir = sum(r["inputReserved"] for r in rs); iu = sum(r["inputUsed"] for r in rs)
        isg = sum(r["inputSignal"] for r in rs)
        orr = sum(r["outputReserved"] for r in rs); ou = sum(r["outputUsed"] for r in rs)
        ob = [r for r in rs if r["outputObserved"] is not None]
        obu = sum(r["outputObserved"] for r in ob); obr = sum(r["outputReserved"] for r in ob)
        mi = statistics.median(pct(r["inputUsed"], r["inputReserved"]) for r in rs)
        mo = statistics.median(pct(r["outputUsed"], r["outputReserved"]) for r in rs)
        return dict(scope=label, machines=len(rs), inputReserved=ir, inputUsed=iu, inputPct=round(pct(iu, ir), 1), inputSignal=isg, inputSignalPct=round(pct(isg, ir), 1), inputMedianPct=round(mi, 1),
                    outputReserved=orr, outputUsed=ou, outputPct=round(pct(ou, orr), 1), outputMedianPct=round(mo, 1),
                    outputObservedPct=round(pct(obu, obr), 1) if ob else None,
                    fullyUsed=sum(1 for r in rs if r["inputUsed"] == r["inputReserved"] and r["outputUsed"] == r["outputReserved"]),
                    inputUnder50=sum(1 for r in rs if pct(r["inputUsed"], r["inputReserved"]) < 50),
                    outputUnder50=sum(1 for r in rs if pct(r["outputUsed"], r["outputReserved"]) < 50),
                    deadOutputCells=orr - ou, deadInputCells=ir - iu)
    by = collections.defaultdict(list)
    for r in rows: by[(r["kind"], r["domain"])].append(r)
    summ = [summarise(v, f"{k[1]}" + (" (factory)" if k[0] == "factory" else "")) for k, v in sorted(by.items())]
    summ.append(summarise([r for r in rows if r["kind"] == "corpus"], "CORPUS"))
    hist = {side: collections.Counter() for side in ("input", "output")}
    hist["inputSignal"] = collections.Counter()
    for r in rows:
        if r["kind"] != "corpus": continue
        for side, key, res in (("input", "inputUsed", "inputReserved"), ("inputSignal", "inputSignal", "inputReserved"), ("output", "outputUsed", "outputReserved")):
            p = pct(r[key], r[res]); side = side; b = "100" if p == 100 else f"{int(p // 25) * 25}-{int(p // 25) * 25 + 25}"
            hist[side][b] += 1
    print(f"{'scope':30}{'mach':>6}{'in rsv':>8}{'in use':>8}{'in%':>7}{'sig%':>7}{'out rsv':>9}{'out use':>9}{'out%':>7}{'med%':>7}{'obs%':>7}{'full':>6}")
    for s in summ:
        print(f"{s['scope']:30}{s['machines']:>6}{s['inputReserved']:>8}{s['inputUsed']:>8}{s['inputPct']:>7}{s['inputSignalPct']:>7}{s['outputReserved']:>9}{s['outputUsed']:>9}{s['outputPct']:>7}{s['outputMedianPct']:>7}{str(s['outputObservedPct']):>7}{s['fullyUsed']:>6}")
    print("corpus machines by input use %:", dict(sorted(hist["input"].items())))
    print("corpus machines by output use %:", dict(sorted(hist["output"].items())))
    print("corpus machines by input signal %:", dict(sorted(hist["inputSignal"].items())))
    if a.json:
        json.dump(dict(definition=__doc__.split("\n\n")[1], summary=summ, histogram={k: dict(v) for k, v in hist.items()}, machines=rows),
                  open(a.json, "w"), indent=1)

if __name__ == "__main__":
    main()
