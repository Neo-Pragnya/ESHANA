#!/usr/bin/env python3
"""Merge the encoded batches into the engine and the studio (run with ESHANA's .venv python, from the repo root).

Writes
  crates/eshana-engine/rulesets/yoga-bank.yaml   the rules (merged with yogas.yaml into vedic.yogas@0.4)
  scripts/reading/yoga_bank.json                 one short effect per rule, and the panchanga/Anandadi readings
  docs/reference/yoga-bank.md                    every note: encoded rule(s), or why it is not a natal rule
"""
import json, re, sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "scripts/yogabank/batches"
NOTES_SRC = "ESHANA yoga and dosha study notes"

batches = sorted(OUT.glob("batch_[0-9][0-9].yaml"))
yogas, doshas, notes = [], [], []
for b in batches:
    doc = yaml.safe_load(b.read_text()) or {}
    yogas += doc.get("yogas") or []
    doshas += doc.get("doshas") or []
    notes += json.loads(b.with_suffix(".json").read_text())
ids = [d["id"] for d in yogas + doshas]
dupes = [i for i, n in Counter(ids).items() if n > 1]
if dupes:
    sys.exit(f"duplicate ids across batches: {dupes}")
builtin = yaml.safe_load((ROOT / "crates/eshana-engine/rulesets/yogas.yaml").read_text())
clash = set(ids) & {d["id"] for d in builtin["yogas"] + builtin["doshas"]}
if clash:
    sys.exit(f"ids clash with yogas.yaml: {sorted(clash)}")

# 1. the rule pack file
def dump_defs(defs):
    out = []
    for d in sorted(defs, key=lambda x: (x["category"], x["id"])):
        d = {k: d[k] for k in ("id", "name", "category", "rule", "when", "source", "note", "partial") if d.get(k) not in (None, "")}
        out.append(d)
    return out
header = """# Rule pack: vedic.yogas@0.4 (the yoga bank). Merged with yogas.yaml into one pack; same condition language
# (see the header of yogas.yaml). Encoded from the ESHANA yoga and dosha study notes and audited against them
# (scripts/yogabank/AUDIT.md); every rule has worked cases in crates/eshana-engine/tests/yoga_cases/. A rule states WHAT
# is checked, all of it: `note` says how an ambiguous phrase was read, `partial` names a part no chart can show (the
# yoga is then reported as possible, never present). `source` is for maintainers and is not part of any result.
# Readings live in the studio's reading reference, never here. Regenerate with scripts/yogabank/merge.py.
"""
body = yaml.safe_dump({"id": "vedic.yogas", "version": "0.4", "yogas": dump_defs(yogas), "doshas": dump_defs(doshas)},
                      allow_unicode=True, sort_keys=False, width=120, default_flow_style=None)
(ROOT / "crates/eshana-engine/rulesets/yoga-bank.yaml").write_text(header + body, encoding="utf-8")

# 2. readings
by_id = {d["id"]: d for d in yogas + doshas}
reading = {}
for n in notes:
    if not n.get("effect"):
        continue
    for i in n.get("ids") or []:
        src = [s for s in [by_id.get(i, {}).get("source"), NOTES_SRC] if s]
        entry = {"summary": n["effect"], "effects": [n["effect"]], "sources": src}
        if n.get("caution"):
            entry["caution"] = n["caution"]
        reading.setdefault(i, entry)
cal = json.loads((OUT / "calendar_effects.json").read_text())
(ROOT / "scripts/reading").mkdir(exist_ok=True)
(ROOT / "scripts/reading/yoga_bank.json").write_text(json.dumps(
    {"yogas": reading,
     "notes": {d["id"]: d["note"] for d in yogas + doshas if d.get("note")},
     "panchanga_yogas": {k: {"effect": v["effect"]} for k, v in cal["panchanga_yogas"].items()},
     "anandadi": {k: {"effect": v["effect"]} for k, v in cal["anandadi"].items()}},
    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# 3. the coverage page
index = json.loads((ROOT / "scripts/yogabank/digest_index.json").read_text())
status = {n["n"]: n for n in notes}
for r in index:
    t = r["title"]
    if t.endswith(" - Panchanga"):
        status[r["n"]] = {"status": "birth_panchanga", "ids": [], "reason": "the nitya yoga of the birth panchanga"}
    elif t.endswith(" - Anandadi"):
        status[r["n"]] = {"status": "birth_panchanga", "ids": [], "reason": "the Anandadi yoga of the birth panchanga"}
missing = [r["title"] for r in index if r["n"] not in status]
if missing:
    sys.exit(f"notes without a result: {missing[:10]} (+{len(missing) - 10 if len(missing) > 10 else 0})")
label = {"encoded": "rule", "existing": "rule (already in the engine)", "birth_panchanga": "birth panchanga",
         "not_natal": "not a natal rule", "not_computable": "not computable"}
counts = Counter(status[r["n"]]["status"] for r in index)
lines = ["---", 'title: "Yoga and dosha bank"',
         'description: "Every yoga and dosha in the owner\'s notes: the rule ESHANA evaluates for it, or why it is not a natal rule."',
         "---", "", "# Yoga and dosha bank", "",
         f"ESHANA evaluates the yogas and doshas from a bank of {len(index)} study notes on yogas and doshas. Every rule "
         "was checked against its note and has worked cases (charts where it holds and near misses where it does not); "
         "the studio shows a one-line traditional effect beside each one that holds, labelled as interpretation. This "
         "page is generated by `scripts/yogabank/merge.py`.", "",
         "| Result | Notes |", "|---|---|"]
lines += [f"| {label[k]} | {counts[k]} |" for k in label if counts.get(k)]
lines += ["", f"The engine evaluates {len(builtin['yogas']) + len(builtin['doshas']) + len(ids)} definitions in "
          "`vedic.yogas@0.4` (the original 28 plus the bank). Rules for the panchanga yogas come from the birth "
          "panchanga; election, travel and matching rules judge a chosen moment or a pair, not a birth chart.", "",
          "| Note | Result | Rule ids or reason |", "|---|---|---|"]
for r in index:
    s = status[r["n"]]
    detail = ", ".join(f"`{i}`" for i in s.get("ids") or []) or s.get("reason", "").replace("|", "/")
    lines.append(f"| {r['title']} | {label[s['status']]} | {detail} |")
(ROOT / "docs/reference/yoga-bank.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(yogas)} yogas + {len(doshas)} doshas from {len(batches)} batches; readings for {len(reading)} ids; "
      f"coverage {dict(counts)}")
