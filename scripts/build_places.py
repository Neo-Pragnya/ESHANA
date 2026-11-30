#!/usr/bin/env python3
"""Build the offline gazetteer eshana/data/places.tsv.gz from GeoNames (CC BY 4.0, https://www.geonames.org/).

Every populated place with 5,000 or more people (cities5000), with its country, first-level division (state,
province), coordinates (4 decimals, about 10 m) and IANA time zone, so a birth place can be picked by name with no
network. Larger cities (100,000+) keep a few Latin alternate names (Bombay, Madras, Bangalore …).

    mkdir -p target/geonames-src && cd target/geonames-src
    curl -sfSLO https://download.geonames.org/export/dump/cities5000.zip && unzip -o cities5000.zip
    curl -sfSLO https://download.geonames.org/export/dump/admin1CodesASCII.txt
    curl -sfSLO https://download.geonames.org/export/dump/countryInfo.txt
    cd - && python3 -I scripts/build_places.py target/geonames-src
"""
from __future__ import annotations

import gzip
import re
import sys
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "crates/eshana-python/python/eshana/data/places.tsv.gz"
LATIN = re.compile(r"^[A-Z][A-Za-z .'-]{3,40}$")   # capitalised Latin names (historic and English forms)
CODE = re.compile(r"^[A-Z]{3,4}$")                   # airport and station codes
FOREIGN_ENDING = re.compile(r"(us|um|o|aj|ej)$")  # Latin, Esperanto and Slavic transliterations (Madras, Kashi stay)


def clean(s: str) -> str:
    return s.replace("\t", " ").replace("\n", " ").strip()


def main(src: str) -> int:
    d = Path(src)
    countries = {}
    for line in (d / "countryInfo.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        f = line.split("\t")
        countries[f[0]] = clean(f[4])
    admin1 = {}
    for line in (d / "admin1CodesASCII.txt").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) >= 2:
            admin1[f[0]] = clean(f[1])
    rows, used = [], set()
    for line in (d / "cities5000.txt").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) < 19:
            continue
        name, ascii_, alts, lat, lon, cc, a1, pop, tz = f[1], f[2], f[3], f[4], f[5], f[8], f[10], f[14], f[17]
        if not tz or cc not in countries:
            continue
        pop_i = int(pop or 0)
        extra = []
        if pop_i >= 100_000:
            low = {name.lower(), ascii_.lower()}
            for a in alts.split(","):
                a = a.strip()
                if (LATIN.match(a) and not CODE.match(a) and not FOREIGN_ENDING.search(a) and a.lower() not in low
                        and len(extra) < 10):
                    extra.append(a)
                    low.add(a.lower())
        rows.append((clean(name), clean(ascii_), cc, admin1.get(f"{cc}.{a1}", ""), f"{float(lat):.4f}",
                     f"{float(lon):.4f}", tz, str(pop_i), "|".join(extra)))
        used.add(cc)
    rows.sort(key=lambda r: (r[2], -int(r[7]), r[1]))
    head = [
        f"# ESHANA offline gazetteer, built {date.today().isoformat()} by scripts/build_places.py",
        "# Source: GeoNames (https://www.geonames.org/), cities5000, admin1CodesASCII and countryInfo; licence CC BY 4.0",
        "# Columns: name, ascii_name, country, admin1, latitude, longitude, timezone, population, alternate_names (|)",
    ]
    head += [f"#C\t{cc}\t{countries[cc]}" for cc in sorted(used)]
    body = "\n".join(head + ["\t".join(r) for r in rows]) + "\n"
    with gzip.open(OUT, "wt", encoding="utf-8", compresslevel=9) as fh:
        fh.write(body)
    print(f"wrote {OUT.name}: {len(rows)} places in {len(used)} countries, {OUT.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "target/geonames-src"))
