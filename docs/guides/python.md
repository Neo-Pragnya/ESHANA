---
title: "Python"
description: "The Python facade: typed errors, Context, ChartEngine, and the raw execute() escape hatch."
---

# Python

The package is a thin facade over one native function. No rule is implemented in Python, so results are identical to
the CLI's ([parity is a release-gate scenario](../reference/conformance.md)).

```python
from eshana import ChartEngine, Context, EshanaError

ctx = Context.from_local_birth(
    date="1992-05-28", time="20:05:00", timezone="Asia/Kolkata",
    latitude=17.385, longitude=78.487,
)
engine = ChartEngine()                       # provider="analytic"; ChartEngine("spk", spk_path="de440s.bsp") for the kernel
vedic = engine.vedic_chart(ctx, ayanamsha="lahiri", divisions=[1, 9], dasha=True)
western = engine.western_chart(ctx, zodiac="tropical", houses="whole_sign")

assert vedic.provenance and western.provenance
vedic.position("moon")["sign"]["name"]                 # 'Meena'
vedic.attribute("vedic.moon.nakshatra")["name"]        # 'Revati'
vedic.attribute_full("vedic.moon.d9")["rule_version"]  # 'vedic.parashari@0.3'
```

`vedic_chart` **requires** `ayanamsha`. Calling it without one is a Python `TypeError`; passing `zodiac="sidereal"`
to `positions` without one is an `EshanaError` with code `ESH-CONFIG`.

## Errors

```python
try:
    engine.positions(Context.from_utc("1500-01-01T00:00:00Z"))
except EshanaError as e:
    print(e.code, e.message)      # ESH-RANGE outside ephemeris range: ...
```

## API summary

| Call | Returns |
|---|---|
| `Context.from_local_birth(date, time=None, timezone=None, latitude=None, longitude=None, utc_offset_minutes=None, fold=None, uncertainty_minutes=None)` | a context; omit `time` for an unknown birth time |
| `Context.from_utc("2000-01-01T12:00:00Z", latitude=…, longitude=…)` | a context |
| `engine.positions(ctx, zodiac, ayanamsha, node_model, bodies)` | `Chart` |
| `engine.vedic_chart(ctx, ayanamsha, houses, node_model, divisions, dasha, year_convention)` | `Chart` |
| `engine.western_chart(ctx, zodiac, houses, node_model, aspects, orb_scale)` | `Chart` |
| `engine.human_design(ctx, node_model=None)` | dict envelope |
| `engine.human_design_overlay(ctx, other=None, transit_utc=None, node_model=None)` | dict envelope: a connection chart (`other`) or a transit overlay (`transit_utc`) |
| `engine.numerology(name, date_of_birth, school, keep_master_numbers, y_policy, life_path_method, reference_year)` | dict envelope |
| `engine.compare(ctx, system, a, b, **base_cfg)` | dict envelope |
| `engine.graph(ctx, system, fmt="json"|"mermaid"|"graphml", **cfg)` | dict or text |
| `ChartEngine.info()` | versions, providers, rule packs, operations, error codes and `human_design_structure` (the wheel, the nine centres with their gates and roles, the 36 channels with their circuits) |
| `eshana.execute({...})` | any request, raw |

`Chart.raw` is the whole envelope; `Chart.houses` is `None` when the birth time was too uncertain, and `Chart.warnings`
says why.

## Content packs

The engine returns no text about what a factor means: `interpretations` is always empty. Such text lives in
**content packs**, handled by `eshana.content`. A pack (schema `eshana.content@1`) is a JSON object whose `entries`
are keyed by the engine's factor ids, with one `attribution` (`source`, `license`) and an `epistemic` label.
`attach` returns the entries that apply to an envelope beside it and leaves the envelope unchanged.

A factor id is an attribute id (`vedic.ashtakavarga`) or one thing inside an attribute: `vedic.yogas#gaja_kesari`,
`vedic.points#indu_lagna`, a Human Design gate `human_design.gates#41`, a channel `human_design.channels#30-41`
(lower gate first) or a centre `human_design.centers#root`.

| Function | Returns |
|---|---|
| `content.attach(env, packs)` | `{"envelope": …, "content": […]}`: a copy of `env`, and for each factor in it that a pack covers, `factor_id`, `pack`, `epistemic`, `attribution` and `text` |
| `content.facts_in(env)` | the factor ids in an envelope: attribute ids, the yogas and doshas that hold and, for a Human Design chart, its active gates, complete channels and defined centres |
| `content.known_factor_ids()` | every factor id the engine can produce |
| `content.validate(pack)` | a list of problems (wrong schema, no attribution, an id the engine does not produce); empty when the pack is usable |
| `content.from_reading_reference()` | the studio's reading notes for yogas and points, as a pack |
| `content.human_design_factor_ids()` | the 109 Human Design ids (64 gates, 36 channels, nine centres), built from `info`'s `human_design_structure` |
| `content.from_human_design_atlas()` | the Human Design study notes as a pack: an entry for every one of those ids, and `tables` (`line_lenses`, `circuits`, `chakras`, `padas`, `studies`) |
| `content.body_atlas()` | the body notes: `chakras`, `marmas`, `channels`, `portals`, `nerve_chart`, `manifestations` (the register) and a `caution` |
| `content.body_lookup(query, limit=20)` | register rows whose name contains `query` (case-insensitive), names that start with it first; each row has `name`, `situation` and what the notes read beside it, with `epistemic`, the pack's `attribution` and the `caution` |

The body notes describe experiences, not chart factors, so they are looked up by name and never attached to an
envelope. Both sets of notes are described in [Human Design in 3D](human-design-3d.md#the-notes-from-python).

```python
from eshana import ChartEngine, Context, content

env = ChartEngine().human_design(Context.from_utc("2000-01-01T12:00:00Z"))
pack = content.from_human_design_atlas()
content.validate(pack)                        # []: every entry is keyed by an id the engine produces
out = content.attach(env, [pack])
len(out["content"])                           # 34: this chart's 24 gates, 4 channels and 6 defined centres
out["content"][0]["factor_id"]                # 'human_design.gates#1'
out["content"][0]["text"]["title"]            # 'Creative Expression'
out["envelope"]["interpretations"]            # []: the envelope is unchanged

len(content.human_design_factor_ids())        # 109
hit = content.body_lookup("vertigo")[0]
hit["name"], hit["chakras"], hit["points"]    # ('Vertigo', ['ajna', 'muladhara'], ['SI19'])
```

## Notebooks and AI agents

The envelope is plain JSON, so it drops straight into a DataFrame, a notebook or a tool result. If you hand it to a language
model, hand over the **envelope**, not a request to compute: the model should *explain* attributed outputs, never recompute
a longitude. Keep `epistemic` and `rule_version` in the prompt so the model can say which statements are measurements and
which are a tradition's rules.
