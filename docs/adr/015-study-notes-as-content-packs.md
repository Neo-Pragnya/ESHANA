---
title: "ADR-015: The author's study notes ship as attributed content packs"
description: "Human Design and body study notes travel with the package as an interpretation layer beside the engine's results, under stated rules for what may ship."
---

# ADR-015: The author's study notes ship as attributed content packs

**Status:** Proposed. Implemented in 0.5.10 at the owner's request of 2026-12-01 to embed these notes; the rules
below await the owner's confirmation. · **Tasks:** HD-09, REP-27

## Context

[ADR-011](011-open-source-distribution.md) keeps one rule from the Human Design rights review: ESHANA ships no
copied descriptive text, artwork or third-party tables. Until now the Human Design pages showed structure and a few
conventional labels and no reading at all.

The owner has written two sets of study notes: a Human Design atlas (an essay for each gate, channel and centre) and
a body atlas (chakra guides, marma sites, channels and a register of experiences). The 3D Human Design page is far
more useful with those notes beside what it shows. The engine's doctrine (Compute → Derive → Interpret) already has
a place for such text: content packs keyed by factor ids, kept outside the engine
([content](../guides/human-design-3d.md#the-notes-from-python)).

## Decision

The notes ship as two generated, attributed packs in the Python package: `human_design_atlas.json` and
`body_atlas.json`. The build scripts (`scripts/build_hd_atlas.py`, `scripts/build_body_atlas.py`) apply these rules:

1. **Only the author's own writing and structural facts.** Scenes, line questions, comparisons and reading choices
   written for the notes ship. Gate titles are the notes' editorial labels. The hexagram names are the Zhouyi's.
2. **No third-party text or tables.** Nothing from the school's books or sites is copied. Links to outside sites are
   dropped, so no pack points at a third-party copy. The body atlas's record of an older catalogue's wording,
   categories and attributions is never shipped.
3. **Conventional short names stay labels.** The 36 channels carry the short names practitioners use, as the studio
   already shows type and strategy names. They are names, not readings.
4. **No names of people, no clinical text.** A register entry whose title is a historical named pair, a reservoir
   label or a person's name is left out. No clinical paragraph, dialogue, case or reference ships: an entry is a name,
   one sentence the note traces, and the chakras, marma sites, channel, point, bhāvas and grahas the note chose.
5. **Always interpretation, always attributed, always beside.** Each pack is `epistemic: interpretation` with its
   source and licence. The engine's envelopes are unchanged and `interpretations` stays empty. The studio marks every
   such text "Reading · study notes".
6. **The body notes carry a caution.** A correspondence does not locate a cause, diagnose a condition or recommend a
   treatment. The pack holds that sentence, `content.body_lookup` returns it with every result, and the studio shows
   it beside every entry.

## Consequences

- ADR-011's rule stands as written: nothing copied ships. This ADR says what the author's own notes may add.
- The engine's Human Design assumption (structure only; no text or diagrams in the result) stays true and unchanged.
- The wheel grows by about 650 KB of JSON. A studio file carries the packs only when it has the 3D page.
- The packs are generated from notes kept outside the repository. `--check` on each script passes when that folder
  is absent, so CI does not need it; a change to the notes is a deliberate rebuild and a reviewed diff.
- Tests hold the rules: no pack string contains a link or markup, every Human Design entry agrees with the engine's
  structure, every body entry refers only to marma sites and channels the pack lists, and no entry is a reservoir
  label.
- If the project ever becomes commercial, ADR-011 says the rights questions return; so does this one.
