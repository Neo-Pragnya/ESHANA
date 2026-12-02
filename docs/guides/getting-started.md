---
title: "Getting started"
description: "Install, make a first chart, and read the result. About five minutes."
---

# Getting started

Install the package; it brings one command, `eshana`, with everything as a subcommand: `eshana chart` and the other
computing commands (JSON from the engine), `eshana report` (the HTML studio), `eshana new` (a guided form),
`eshana studio` (the studio as a local app with a library of people) and `eshana mcp` (the server for AI
assistants). `eshana --help` lists them by group.

```bash
pip install eshana            # into the current environment
uv tool install eshana        # or: on your PATH for every shell, in an environment of its own
eshana --version
eshana places madurai                 # a birth place's coordinates and time zone, offline
eshana report --name "Asha" --date 1990-05-15 --time 14:30 --city Chennai --country IN   # writes asha-1990-05-15.html
```

`python -m eshana …` runs the same command when the scripts directory is not on your PATH. Prebuilt wheels cover
macOS on Apple silicon and Linux x86_64 and aarch64; elsewhere pip builds from the sdist, which needs Rust.

From source:

```bash
git clone https://github.com/Neo-Pragnya/ESHANA && cd ESHANA
make install            # Rust toolchain check + a .venv with maturin and test tools
cargo build --release -p eshana-cli
export PATH="$PWD/target/release:$PATH"
eshana --version
```

For Python: `cd crates/eshana-python && maturin develop --uv` (or `make wheel` for a wheel in `dist/`).

## A first chart

```bash
eshana chart vedic --date 1992-05-28 --time 20:05:00 --tz Asia/Kolkata \
                   --lat 17.385 --lon 78.487 --divisions 1,9 --dasha
```

The output is one JSON envelope. The parts to look at:

```json
{
  "kind": "computed_chart",
  "input": { "instant_utc": "1992-05-28T14:35:00Z", "civil_offset_s": 19800, "birth_time_quality": "exact" },
  "calculation": { "zodiac": "sidereal", "ayanamsha": "lahiri", "ayanamsha_deg": 23.751007, "house_system": "whole_sign" },
  "positions": [ { "id": "moon", "longitude_deg": 358.79, "sign": { "name": "Meena", "dms": "28°47′27″" },
                  "epistemic": "calculated", "speed_deg_per_day": 12.97, "retrograde": false } ],
  "houses": { "ascendant": { "sign": { "name": "Dhanu", "dms": "2°25′39″" } } },
  "derived_attributes": [ { "id": "vedic.moon.nakshatra", "rule_version": "vedic.parashari@0.3",
                            "epistemic": "tradition_rule", "value": { "name": "Revati", "pada": 4, "lord": "Mercury" } } ],
  "interpretations": [],
  "provenance": { "rulesets": ["ayanamsha-lahiri@0.1", "vedic.parashari@0.3"], "assumptions": ["…"] }
}
```

Three things to notice:

1. The Moon is **calculated** (a position); *Revati, pada 4* is **derived by a rule** and names it.
2. `interpretations` is empty. ESHANA tells you what the rule says, never what it means.
3. `provenance.assumptions` lists every choice made for you, including that Lahiri was defaulted by `chart vedic`.

## The same moment, a different lens

```bash
eshana chart western --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --lat 17.385 --lon 78.487 --houses placidus --aspects
eshana compare vedic --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --a ayanamsha=lahiri --b ayanamsha=fagan_bradley
```

`compare` lists what changed and says why: differences are consequences of the configuration, not defects.

## When it refuses

ESHANA prefers a clear refusal to a plausible guess.

```text
$ eshana positions --utc 2000-01-01T12:00:00Z --zodiac sidereal
ESH-CONFIG: invalid configuration: sidereal zodiac requires an explicit ayanamsha (...); ESHANA never picks one silently

$ eshana positions --date 2024-11-03 --time 01:30 --tz America/New_York
ESH-TIME-AMBIGUOUS: ... occurs twice (...); pass fold=earliest or fold=latest
```

Exit status is 2 and stdout holds an error envelope. `eshana explain ESH-LATITUDE` explains any code; the
[error reference](../reference/errors.md) lists them all.

## Next

[Python](python.md) · [Vedic](vedic.md) · [Western](western.md) · [Human Design](human-design.md) ·
[Human Design in 3D](human-design-3d.md) · [Numerology](numerology.md) · [Uncertain birth time](uncertain-birth-time.md)
