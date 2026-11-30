"""Offline place finder: a birth place by name, with its coordinates and IANA time zone.

The gazetteer (``data/places.tsv.gz``) holds every populated place with 5,000 or more people from GeoNames
(https://www.geonames.org/, CC BY 4.0): about 70,000 places in 245 countries, with the first-level division (state,
province), coordinates to four decimals (about 10 m) and the time zone. Nothing is fetched from a network.

    eshana places hyderabad                  # the best matches in every country
    eshana places hyderabad --country IN     # only India
    eshana places madras                     # historic names of large cities are matched too
    eshana report --name Asha --date 1990-05-15 --time 14:30 --city Chennai --country IN -o asha.html
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Dict, List, Optional, Tuple

ATTRIBUTION = "Places from GeoNames (geonames.org), CC BY 4.0"


@dataclass(frozen=True)
class Place:
    """One populated place."""
    name: str
    country: str          # ISO 3166-1 alpha-2
    country_name: str
    admin1: str           # state, province or region
    latitude: float
    longitude: float
    timezone: str         # IANA zone
    population: int
    matched: str = ""     # the alternate name that matched, when it was not the name itself

    @property
    def label(self) -> str:
        """"Chennai, Tamil Nadu, India"."""
        return ", ".join(x for x in (self.name, self.admin1, self.country_name) if x)


def _fold(s: str) -> str:
    """Lowercase without accents or punctuation, for matching ("São Paulo" → "sao paulo")."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


@lru_cache(maxsize=1)
def _load() -> Tuple[Dict[str, str], List[Tuple[str, Tuple[str, ...], Tuple]]]:
    countries: Dict[str, str] = {}
    rows = []
    with gzip.open(files("eshana").joinpath("data/places.tsv.gz").open("rb"), "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("#C\t"):
                _, cc, name = line.rstrip("\n").split("\t", 2)
                countries[cc] = name
                continue
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) < 9:
                continue
            name, ascii_, cc, a1, lat, lon, tz, pop, alts = f[:9]
            # positions matter: keys[2:] line up with the alternate names, so a match can name the one it used
            keys = (_fold(name), _fold(ascii_), *(_fold(a) for a in alts.split("|") if a))
            rows.append((cc, keys, (name, cc, a1, float(lat), float(lon), tz, int(pop), alts.split("|") if alts else [])))
    return countries, rows


def countries() -> List[Tuple[str, str]]:
    """Every country in the gazetteer as (code, name), sorted by name."""
    return sorted(_load()[0].items(), key=lambda kv: kv[1])


@lru_cache(maxsize=1)
def zone_countries() -> Dict[str, str]:
    """Each IANA zone → the country of its most populous place (to pre-select a country from the browser's zone)."""
    best: Dict[str, Tuple[int, str]] = {}
    for c, _, data in _load()[1]:
        tz, pop = data[5], data[6]
        if tz not in best or pop > best[tz][0]:
            best[tz] = (pop, c)
    out = {tz: c for tz, (_, c) in sorted(best.items())}
    # browsers often report the legacy name of a zone (Chrome: Asia/Calcutta for Asia/Kolkata)
    for legacy, current in LEGACY_ZONES.items():
        if current in out:
            out.setdefault(legacy, out[current])
    return out


LEGACY_ZONES = {
    "Asia/Calcutta": "Asia/Kolkata", "Asia/Katmandu": "Asia/Kathmandu", "Asia/Saigon": "Asia/Ho_Chi_Minh",
    "Asia/Rangoon": "Asia/Yangon", "Asia/Dacca": "Asia/Dhaka", "Asia/Thimbu": "Asia/Thimphu",
    "Asia/Ujung_Pandang": "Asia/Makassar", "Asia/Ulan_Bator": "Asia/Ulaanbaatar", "Asia/Chongqing": "Asia/Shanghai",
    "Asia/Harbin": "Asia/Shanghai", "Asia/Macao": "Asia/Macau", "Asia/Tel_Aviv": "Asia/Jerusalem",
    "Europe/Kiev": "Europe/Kyiv", "Europe/Uzhgorod": "Europe/Kyiv", "Atlantic/Faeroe": "Atlantic/Faroe",
    "America/Buenos_Aires": "America/Argentina/Buenos_Aires", "America/Godthab": "America/Nuuk",
    "America/Indianapolis": "America/Indiana/Indianapolis", "America/Louisville": "America/Kentucky/Louisville",
    "Pacific/Truk": "Pacific/Chuuk", "Pacific/Ponape": "Pacific/Pohnpei", "Australia/ACT": "Australia/Sydney",
}


def country_code(value: Optional[str]) -> Optional[str]:
    """A country given as a code ("IN") or a name ("India", "india") → its code; None for empty; ValueError if unknown."""
    if not value:
        return None
    v = value.strip()
    cs = _load()[0]
    if v.upper() in cs:
        return v.upper()
    by_name = {_fold(n): c for c, n in cs.items()}
    if _fold(v) in by_name:
        return by_name[_fold(v)]
    raise ValueError(f"unknown country '{value}': give an ISO code such as IN or a name such as India")


def search(query: str, country: Optional[str] = None, limit: int = 12) -> List[Place]:
    """Places whose name (or a historic name of a large city) matches ``query``: exact names first, then names that
    start with it, then names that contain it; within each, the larger place first."""
    q = _fold(query)
    if not q:
        return []
    cc = country_code(country)
    cs, rows = _load()
    hits = []
    for c, keys, data in rows:
        if cc and c != cc:
            continue
        best = None
        for i, k in enumerate(keys):
            rank = 0 if k == q else 1 if k.startswith(q) else 2 if f" {q}" in f" {k}" else None
            if rank is not None and (best is None or rank < best[0]):
                best = (rank, i)
        if best is not None:
            hits.append((best[0], -data[6], best[1], data))
    hits.sort(key=lambda h: (h[0], h[1]))
    out = []
    for rank, _, key_index, (name, c, a1, lat, lon, tz, pop, alts) in hits[:limit]:
        matched = alts[key_index - 2] if key_index >= 2 and key_index - 2 < len(alts) else ""
        out.append(Place(name, c, cs.get(c, c), a1, lat, lon, tz, pop, matched))
    return out


class AmbiguousPlace(ValueError):
    """More than one place fits; ``candidates`` lists them."""

    def __init__(self, query: str, candidates: List[Place]):
        self.candidates = candidates
        lines = "\n".join(f"  {p.label} ({p.country}) {p.latitude:.4f}, {p.longitude:.4f}, {p.timezone}" for p in candidates)
        super().__init__(f"'{query}' matches several places; add --country (and the state in the name if needed):\n{lines}")


def find_place(query: str, country: Optional[str] = None) -> Place:
    """The one place meant by ``query``: an exact name match, or the clearly largest of several exact matches (ten
    times the next); otherwise AmbiguousPlace with the candidates, or LookupError when nothing matches. A query of
    the form "Name, State" narrows by the state or province."""
    name, _, region = query.partition(",")
    found = search(name, country, limit=50)
    if region.strip():
        r = _fold(region)
        found = [p for p in found if r in _fold(p.admin1) or r in _fold(p.country_name)]
    exact = [p for p in found if _fold(p.name) == _fold(name) or (p.matched and _fold(p.matched) == _fold(name))]
    pool = exact or found
    if not pool:
        raise LookupError(f"no place named '{query}'" + (f" in {country}" if country else "") +
                          "; try `eshana places` to search, or give --lat, --lon and --tz")
    if len(pool) == 1 or pool[0].population >= 10 * max(1, pool[1].population):
        return pool[0]
    raise AmbiguousPlace(query, pool[:8])


def main(argv: Optional[List[str]] = None) -> int:
    """`eshana places QUERY`: search the offline gazetteer."""
    p = argparse.ArgumentParser(prog="eshana places",
                                description="Find a birth place by name: its coordinates and IANA time zone, from an offline "
                                            "gazetteer (no network).", epilog=ATTRIBUTION + ".")
    p.add_argument("query", nargs="*", help="place name, e.g. hyderabad, 'san jose, california' or madras")
    p.add_argument("--country", help="ISO code (IN) or name (India) to search one country")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--json", action="store_true", help="print JSON")
    p.add_argument("--countries", action="store_true", help="list the country codes and names")
    a = p.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if a.countries:
            rows = countries()
            print(json.dumps(dict(rows), ensure_ascii=False, indent=1) if a.json else "\n".join(f"{c}  {n}" for c, n in rows))
            return 0
        if not a.query:
            p.error("give a place name (or --countries)")
        name, _, region = " ".join(a.query).partition(",")
        found = search(name, a.country, limit=a.limit * 4 if region.strip() else a.limit)
        if region.strip():
            r = _fold(region)
            found = [x for x in found if r in _fold(x.admin1) or r in _fold(x.country_name)][:a.limit]
    except ValueError as e:
        print(f"eshana places: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps([dict(asdict(x), label=x.label) for x in found], ensure_ascii=False, indent=1))
    elif not found:
        print("no match", file=sys.stderr)
        return 1
    else:
        w = max(len(x.label) for x in found)
        for x in found:
            also = f"  (as {x.matched})" if x.matched else ""
            print(f"{x.label:<{w}}  {x.latitude:9.4f} {x.longitude:9.4f}  {x.timezone:<22} pop {x.population:>10,}{also}")
        print(f"\n{ATTRIBUTION}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
