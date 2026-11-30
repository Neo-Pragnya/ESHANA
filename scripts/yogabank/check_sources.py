#!/usr/bin/env python3
"""No sources in what readers see (owner's request, 2026-11-30): yoga names, categories, rules, notes and `partial` texts in the
rule packs, and the effect, caution and reason texts of the study-note batches, must not name a book, author,
translator, workbook row, entry number or appendix. The `source` field stays in the packs for maintainers.

    python3 scripts/yogabank/check_sources.py        # exit 1 and list every hit
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOWN = ("name", "category", "rule", "note", "partial")
# book, author and catalogue words; "Parijata", "Bhagya" and the like are yoga names, so only titles are listed
PATTERN = re.compile(
    r"\b(Raman|Mantreswara|Mantreshwara|Kapoor|Phala ?d[ie]e?pika|Phaladipika|Saravali|Jataka Parijata|"
    r"Jatakalankara|Brihat|BPHS|Parashara Hora|Narasimha|P\.? ?V\.? ?R\b|R\. ?G\. ?Rao|Rao\b|Iyer|Kalaprakasika|"
    r"Prasna Marga|Muhurta Cintamani|Muhurtha Chintamani|Rama Daivajna|Uttara Kalamrita|Future Point|Akshat|"
    r"BNN|Bhrigu Nandi|Bhrigu-Nandi|workbook|appendix|Group Discussion|Three Hundred|Planetary Combinations|"
    r"row \d+|item \d+|entry \d+|no\. ?\d+|p\. ?\d+|pp\. ?\d+)",
    re.IGNORECASE,
)


def text_hits(where: str, text: str) -> list:
    return [f"{where}: '{m.group(0)}' in {text[:140]!r}" for m in PATTERN.finditer(text or "")]


def main() -> int:
    import yaml

    hits = []
    for pack in ("crates/eshana-engine/rulesets/yogas.yaml", "crates/eshana-engine/rulesets/yoga-bank.yaml",
                 *sorted(str(p.relative_to(ROOT)) for p in (ROOT / "scripts/yogabank/batches").glob("batch_*.yaml"))):
        doc = yaml.safe_load((ROOT / pack).read_text(encoding="utf-8")) or {}
        for d in (doc.get("yogas") or []) + (doc.get("doshas") or []):
            for k in SHOWN:
                hits += text_hits(f"{pack} {d.get('id')}.{k}", str(d.get(k) or ""))
    for f in sorted((ROOT / "scripts/yogabank/batches").glob("batch_*.json")):
        for n in json.loads(f.read_text(encoding="utf-8")):
            for k in ("effect", "caution", "reason"):
                hits += text_hits(f"{f.name} n={n.get('n')}.{k}", str(n.get(k) or ""))
    ref = ROOT / "scripts/reading/yoga_bank.json"
    if ref.exists():
        doc = json.loads(ref.read_text(encoding="utf-8"))
        for i, e in (doc.get("yogas") or {}).items():
            for k in ("summary", "caution"):
                hits += text_hits(f"yoga_bank.json {i}.{k}", str(e.get(k) or ""))
            for x in e.get("effects") or []:
                hits += text_hits(f"yoga_bank.json {i}.effects", x)
    for h in hits:
        print(h)
    print(f"{len(hits)} source mention(s) in reader-facing text")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
