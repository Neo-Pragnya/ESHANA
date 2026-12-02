---
title: "Human Design"
description: "The design instant, gate and line activations, and the derived BodyGraph attributes, with the rights position stated."
---

# Human Design

```bash
eshana human-design --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --lat 17.385 --lon 78.487
```

## What is computed

1. **Personality** instant: the birth instant.
2. **Design** instant: the moment the Sun's apparent longitude was exactly **88°** less than at birth, solved numerically.
   It is **not** "88 days earlier": for this birth it is 89.76 days (the Sun's apparent speed varies through the year). The result reports
   `design_arc_deg_achieved` (87.9999999998 for this birth) so the solve is auditable.
3. **13 activations per side**: Sun, Earth, Moon, north node, south node, Mercury–Pluto, each mapped to
   `gate`, `line`, `color`, `tone`, `base` (since schema 0.3.1) and the owning `center`.
4. **BodyGraph** (`human_design.bodygraph`): active gates, defined channels, defined and undefined centres, `type`,
   `authority`, `profile` (personality Sun line / design Sun line) and `definition`.
5. **Structure** (`human_design.flow`, rule pack `human_design.flow@0.1`): each centre as defined, undefined or open,
   the islands of definition, hanging gates, the single gates that would complete a channel and what each would
   change, how each motor reaches the Throat, and the circuit of every complete channel. See
   [Human Design in 3D](human-design-3d.md#the-structure-of-a-chart).

Both attributes are in every result, `human_design.bodygraph` first, and `provenance.rulesets` names both packs.

A second chart or the sky of an instant can be laid over a chart with `eshana human-design-overlay`; see
[overlays](human-design-3d.md#overlays-the-sky-of-a-moment-or-a-second-chart).

```json
{ "type": "generator", "authority": "emotional", "profile": "2/5", "definition": "triple_split",
  "channels": ["9-52", "10-20", "37-40"], "defined_centers": ["throat", "g", "heart", "solar_plexus", "sacral", "root"] }
```

## In ESHANA Studio

The **Standard chart** view lays the chart out as Human Design practitioners usually read it:
- the Design activations in a column on the left and the Personality activations on the right, each as gate.line;
- the BodyGraph between them, over a silhouette, with each channel half coloured by its gate (red Design, black
  Personality, striped both);
- the four variable arrows at the head;
- a properties panel: type, strategy, inner authority, definition, profile, incarnation cross (angle and the
  Sun/Earth gates), signature, not-self theme, determination, senses, motivation, perspective and environment.

The geometry is ESHANA's own. The studio derives strategy, signature and not-self theme from the type, and the
variables from the colour and tone of the Sun and nodes, using small labelled tables. **Detailed** and **Schematic**
views remain.

The page's second view, **3D BodyGraph**, draws the same chart as a lit structure inside a standing figure, with its islands,
bridges, motor routes and overlays: see [Human Design in 3D](human-design-3d.md).

## Settings that matter

- **Node**: the true node is the default here (the usual convention) and is recorded as an assumption. Pass
  `--node mean` to change it.
- **Zodiac**: tropical only; a sidereal request is `ESH-CONFIG`.
- **Exact time required**: gate lines change within minutes. An unknown or approximate time is `ESH-TIME-UNCERTAIN`.
  The same holds for both births of a connection chart and for the instant of a transit overlay.
- **Boundaries**: a longitude within a few arc-minutes of a gate, line or colour edge can fall either side at the
  `analytic` provider's accuracy. Use `--provider spk` and treat a value near an edge as uncertain.

## What is deliberately not included

Gate numbers are I Ching hexagram numbers placed on the ecliptic starting at 2°00′ Aquarius, and the channel and centre
structure is publicly described. The engine implements that **structure and the mathematics** from first principles and returns no descriptive text.
Since 0.3.1 the studio also shows the system's conventional labels: strategy, signature, not-self theme and the
variable names, in small labelled tables. It shows no third-party readings or artwork and no incarnation-cross name
table.

Since 0.5.10 the 3D view shows the author's own study notes beside a selection, marked as a reading and kept apart
from the engine's result. What may ship in those notes is set out in
[ADR-015](../adr/015-study-notes-as-content-packs.md).
Whether the arrangement or the nomenclature is protectable in a given jurisdiction is an open question tracked as
[ADR-009](../adr/009-human-design-rights.md); the result's assumptions say so every time. Take advice before a commercial
launch of this feature.

## Validation

Structural invariants are tested: the wheel is a permutation of 1–64 with 6 lines each, the 36 channels are unique and join
different centres, the centres partition the 64 gates, every gate is in a channel, type/authority/definition rules, and the
solver returns 88° exactly.

A whole chart is checked against an independent computation (`HD-04`). The reference is the worked chart of the
author's Human Design study notes, made with the Swiss Ephemeris 2.10.03 (Moshier, apparent geocentric longitudes
of date, true node, UT) for 1 January 2000, 12:00 UTC. All 26 gate and line entries agree, the design instant
agrees to within 4 seconds (6 October 1999, 01:48:49 UTC against 01:48:53), and so do the four channels, the two
islands, the type, the authority and the profile. The test is
`human_design_agrees_with_an_independent_reference_chart`. One chart is not a boundary study: a longitude within a
few arc-minutes of a gate or line edge still needs `--provider spk` (task `HD-06`).
