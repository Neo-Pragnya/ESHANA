---
title: "Human Design in 3D"
description: "The BodyGraph inside a standing figure: definition, flow, bridges, transit and connection overlays, the body's own maps beside each centre, and the studio as a local app."
---

# Human Design in 3D

The flat BodyGraph shows which gates are on. This page shows what that makes: which centres hold together as one
island, how a motor reaches the Throat, which single gate would join two islands, and what the sky or another person
adds. It draws the BodyGraph as a lit structure inside a standing figure, and can show what other maps place in the
same body.

```bash
eshana report --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --lat 17.385 --lon 78.487 --live -o chart.html
# open chart.html and choose "Human Design in 3D", or go straight to chart.html#/human-design-3d
```

Every fact on the page comes from the engine: `human_design.bodygraph`, `human_design.flow` and, for overlays,
`human_design.overlay`. The words beside a selection come from study notes that travel with the file and are marked
**Reading · study notes**. The geometry and the colours are ESHANA's own.

## What you see

| On the stage | What it is |
|---|---|
| A coloured solid | a **defined** centre: at least one of its channels is complete |
| A pale glass shape | an **undefined** centre: a gate is active, no channel is complete |
| A faint outline | an **open** centre: no gate is active in it |
| A bright tube with a moving pulse | a **complete channel**: both gates are active |
| A coloured half tube | a **hanging gate**: one end of a channel, waiting for the other |
| A faint line | a channel with neither gate active (switch off **All 36 channels** to hide these) |
| A glowing dot with a number | an active gate; a larger glow means more than one activation |

Drag to turn the figure, Shift-drag to move it, pinch or Ctrl-scroll to zoom, and click anything to select it.
**Lift out of the body** grows the BodyGraph toward you so the numbers can be read, or sets it back into the torso.

**Colour by** changes what the colours mean:

| Choice | Each half of a channel takes |
|---|---|
| Centre (the default) | the colour of the centre it leaves |
| Personality and Design | pale for Personality, red for Design, stripes for both |
| Circuit | one of seven circuit colours |
| Island | the colour of its island of definition |

Two things in the drawing are conventions of this page, not of the system. The pulse on a complete channel runs from
the pressure centres toward the Throat, and both ways where two centres rank the same. And the BodyGraph is a
diagram laid into the body: its Spleen centre sits to the viewer's left because the diagram puts it there, while the
organ of that name is drawn on the body's own left.

## The structure of a chart

`human_design.flow` (rule pack `human_design.flow@0.1`) is a set of graph facts about the active gates. The
**Structure** tab lists them, and each entry lights its part of the figure.

| Fact | Meaning |
|---|---|
| `centers[].state` | `defined`, `undefined` (a gate, no complete channel) or `open` (no gate) |
| `centers[].roles` | `pressure` (Head, Root), `awareness` (Ajna, Spleen, Solar Plexus), `motor` (Sacral, Solar Plexus, Heart, Root), `identity` (G), `expression` (Throat) |
| `islands` | groups of defined centres joined by complete channels; their count is the definition (single, split, …) |
| `channels[].circuit` | one of `knowing`, `centering`, `integration`, `understanding`, `sensing`, `ego`, `defense`, with its group |
| `channels[].composition` | `personality`, `design`, `both`, or `mixed` when one end comes from each layer |
| `hanging_gates` | active gates in no complete channel, with the gates that would complete them |
| `openings` | every channel one more gate would complete, and the effect: `joins_islands`, `extends_island`, `adds_channel` or `new_island` |
| `bridges` | the openings that join two islands |
| `motor_routes` | for each defined motor, the shortest route of complete channels to the Throat, or that there is none |

For the chart of 1 January 2000, 12:00 UTC, the Sacral reaches the Throat through the G centre (10–34, then 13–33),
the Root and Solar Plexus form a second island, and five single gates would join the two. Gate 3 is one of them: the
Root already holds gate 60.

```bash
eshana human-design --utc 2000-01-01T12:00:00Z      # human_design.flow is the second derived attribute
```

## Overlays: the sky of a moment, or a second chart

An overlay lays a second set of gates over the chart and reports every channel the two complete together.

```bash
eshana human-design-overlay --a 2000-01-01,12:00,UTC --transit 2026-12-01T00:00:00Z
eshana human-design-overlay --a 2000-01-01,12:00,UTC --b 1992-05-28,20:05,Asia/Kolkata
```

| A second chart (`mode: connection`) | Who holds the channel |
|---|---|
| `electromagnetic` | each person has one end |
| `compromise` | one person has the whole channel, the other one gate of it |
| `dominance` | one person has the whole channel, the other neither gate |
| `companionship` | both have the whole channel |

| The sky (`mode: transit`) | Where the two ends are |
|---|---|
| `natal` | both in the chart |
| `transit_completes` | one in the chart, one in the sky; the result names the transiting bodies |
| `transit` | both in the sky |

Each centre says who defines it (`natal`, `a`, `b`, `both`, `connection` or `transit`), and a transit result says
whether two natal islands end up joined (`islands_joined`). Type, authority and profile are read from the chart
alone; an overlay changes none of them.

In the studio, the **Overlay** tab shows the sky of the file's reference instant and, when the file was made with
`--partner`, the second chart. With `--live` you can pick any moment, step through time, or enter another birth: the
engine embedded in the file recomputes it.

In Python:

```python
from eshana import ChartEngine, Context
eng = ChartEngine()
me = Context.from_local_birth("1992-05-28", "20:05", "Asia/Kolkata")
sky = eng.human_design_overlay(me, transit_utc="2026-12-01T00:00:00Z")
pair = eng.human_design_overlay(me, other=Context.from_local_birth("1990-05-15", "14:30", "Asia/Kolkata"))
```

## The body beside the BodyGraph

The **Body** tab switches on what other maps place in the same figure:

| Layer | What is drawn |
|---|---|
| Chakras | the eight practice chakras on the midline, lower crown to upper crown |
| Nāḍīs | Iḍā, Piṅgalā and Suṣumṇā as a haṭha-yoga account draws them |
| Spine | 24 vertebrae, sacrum and coccyx, coloured by region |
| Organs | the main organs, on the body's own sides |
| Marma sites | the classical 107 |
| Channels and points | the twelve channels on both sides and the two midline vessels |

Selecting a centre lights the chakra, marma site, channel, point and internal portal the notes place beside it.
Selecting a gate, in a file that also holds the Vedic chart, shows the sidereal quarter (of 108) of each of its
activations and lights the marma site and point the notes assign to that quarter.

The search box looks through a register of experiences by name. Choosing one lights the chakras, marma sites,
channel and point the notes read beside it, and lists the BodyGraph centres next to those chakras.

> [!IMPORTANT]
> The body notes record how the notes read an experience. They do not locate a cause, diagnose a condition or
> recommend a treatment. A new or worrying symptom needs medical assessment. The page shows this beside every entry.

Places on the figure are schematic, to the nearest few centimetres. A point without a placed position is put along
its channel by its number and is labelled "about here".

## The notes, from Python

The notes are two attributed packs, kept beside the engine's results and never inside them.

```python
from eshana import ChartEngine, Context, content

env = ChartEngine().human_design(Context.from_utc("2000-01-01T12:00:00Z"))
out = content.attach(env, [content.from_human_design_atlas()])
[c["factor_id"] for c in out["content"]][:3]   # ['human_design.gates#1', …]: only what this chart has
content.body_lookup("vertigo")[0]              # name, situation, chakras, marmas, channels, points, caution
```

| Pack | Contents |
|---|---|
| `content.from_human_design_atlas()` | an entry for each of the 64 gates (a scene, six line questions), 36 channels and nine centres, keyed `human_design.gates#41`, `human_design.channels#30-41`, `human_design.centers#root`; tables for the seven circuits, the eight chakras beside the nine centres, and the 108 quarters |
| `content.body_atlas()` | seven chakra guides, the 107 marma sites, fourteen channels, the internal portals, a nerve-region chart and the register |

Both are interpretation (`epistemic: interpretation`) with their attribution on every entry. Gate titles are
editorial reading labels, and the scenes and questions were written for these notes. The engine's own results still
carry no text: `interpretations` stays empty.

## The studio as a local app: `eshana studio`

`eshana report` writes one file for one birth. `eshana studio` stays running and keeps a library of people.

```bash
eshana studio                               # opens the home page; Ctrl-C stops it
eshana studio --library ~/people.json --no-browser
```

| Part | What it does |
|---|---|
| Home page | lists the people in the library and takes a new birth (a place finder fills coordinates and zone) |
| A person's studio | every studio page, with the engine embedded, so any date or second birth can be computed |
| Lay over… | one person's chart with another's: the connection chart on the 3D page, and the matching pages |
| JSON API | the engine and the notes, for a script or notebook on the same machine |

The server answers only on `127.0.0.1`. Every address carries a random token, and a request with another `Host` or
`Origin` is refused. The library is one JSON file, named when the command starts (default `eshana-library.json` in
the current folder); a change to a person adds a revision and nothing is overwritten.

| Request (under `/<token>/api`) | Answer |
|---|---|
| `GET people` | every person's latest revision |
| `POST people` | add a person or a revision; the engine checks the civil time and returns its code on refusal |
| `POST execute` | any engine request, answered with the engine's envelope |
| `GET atlas/human-design?id=human_design.gates%2341` | one note with its attribution (without `id`, the list of ids) |
| `GET atlas/body?q=vertigo` | the register, searched by name |
| `GET info` | engine version, operations and the Human Design structure |

## Staying light

The stage draws at most 30 frames a second while something moves and none when nothing does. Its canvas is capped
at 1.7 million pixels however large or dense the screen. It pauses when the tab is hidden, the window is not
focused or nothing has been touched for 45 seconds, and it is released when you leave the page. Browser journeys
check each of these on a 2400 × 1500 screen at double density.

A browser without WebGL2 shows a note and a link to the flat chart instead.

## Validation

The structure tables are checked by invariants: every channel has a circuit and the seven circuits hold 9, 2, 4, 7,
7, 5 and 2 channels; the four gates 10, 20, 34 and 57 pair in all six ways; all sixteen ownerships of one channel
give the right connection category. The whole chart of 1 January 2000 agrees with an independent computation (see
[Human Design](human-design.md#validation)). The notes are checked against the engine: every gate sits in the centre
the engine gives it and every channel in its circuit.
