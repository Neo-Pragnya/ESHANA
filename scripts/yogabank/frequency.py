"""How often each yoga in vedic.yogas holds, over 480 sample births (1900-2030, latitudes -45..65). Written into
scripts/reading/yoga_bank.json as frequency (percent of charts where it could be evaluated)."""
import json
from pathlib import Path
import eshana

ROOT = Path(__file__).resolve().parents[2]
counts = {}
for i in range(480):
    y, m, d = 1900 + (i * 53) % 131, 1 + (i * 7) % 12, 1 + (i * 13) % 28
    req = {"op": "chart", "system": "vedic",
           "when": {"date": f"{y:04d}-{m:02d}-{d:02d}", "time": f"{(i * 5) % 24:02d}:{(i * 17) % 60:02d}", "utc_offset_minutes": 0},
           "place": {"latitude": -45 + (i * 29) % 110, "longitude": -150 + (i * 61) % 330},
           "config": {"zodiac": "sidereal", "ayanamsha": "lahiri"}, "features": ["yogas"]}
    v = next(a for a in eshana.execute(req)["derived_attributes"] if a["id"] == "vedic.yogas")["value"]
    for r in v["yogas"] + v["doshas"]:
        c = counts.setdefault(r["id"], [0, 0])
        c[0] += 1 if r["present"] else 0
        c[1] += 1 if r["evaluable"] else 0
freq = {k: round(100 * p / e, 1) for k, (p, e) in counts.items() if e}
f = ROOT / "scripts/reading/yoga_bank.json"
b = json.loads(f.read_text())
b["frequency"] = dict(sorted(freq.items()))
b["frequency_note"] = "percent of 480 sample births (1900-2030, latitudes -45 to 65) in which the rule holds"
f.write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n")
print(len(freq), "rules;", sum(1 for v in freq.values() if v >= 50), ">=50%;", sum(1 for v in freq.values() if v == 0), "never in the sample")
