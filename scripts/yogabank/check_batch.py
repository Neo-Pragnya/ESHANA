#!/usr/bin/env python3
"""Check a batch of encoded yogas/doshas with the real engine (run with ESHANA's .venv python).

    .venv/bin/python scripts/yogabank/check_batch.py target/yogabank/out/batch_03.yaml

1. The YAML parses as a yoga pack and every condition passes the engine's checker (unknown fields, grahas, signs,
   houses, nakshatras and divisions are refused with the definition id).
2. Ids are unique, lowercase snake_case, and do not clash with the built-in pack or other batches.
3. Every definition is evaluated on 48 sample births (1900-2030, latitudes -40..60, all with times and places):
   how often it is present and whether it could be evaluated. 0/48 or 48/48 is printed as a warning: a rare yoga
   can be absent everywhere, but an always-present one usually means a condition is too loose.
"""
import json, re, sys
from pathlib import Path

import yaml
import eshana

ROOT = Path(__file__).resolve().parents[2]
BUILTIN = yaml.safe_load((ROOT / "crates/eshana-engine/rulesets/yogas.yaml").read_text())

def births():
    out = []
    for i in range(48):
        y, m, d = 1900 + (i * 37) % 131, 1 + (i * 5) % 12, 1 + (i * 11) % 28
        lat = -40 + (i * 23) % 100
        lon = -120 + (i * 47) % 300
        out.append({"when": {"date": f"{y:04d}-{m:02d}-{d:02d}", "time": f"{(i * 7) % 24:02d}:{(i * 13) % 60:02d}",
                             "utc_offset_minutes": 0},
                    "place": {"latitude": lat, "longitude": lon}})
    return out

def main(path):
    p = Path(path)
    doc = yaml.safe_load(p.read_text())
    defs = (doc.get("yogas") or []) + (doc.get("doshas") or [])
    problems = []
    ids = [d.get("id") for d in defs]
    builtin = {d["id"] for d in BUILTIN["yogas"] + BUILTIN["doshas"]}
    others = set()
    for q in p.parent.glob("batch_*.yaml"):
        if q != p:
            o = yaml.safe_load(q.read_text()) or {}
            others |= {d.get("id") for d in (o.get("yogas") or []) + (o.get("doshas") or [])}
    for i in ids:
        if not i or not re.fullmatch(r"[a-z][a-z0-9_]*", i):
            problems.append(f"bad id {i!r}")
        if i in builtin:
            problems.append(f"id {i!r} clashes with the built-in pack (reuse the built-in id only if you mean the same rule; then leave it out)")
        if i in others:
            problems.append(f"id {i!r} is also used in another batch")
    if len(set(ids)) != len(ids):
        problems.append("duplicate ids in this batch")
    for d in defs:
        for k in ("id", "name", "category", "rule", "when"):
            if k not in d:
                problems.append(f"{d.get('id')}: missing {k}")
    # evaluate in chunks small enough for a user pack (200 definitions, 64 KiB)
    counts = {i: [0, 0] for i in ids}
    errors = []
    chunk = []
    def run(chunk):
        src = yaml.safe_dump({"id": "bank.check", "version": "0.0", "yogas": [x for x in chunk if x["_k"] == "y"] and [{k: v for k, v in x.items() if k != "_k"} for x in chunk if x["_k"] == "y"],
                              "doshas": [{k: v for k, v in x.items() if k != "_k"} for x in chunk if x["_k"] == "d"]}, allow_unicode=True, sort_keys=False)
        for b in births():
            req = {"op": "chart", "system": "vedic", **b, "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"},
                   "features": ["panchanga"], "user_rule_packs": [src]}
            try:
                env = eshana.execute(req)
            except eshana.EshanaError as e:
                errors.append(str(e)); return
            v = next(a for a in env["derived_attributes"] if a["id"] == "user.yogas.bank.check")["value"]
            for r in v["yogas"] + v["doshas"]:
                c = counts[r["id"]]
                c[0] += 1 if r["present"] else 0
                c[1] += 1 if r["evaluable"] else 0
    tagged = [dict(d, _k="y") for d in (doc.get("yogas") or [])] + [dict(d, _k="d") for d in (doc.get("doshas") or [])]
    size = 0
    for d in tagged:
        s = len(yaml.safe_dump(d, allow_unicode=True))
        if chunk and (len(chunk) >= 150 or size + s > 55000):
            run(chunk); chunk, size = [], 0
        chunk.append(d); size += s
    if chunk:
        run(chunk)
    for e in errors[:5]:
        problems.append("engine: " + e)
    print(f"{p.name}: {len(defs)} definitions")
    for i, (pres, ev) in counts.items():
        flag = ""
        if ev == 0:
            flag = "  NEVER EVALUABLE"
        elif pres == 0:
            flag = "  (absent in all samples)"
        elif pres == ev:
            flag = "  WARNING: present in every sample"
        print(f"  {i:45} present {pres:2}/{ev:2}{flag}")
    for pr in problems:
        print("PROBLEM:", pr)
    return 1 if problems else 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
