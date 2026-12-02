---
title: "Human Design in 3D"
description: "The BodyGraph inside a standing figure: definition, flow, bridges, transit and connection overlays, the body's own maps beside each centre, and the studio as a local app."
---

# Human Design in 3D

The studio's **Human Design** page has two views, chosen by the tabs under its summary: **Chart** (the flat chart)
and **3D BodyGraph**. The flat BodyGraph shows which gates are on. The 3D view shows what that makes: which centres hold together as one
island, how a motor reaches the Throat, which single gate would join two islands, and what the sky or another person
adds. It draws the BodyGraph as a lit structure inside a standing figure, and can show what other maps place in the
same body.

```bash
eshana report --date 1992-05-28 --time 20:05 --tz Asia/Kolkata --lat 17.385 --lon 78.487 --live -o chart.html
# open chart.html, choose Human Design, then the 3D BodyGraph tab; or go straight to chart.html#/human-design/3d
```

The page opens on Chart unless you chose 3D BodyGraph last time; `#/human-design/3d` and `#/human-design/chart` open
a view directly.

Every fact in the 3D view comes from the engine: `human_design.bodygraph`, `human_design.flow` and, for overlays,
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
| A glowing dot with a number | an active gate; the glow is larger where more than one body activates it (in either layer, or in an overlay) |

Drag to turn the figure, Shift-drag to move it, pinch or Ctrl-scroll to zoom, and click anything to select it. With
the stage focused, the arrow keys turn it and **+** and **−** zoom. **Front**, **Side**, **Back**, **BodyGraph** and
**Whole body** set the view. **Lift out of the body** grows the BodyGraph toward you so the numbers can be read, or
sets it back into the torso. **Flow** switches the pulse off and on, and **Gate numbers** the labels.

**Colour by** changes what the colours mean:

| Choice | Each half of a channel takes |
|---|---|
| Centre (the default) | the colour of the centre it leaves |
| Personality and Design | pale for Personality, red for Design, stripes for both |
| Circuit | one of seven circuit colours |
| Island | the colour of its island of definition |

While an overlay is on, the colours say who holds each gate instead: this chart, or the sky or the other chart.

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
| `centers[].gates`, `.island` | the centre's active gates, each with its `layer` and whether it is `hanging`; the number of the island the centre belongs to, or `null` |
| `islands` | groups of defined centres joined by complete channels, numbered from 1, each with its `centers` and `channels` |
| `definition` | named from the number of islands: `none`, `single`, `split`, `triple_split`, `quadruple_split` |
| `channels[].circuit`, `.group` | one of `knowing`, `centering`, `integration`, `understanding`, `sensing`, `ego`, `defense`, and its group (`individual`, `integration`, `collective`, `tribal`) |
| `channels[].layers`, `.composition` | the layer of each gate; then `personality`, `design`, `both`, or `mixed` when neither layer holds the whole channel |
| `hanging_gates` | active gates in no complete channel, with the `partners` that would complete them |
| `openings` | every channel one more gate would complete (`gate` is the missing one, `from_gate` the one present), and the effect: `joins_islands`, `extends_island`, `adds_channel` or `new_island` |
| `bridges` | the openings that join two islands |
| `motor_routes` | for each defined motor, the shortest route of complete channels to the Throat (`centers`, `hops`), or `reaches_throat: false` |
| `circuits` | how many complete channels fall in each circuit (`by_circuit`) and group (`by_group`) |
| `layers` | how many active gates are `personality_only`, `design_only` or in `both` |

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

Each centre says who defines it (`defined_by`). In a connection chart that is `a` (the base chart), `b`, `both`,
`connection` (only the two together) or `none`; in a transit overlay `natal`, `transit` or `none`. A transit result
also says whether two natal islands end up joined (`islands_joined`). Type, authority and profile are read from the
chart alone; an overlay changes none of them.

Both births need an exact time and the transit an exact instant (`ESH-TIME-UNCERTAIN` otherwise); giving neither or
both of the two is `ESH-INPUT`. The sky is computed with the base chart's node and provider. The fields of the
request are in the [request reference](../reference/request.md#human-design-overlay-fields) and those of the result
in the [envelope reference](../reference/envelope.md#human-design).

In the studio, the **Overlay** tab shows the sky of the file's reference instant. With `--live` you can pick any
moment and step through time: the engine embedded in the file recomputes it.

**A second chart** is offered only where comparing was asked for: in a file made with `--partner`, or in the app
after ticking **Compare two people (matching and synastry)** on its home page. There, with `--live`, another birth
can also be typed in.

In Python:

```python
from eshana import ChartEngine, Context
eng = ChartEngine()
me = Context.from_local_birth("1992-05-28", "20:05", "Asia/Kolkata")
sky = eng.human_design_overlay(me, transit_utc="2026-12-01T00:00:00Z")
pair = eng.human_design_overlay(me, other=Context.from_local_birth("1990-05-15", "14:30", "Asia/Kolkata"))
sky["derived_attributes"][0]["value"]["categories"]    # {'natal': 3, 'transit': 0, 'transit_completes': 2}
pair["derived_attributes"][0]["value"]["categories"]   # {'companionship': 0, 'compromise': 2, 'dominance': 5, 'electromagnetic': 0}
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
activations and lights the marma site, point and portal the notes assign to that quarter. The page works the
quarter out from the activation's longitude less the ayanāṃśa of the Vedic chart, and says so beside the table.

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
content.body_lookup("vertigo")[0]              # name, situation, chakras, marmas, channels, points, houses, grahas, epistemic, attribution, caution
```

| Pack | Contents |
|---|---|
| `content.from_human_design_atlas()` | an entry for each of the 64 gates (a scene, six line questions), 36 channels and nine centres, keyed `human_design.gates#41`, `human_design.channels#30-41`, `human_design.centers#root`; tables for the seven circuits, the eight chakras beside the nine centres, and the 108 quarters |
| `content.body_atlas()` | seven chakra guides, the 107 marma sites, fourteen channels, 17 internal portals, a nerve-region chart and the register of 1,335 entries |

Both are interpretation (`epistemic: interpretation`) and name their source and licence in `attribution`.
`content.attach` repeats the attribution on every piece of text it returns, and `content.body_lookup` returns the
attribution and the caution with every row. Gate titles are editorial reading labels, and the scenes and questions were written for
these notes. The engine's own results still carry no text: `interpretations` stays empty. Every function is in the
[Python guide](python.md#content-packs).

## The studio as a local app: `eshana studio`

`eshana report` writes one file for one birth. `eshana studio` stays running and keeps a library of people.

```bash
eshana studio                               # opens the home page; Ctrl-C stops it
eshana studio --library ~/people.json --no-browser
```

| Part | What it does |
|---|---|
| Home page | lists the people in the library and takes a new birth (a place finder fills coordinates and zone) |
| A person's studio | every studio page, with the engine embedded, so any date can be computed |
| Compare two people | off by default. Tick **Compare two people (matching and synastry)** and each row offers **Compare with…**: the first person's studio opens on Matching with the second as the partner, and the connection chart is on the 3D view under **Overlay**. Without the tick, the 3D view offers no second chart either |
| JSON API | the engine and the notes, for a script or notebook on the same machine |

| Option | Default | Meaning |
|---|---|---|
| `--library FILE` | `eshana-library.json` in the current folder | the people file, created on the first save |
| `--port N` | any free port | the local port |
| `--no-browser` | off | print the address instead of opening a browser |
| `--ayanamsha` | `lahiri` | ayanāṃśa for the Vedic pages |
| `--transit-days`, `--progression-years` | as `eshana report` | passed to each person's studio (0 leaves the series out) |

The command prints the address and the library path on standard error and runs until Ctrl-C (exit status 130).

The server answers only on `127.0.0.1`. Every address carries a random token, and a request with another `Host` or
`Origin` is refused. The library is one JSON file, named when the command starts; a change to a person adds a
revision and nothing is overwritten. A person's studio is at `/<token>/chart/<name>`, and
`/<token>/chart/<name>?partner=<other name>` lays the second person's chart over it.

| Request (under `/<token>/api`) | Answer |
|---|---|
| `GET people` | every person's latest revision |
| `POST people` | add a person or a revision (`name`, `date`, `time`, `timezone` or `utc_offset_minutes`, `fold`, `latitude`, `longitude`, `place_label`, `notes`); the engine checks the civil time and returns its code on refusal |
| `POST execute` | any engine [request](../reference/request.md), answered with the engine's envelope |
| `GET atlas/human-design?id=human_design.gates%2341` | one note with its attribution (without `id`, the list of ids and tables) |
| `GET atlas/body?q=vertigo` | the register, searched by name (`limit`, default 20, at most 50) |
| `GET info` | the engine's `info` envelope: version, operations and the Human Design structure |

An engine refusal is status 422 with `{"code": "ESH-…", "message": "…"}`, a malformed request 400, an unknown person
or note 404, and a body over 256 KiB 413. From Python, `eshana.app.serve(library, port=0, open_browser=True)` runs
the same server until its `stop` event is set and returns the address it served.

The home page's styles and script are the files `assets/app-home.css` and `assets/app-home.js` in the package;
`eshana/app.py` holds the server and inlines them into the page.

## Staying light

The stage draws at most 30 frames a second while something moves and none when nothing does. Its canvas is capped
at 1.7 million pixels however large or dense the screen. It pauses when the tab is hidden, the window is not
focused or nothing has been touched for 45 seconds, and it is released when you leave the page. With the system
setting *Reduce motion* on, the pulse does not move. A browser journey checks the frame rate, the pixel cap, that
no frame is drawn with **Flow** off and that the loop stops on leaving, on a 2400 × 1500 screen at double density.

A browser without WebGL2 shows a note and a link to the flat chart instead. The stage is a canvas, so the PNG and
SVG download buttons of the other charts do not appear on it.

## Validation

The structure tables are checked by invariants: every channel has a circuit and the seven circuits hold 9, 2, 4, 7,
7, 5 and 2 channels; the four gates 10, 20, 34 and 57 pair in all six ways; all sixteen ownerships of one channel
give the right connection category. The whole chart of 1 January 2000 agrees with an independent computation (see
[Human Design](human-design.md#validation)). The notes are checked against the engine: every gate sits in the centre
the engine gives it and every channel in its circuit.

## For contributors

The page is three scripts in `crates/eshana-python/python/eshana/assets/`, added to `ASSETS` in `eshana/report.py`
in this order and inlined into the file like the rest of the studio:

| Asset | Role |
|---|---|
| `studio-gl.js` (`GL3`) | a small WebGL2 scene kit: lit meshes (solid, see-through, glass), tubes that carry a pulse, glowing points, thin lines, an orbit camera, and the one drawing loop with its limits (30 frames a second, the pixel cap, the idle pause, `dispose`) |
| `studio-body3d.js` (`BODY3`) | the standing figure as a distance function, and what is placed in it: chakras, nāḍīs, spine, organs, marma sites, channel courses, points and portals; `bodygraph()` gives the flat chart's geometry (`studio-charts.js`) height and depth |
| `studio-hd3d.js` | the 3D view (`hd3Render`, called by the Human Design page in `studio-pages.js` when its 3D BodyGraph tab is chosen): the model read from the envelopes (`hd3Model`), the scene (`hd3Build`, `hd3Apply`), picking, the four tabs, and overlays through the embedded engine |

No library is loaded and nothing is fetched. Centre states, islands, routes, bridges and overlay categories are
read from `human_design.bodygraph`, `human_design.flow` and `human_design.overlay`. The circuit table in
`studio-hd3d.js` is a display copy of the engine's. Two things are worked out in the page: the sidereal quarter of
an activation (see above), and each centre's state in a file made by an older engine, which has no
`human_design.flow`.

`render_html` embeds the notes (`hd_atlas`, `body_atlas`) and the overlays computed in advance (`hd_overlays`)
only when the file has a Human Design chart and the `human-design` section. `birth_report` computes those
overlays: the sky of the reference instant, and the partner's chart when one is given.

For tests the page sets `window.eshanaHd3d` while it is open:

| Member | Gives |
|---|---|
| `state()` | the selection, the overlay mode, the complete channels, the active gates, each centre's state and what is lit on the body |
| `select({kind, id})` | selects a gate, channel, centre or body item, as a click does |
| `where(gate)` | the gate's place in the viewport in CSS pixels, for a real click |
| `running()`, `frames()`, `size()`, `coverage()` | whether the loop is scheduled, frames drawn so far, the stage's size in CSS and device pixels, and the share of the stage that is not background |
| `fps`, `maxPixels`, `stage` | the two limits and the stage itself |

Four journeys in [`acceptance/studio/journeys.mjs`](../../acceptance/studio/journeys.mjs) (run by
`make studio-journeys`) use it: the drawn channels and centres equal the engine's and a real click selects a gate
with its six lines; the transit and connection overlays equal the engine's composite; a body-notes entry lights its
places with the caution beside it; and the stage stays light.

The two packs are generated from notes kept outside the repository, then committed. Edit the notes or the script,
never the JSON:

```bash
python3 scripts/build_hd_atlas.py   [--source DIR]   # writes eshana/data/human_design_atlas.json
python3 scripts/build_body_atlas.py [--source DIR]   # writes eshana/data/body_atlas.json
python3 scripts/build_hd_atlas.py --check            # exit 1 if the file differs from a rebuild
python3 scripts/build_body_atlas.py --check
```

`--check` reports "skipped" and exits 0 when the source folder is not there, so it can run where the notes are
absent. What the scripts may ship is set out in [ADR-015](../adr/015-study-notes-as-content-packs.md).
