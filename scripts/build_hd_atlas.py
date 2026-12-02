#!/usr/bin/env python3
"""Write eshana/data/human_design_atlas.json: study notes for the Human Design pages of the studio.

The text comes from the Human Design Atlas, a folder of Obsidian notes written by the ESHANA author (64 gate
notes, 36 channel notes, 9 centre notes, 15 studies and 6 registers). The notes live outside this repository, so the
pack is generated here and committed; pass --source to point at another copy of the folder.

What is shipped is only what the author wrote for those notes, plus structural facts: a gate's scene, its reading of
the hexagram name, its centre, arc, quarter, opposite and partners, the six line questions; a channel's scene, ends,
circuit and closing question; a centre's introduction, companions and inquiry; and five tables (line lenses,
circuits, practice chakras, the 108-row pada concordance, study leads). Gate titles are editorial reading labels.

What is never shipped: links to outside sites (the whole link is dropped, with the "source" pointers that consist
only of such links), image embeds, HTML, Mermaid blocks and callout markers. Wiki links become plain text. The worked
longitude examples in the gate notes and the two-planet tables in the channel notes are left out on purpose: they
use a fixed teaching offset and would disagree with a computed chart.

The structure is checked while building (64 gates with six lines each, the 36 channels, the centre partition, the
circuit counts, 108 pada rows) and the build fails loudly when a note disagrees. Everything here is interpretation
(epistemic: interpretation). Edit the notes or this script, not the JSON.

    python3 scripts/build_hd_atlas.py [--source DIR] [--check]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "crates/eshana-python/python/eshana/data/human_design_atlas.json"
DEFAULT_SOURCE = Path.home() / "Documents/ChatGPT/Prana Shakthi Yoga & BioSemiotics 2/Human Design Atlas"

ATTRIBUTION = {
    "source": "Human Design Atlas: study notes written by the ESHANA author (Neo-Pragnya). Gate titles are editorial "
              "reading labels; scenes, line questions and comparisons are original study prompts.",
    "license": "Apache-2.0 (ESHANA documentation)",
}

CENTER_ORDER = ["head", "ajna", "throat", "g", "heart", "spleen", "solar_plexus", "sacral", "root"]
CENTER_GATES = {
    "head": [64, 61, 63],
    "ajna": [47, 24, 4, 17, 43, 11],
    "throat": [62, 23, 56, 35, 12, 45, 33, 8, 31, 20, 16],
    "g": [1, 13, 25, 46, 2, 15, 10, 7],
    "heart": [21, 40, 26, 51],
    "spleen": [48, 57, 44, 50, 32, 28, 18],
    "solar_plexus": [36, 22, 37, 6, 49, 55, 30],
    "sacral": [5, 14, 29, 59, 9, 3, 42, 27, 34],
    "root": [53, 60, 52, 19, 39, 41, 58, 38, 54],
}
GATE_CENTER = {g: c for c, gs in CENTER_GATES.items() for g in gs}
CENTER_IDS = {
    "head": "head", "ajna": "ajna", "throat": "throat", "g": "g", "heart-ego": "heart", "heart / ego": "heart",
    "heart/ego": "heart", "heart": "heart", "ego": "heart", "spleen": "spleen", "solar plexus": "solar_plexus",
    "sacral": "sacral", "root": "root",
}
CHANNELS = ("1-8 2-14 3-60 4-63 5-15 6-59 7-31 9-52 10-20 10-34 10-57 11-56 12-22 13-33 16-48 17-62 18-58 19-49 "
            "20-34 20-57 21-45 23-43 24-61 25-51 26-44 27-50 28-38 29-46 30-41 32-54 34-57 35-36 37-40 39-55 42-53 "
            "47-64").split()
# (keyword in the register heading, circuit id, group, number of channels)
CIRCUITS = [
    ("Knowing", "knowing", "individual", 9),
    ("Centering", "centering", "individual", 2),
    ("Integration", "integration", "integration", 4),
    ("Understanding", "understanding", "collective", 7),
    ("Sensing", "sensing", "collective", 7),
    ("Ego", "ego", "tribal", 5),
    ("Defense", "defense", "tribal", 2),
]
CHAKRA_IDS = {
    "Kula Sahasrāra": "kula_sahasrara", "Mūlādhāra": "muladhara", "Svādhiṣṭhāna": "svadhisthana",
    "Maṇipūra": "manipura", "Anāhata": "anahata", "Viśuddhi": "vishuddhi", "Ajñā": "ajna",
    "Akula Sahasrāra": "akula_sahasrara",
}
# How a centre is named inside a sentence of the chakra table, in the order tried.
CENTER_MENTIONS = [
    (r"Heart\s*/\s*Ego|Heart-Ego", "heart"), (r"Solar Plexus", "solar_plexus"), (r"Sacral", "sacral"),
    (r"Root", "root"), (r"Throat", "throat"), (r"Ajna", "ajna"), (r"Head", "head"), (r"Spleen|[Ss]plenic", "spleen"),
    (r"\bG\b", "g"),
]
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
         "Aquarius", "Pisces"]
FORBIDDEN = ("http", "[[", "]]", "![", "<br", "```", "> [!", "\x00", "](")

MD_LINK = re.compile(r"\[[^\[\]]*\]\((?:[^()]|\([^()]*\))*\)")
WIKI = re.compile(r"\[\[([^\[\]]+)\]\]")
# A run of pointers (wiki links or dropped outside links) closing a paragraph after a finished sentence.
TRAILING_POINTERS = re.compile(r"(?:(?<=[.?!”\"’)*])|^)(?:\s*·?\s*(?:\[\[[^\[\]]+\]\]|\x00)\.?)+\s*$")

STATS = {"sentences_dropped_for_links": 0, "inline_pointers": []}


class BuildError(Exception):
    """A note did not have the shape this script expects."""


def need(condition, message):
    if not condition:
        raise BuildError(message)


def wiki_text(target):
    """The plain-text reading of one wiki link target."""
    if "|" in target:
        return target.split("|", 1)[1].strip()
    t = target.split("#", 1)[0].strip()
    m = re.match(r"HD Gate (\d+) - (.+)$", t)
    if m:
        return "Gate {} ({})".format(int(m.group(1)), m.group(2))
    m = re.match(r"HD Channel (\d+)-(\d+) - (.+)$", t)
    if m:
        return "Channel {}–{} ({})".format(int(m.group(1)), int(m.group(2)), m.group(3))
    m = re.match(r"HD Centre - (.+)$", t)
    if m:
        return "{} centre".format(m.group(1).replace("Heart-Ego", "Heart/Ego"))
    m = re.match(r"(?:Expanded )?Marma - (.+)$", t)
    if m:
        return m.group(1)
    m = re.match(r"Channel - (.+)$", t)
    if m:
        return "{} channel".format(m.group(1))
    m = re.match(r"([A-Z]{2}\d+) - (.+)$", t)
    if m:
        return "{} {}".format(m.group(1), m.group(2))
    m = re.match(r"Gate - (.+)$", t)
    if m:
        return m.group(1)
    for name in CHAKRA_IDS:
        if t.startswith(name + " - "):
            return name
    m = re.match(r"(?:HD |\d\d )(.+)$", t)
    if m:  # a note title used inside a sentence: keep the title, note it for review
        STATS["inline_pointers"].append(t)
        return m.group(1)
    return t


def strip_emphasis(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    return re.sub(r"(?<![*\w])\*(?!\s)([^*]+?)(?<!\s)\*(?![*\w])", r"\1", s)


def clean(text):
    """One paragraph or table cell as plain text: links resolved or dropped, markers removed."""
    s = " ".join(text.split())
    s = re.sub(r"!\[\[[^\]]*\]\]", "", s)
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = MD_LINK.sub("\x00", s)
    s = TRAILING_POINTERS.sub("", s)
    while "\x00" in s:  # an outside link inside a sentence: drop that sentence
        i = s.index("\x00")
        starts = [m.end() for m in re.finditer(r"[.?!][”\"’)*]*\s+", s[:i])]
        start = starts[-1] if starts else 0
        m = re.search(r"[.?!][”\"’)*]*(?:\s+|$)", s[i:])
        end = i + m.end() if m else len(s)
        s = s[:start] + s[end:]
        STATS["sentences_dropped_for_links"] += 1
    s = WIKI.sub(lambda m: wiki_text(m.group(1)), s)
    s = strip_emphasis(s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"(?:\s*·\s*){2,}", " · ", s)
    s = re.sub(r"^\s*·\s*|\s*·\s*$", "", s)
    s = re.sub(r"\s+([.,;:?!])", r"\1", s)
    return s.strip()


def strip_emoji(s):
    """A heading without pictographs."""
    kept = [ch for ch in s if unicodedata.category(ch) not in ("So", "Sk", "Cs", "Co", "Cn")
            and ch not in "️‍"]
    return " ".join(strip_emphasis("".join(kept)).split())


def read_note(path):
    """(H1 text, blocks before the first H2, {H2 heading without emoji: blocks})."""
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        text = text.split("\n---", 1)[1].split("\n", 1)[1]
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    h1, lead, sections, current = None, [], {}, None
    for block in re.split(r"\n\s*\n", text):
        block = block.strip("\n")
        if not block.strip():
            continue
        if block.startswith("# ") and h1 is None:
            h1 = strip_emoji(block[2:].splitlines()[0])
            continue
        if block.startswith("## "):
            current = strip_emoji(block[3:].splitlines()[0])
            sections[current] = []
            rest = "\n".join(block.splitlines()[1:]).strip()
            if rest:
                sections[current].append(rest)
            continue
        if block.startswith("#"):
            continue
        (lead if current is None else sections[current]).append(block)
    need(h1 is not None, "{}: no H1".format(path.name))
    return h1, lead, sections


def is_text(block):
    return not block.lstrip().startswith(("|", ">", "![[", "#"))


def first_paragraph(blocks, where):
    for block in blocks:
        if is_text(block):
            s = clean(block)
            if s:
                return s
    raise BuildError("{}: no paragraph found".format(where))


def section(sections, fragment, where):
    for heading, blocks in sections.items():
        if fragment.lower() in heading.lower():
            return blocks
    raise BuildError("{}: no section containing {!r}".format(where, fragment))


def table_rows(blocks, where, header=None):
    """Data rows (lists of raw cells) of the first table in the blocks whose header starts with `header`."""
    for block in blocks:
        if not block.lstrip().startswith("|"):
            continue
        rows = []
        for line in block.splitlines():
            line = WIKI.sub(lambda m: m.group(0).replace("|", "\x01"), line.strip())
            cells = [c.strip().replace("\x01", "|") for c in line.strip("|").split("|")]
            rows.append(cells)
        if header is not None and not rows[0][0].startswith(header):
            continue
        return [r for r in rows[1:] if not all(re.match(r":?-+:?$", c) for c in r)]
    raise BuildError("{}: table {!r} not found".format(where, header))


def callout_question(blocks, where):
    for block in blocks:
        if block.lstrip().startswith("> [!"):
            lines = [re.sub(r"^>\s?", "", line) for line in block.strip().splitlines()]
            title = re.sub(r"^\[![a-z]+\][-+]?\s*", "", lines[0])
            body = " ".join(line for line in lines[1:] if line.strip())
            s = clean(body or title)
            need(s, "{}: empty callout".format(where))
            return s
    raise BuildError("{}: no callout question".format(where))


def link_targets(cell, pattern):
    return [m.group(1) for m in re.finditer(r"\[\[" + pattern + r"(?:\|[^\]]*)?\]\]", cell)]


def center_id(name, where):
    key = name.strip().lower()
    need(key in CENTER_IDS, "{}: unknown centre {!r}".format(where, name))
    return CENTER_IDS[key]


def channel_key(a, b):
    a, b = sorted((int(a), int(b)))
    return "{}-{}".format(a, b)


# --- gates ------------------------------------------------------------------------------------------------------

def build_gate(path):
    where = path.name
    m = re.match(r"HD Gate (\d+) - (.+)\.md$", path.name)
    need(m, "{}: unexpected gate file name".format(where))
    gate, file_title = int(m.group(1)), m.group(2)
    h1, lead, sections = read_note(path)
    m = re.match(r"(\d+) · (.+)$", h1)
    need(m and int(m.group(1)) == gate, "{}: H1 {!r} does not match the file name".format(where, h1))
    title = m.group(2)
    need(title == file_title, "{}: title differs between H1 and file name".format(where))

    hexagram, reading = None, None
    for block in section(sections, "From the Zhouyi", where):
        m = re.match(r"\*\*(\S+) (\S+) · (.+?) · (.+?)\.\*\*\s*(.*)$", " ".join(block.split()), flags=re.S)
        if m:
            hexagram = {"symbol": m.group(1), "han": m.group(2), "pinyin": m.group(3), "gloss": m.group(4)}
            reading = clean(m.group(5))
            break
    need(hexagram and reading, "{}: hexagram paragraph not found".format(where))

    coords = {r[0]: r[1] for r in table_rows(section(sections, "Find it on the wheel", where), where, "Coordinate")}
    centres = link_targets(coords.get("BodyGraph", ""), r"HD Centre - ([^\]|]+)")
    need(len(centres) == 1, "{}: BodyGraph row has no single centre".format(where))
    arc = clean(coords.get("Tropical arc", "")).replace(", end excluded", "")
    need(re.match(r"[A-Z][a-z]+ \d+°\d\d′\d\d″ up to [A-Z][a-z]+ \d+°\d\d′\d\d″$", arc),
         "{}: unexpected arc {!r}".format(where, arc))
    quarter = clean(coords.get("Quarter", ""))
    need(quarter in ("Initiation", "Civilization", "Duality", "Mutation"), "{}: quarter {!r}".format(where, quarter))
    opposite = link_targets(coords.get("Opposite longitude", ""), r"HD Gate (\d+) - [^\]|]+")
    need(len(opposite) == 1, "{}: opposite gate not found".format(where))

    partners = []
    for row in table_rows(section(sections, "What completes this gate", where), where, "Harmonic gate"):
        found = link_targets(row[0], r"HD Gate (\d+) - [^\]|]+")
        need(len(found) == 1, "{}: partner row without a gate".format(where))
        partners.append(int(found[0]))

    lines = []
    for row in table_rows(section(sections, "Six lines inside the gate", where), where, "Line and lens"):
        m = re.match(r"\*\*(\d+)\.(\d)\*\* · (.+)$", row[0])
        need(m and int(m.group(1)) == gate and len(row) == 4, "{}: unexpected line row {!r}".format(where, row[0]))
        lines.append({"line": int(m.group(2)), "lens": m.group(3).strip(), "question": clean(row[3])})
    need([ln["line"] for ln in lines] == [1, 2, 3, 4, 5, 6], "{}: expected six lines".format(where))

    centre_question = None
    for blocks in sections.values():
        for block in blocks:
            if "regional comparison" in block:
                m = re.search(r"“([^”]+)”", block)
                centre_question = clean(m.group(1)) if m else None
    need(centre_question, "{}: centre question not found".format(where))

    return {
        "gate": gate, "title": title, "hexagram": hexagram, "scene": first_paragraph(lead, where),
        "reading": reading, "center": center_id(centres[0], where), "arc": arc, "quarter": quarter,
        "opposite": int(opposite[0]), "partners": sorted(partners), "lines": lines,
        "centre_question": centre_question,
    }


# --- channels ---------------------------------------------------------------------------------------------------

def build_channel(path):
    where = path.name
    m = re.match(r"HD Channel (\d+)-(\d+) - (.+)\.md$", path.name)
    need(m, "{}: unexpected channel file name".format(where))
    key, name = channel_key(m.group(1), m.group(2)), m.group(3)
    h1, lead, sections = read_note(path)
    m = re.match(r"(\d+)–(\d+) · (.+)$", h1)
    need(m and channel_key(m.group(1), m.group(2)) == key and m.group(3) == name,
         "{}: H1 {!r} does not match the file name".format(where, h1))

    ends_blocks = section(sections, "Read the two ends", where)
    ends = []
    for row in table_rows(ends_blocks, where, "Endpoint"):
        gates = link_targets(row[0], r"HD Gate (\d+) - [^\]|]+")
        centres = link_targets(row[1], r"HD Centre - ([^\]|]+)")
        need(len(gates) == 1 and len(centres) == 1, "{}: unexpected endpoint row".format(where))
        ends.append({"gate": int(gates[0]), "center": center_id(centres[0], where), "title": clean(row[2])})
    need(len(ends) == 2 and channel_key(ends[0]["gate"], ends[1]["gate"]) == key,
         "{}: endpoints do not match the channel".format(where))

    circuit = None
    for block in ends_blocks:
        m = re.search(r"This channel belongs to \*\*(.+?)\*\*", block)
        if m:
            circuit = m.group(1).strip()
    need(circuit, "{}: circuit sentence not found".format(where))

    back = section(sections, "Bring the reading back to the scene", where)
    return key, {
        "channel": key, "gates": sorted(e["gate"] for e in ends), "name": name,
        "scene": first_paragraph(lead, where), "circuit": circuit, "group": None, "circuit_id": None, "ends": ends,
        "comparison": first_paragraph(back, where), "question": callout_question(back, where),
    }


# --- centres ----------------------------------------------------------------------------------------------------

def build_centre(path):
    where = path.name
    m = re.match(r"HD Centre - (.+)\.md$", path.name)
    need(m, "{}: unexpected centre file name".format(where))
    cid = center_id(m.group(1), where)
    h1, lead, sections = read_note(path)
    m = re.match(r"(.+?) · (.+)$", h1)
    need(m and center_id(m.group(1), where) == cid, "{}: H1 {!r} does not match the file name".format(where, h1))

    listed = []
    for row in table_rows(section(sections, "The gates at this centre", where), where, "Gate"):
        listed += [int(g) for g in link_targets(row[0], r"HD Gate (\d+) - [^\]|]+")]
    need(sorted(listed) == sorted(CENTER_GATES[cid]), "{}: gate list differs from the partition".format(where))

    chakra = section(sections, "A chakra, a region and a point", where)
    companions = {}
    for row in table_rows(chakra, where, "Read this tradition"):
        if row[0] == "Marma":
            companions["marma"] = link_targets(row[1], r"Marma - ([^\]|]+)")
        elif row[0].startswith("Chinese channel"):
            companions["channel"] = link_targets(row[1], r"Channel - ([^\]|]+)")
            companions["point"] = ["{} {}".format(*re.match(r"([A-Z]{2}\d+) - (.+)$", p).groups())
                                   for p in link_targets(row[1], r"([A-Z]{2}\d+ - [^\]|]+)")]
        elif row[0].startswith("Internal portal"):
            companions["portal"] = link_targets(row[1], r"Gate - ([^\]|]+)")
    for field in ("marma", "channel", "point", "portal"):
        need(len(companions.get(field, [])) == 1, "{}: companion {!r} not found once".format(where, field))
    companions = {field: companions[field][0] for field in ("marma", "channel", "point", "portal")}

    inquiry = section(sections, "An inquiry in daily life", where)
    return cid, {
        "center": cid, "name": m.group(1), "title": m.group(2), "intro": first_paragraph(lead, where),
        "chakra_note": first_paragraph(chakra, where), "companions": companions,
        "definition_note": first_paragraph(section(sections, "What definition changes", where), where),
        "inquiry": first_paragraph(inquiry, where), "question": callout_question(inquiry, where),
    }


# --- tables -----------------------------------------------------------------------------------------------------

def build_circuits(source):
    """The seven circuit rows: membership from the channel register, scene from the Circuitry study."""
    register = source / "Registers/HD Channel Register - All 36 Channels.md"
    _, _, sections = read_note(register)
    need(len(sections) == len(CIRCUITS), "{}: expected {} circuit headings".format(register.name, len(CIRCUITS)))
    study = source / "Studies/HD Circuitry - Seven Families of Connections.md"
    _, lead, _ = read_note(study)
    scenes = table_rows(lead, study.name, "Circuit")
    need(len(scenes) == len(CIRCUITS), "{}: expected {} circuit rows".format(study.name, len(CIRCUITS)))

    rows = []
    for (heading, blocks), (keyword, cid, group, count), scene in zip(sections.items(), CIRCUITS, scenes):
        need(keyword in heading, "{}: heading {!r} out of order".format(register.name, heading))
        need(keyword in scene[0] and int(scene[1]) == count,
             "{}: row {!r} does not match {}".format(study.name, scene[0], cid))
        channels = []
        for row in table_rows(blocks, register.name, "Channel"):
            found = re.findall(r"\[\[HD Channel (\d+)-(\d+) - ", row[0])
            need(len(found) == 1, "{}: channel row without a channel".format(register.name))
            channels.append(channel_key(*found[0]))
        need(len(channels) == count, "{}: {} has {} channels, expected {}".format(register.name, cid, len(channels),
                                                                                  count))
        rows.append({"id": cid, "group": group, "label": heading, "channels": channels, "scene": clean(scene[2])})
    return rows


def build_chakras(source):
    study = source / "Studies/HD Chakras, Nadis, Marmas and Meridians.md"
    _, _, sections = read_note(study)
    rows = []
    for row in table_rows(section(sections, "Place the eight practice chakras", study.name), study.name,
                          "Practice chakra"):
        m = re.match(r"\[\[(.+?) - (.+?)\]\]$", row[0])
        need(m and m.group(1) in CHAKRA_IDS, "{}: unexpected chakra cell {!r}".format(study.name, row[0]))
        mentions = []
        for pattern, cid in CENTER_MENTIONS:
            for hit in re.finditer(pattern, row[1]):
                mentions.append((hit.start(), cid))
        centers = []
        for _, cid in sorted(mentions):
            if cid not in centers:
                centers.append(cid)
        rows.append({"id": CHAKRA_IDS[m.group(1)], "name": m.group(1), "label": m.group(2), "centers": centers,
                     "comparison": clean(row[1]), "note": clean(row[2])})
    need([r["id"] for r in rows] == list(CHAKRA_IDS.values()), "{}: expected the eight chakras in order".format(
        study.name))
    need(rows[0]["centers"] == [], "{}: the lower crown should name no centre".format(study.name))
    return rows


def sidereal_degrees(label, where):
    m = re.match(r"([A-Z][a-z]+) (\d+)°(\d\d)′(\d\d)″$", label.strip())
    need(m and m.group(1) in SIGNS, "{}: unexpected longitude {!r}".format(where, label))
    return SIGNS.index(m.group(1)) * 30 + int(m.group(2)) + int(m.group(3)) / 60.0 + int(m.group(4)) / 3600.0


def build_padas(source):
    register = source / "Registers/HD Pada Concordance - 108 Marma and Meridian Crossings.md"
    _, _, sections = read_note(register)
    rows = []
    for heading, blocks in sections.items():
        if not any(b.lstrip().startswith("| Row and pāda") for b in blocks):
            continue
        for row in table_rows(blocks, register.name, "Row and pāda"):
            m = re.match(r"(\d+) · p([1-4])$", row[0])
            need(m and len(row) == 5, "{}: unexpected pada row {!r}".format(register.name, row[0]))
            number = int(m.group(1))
            start = round((number - 1) * 10.0 / 3.0, 6)
            listed = sidereal_degrees(row[1].split("→")[0], register.name)
            need(abs(listed - start) < 1e-4, "{}: row {} starts at {}, expected {}".format(register.name, number,
                                                                                         listed, start))
            marma = link_targets(row[4], r"Marma - ([^\]|]+)")
            point = link_targets(row[4], r"([A-Z]{2}\d+ - [^\]|]+)")
            portal = link_targets(row[4], r"Gate - ([^\]|]+)")
            # Row 108 names no physical marma: the concordance points at an essay there, so the field is null.
            need(len(marma) == 1 or (number == 108 and not marma), "{}: row {} lacks a marma".format(
                register.name, number))
            need(len(point) == 1 and len(portal) == 1, "{}: row {} lacks a point or portal".format(
                register.name, number))
            need(row[2] in SIGNS, "{}: row {} has D9 sign {!r}".format(register.name, number, row[2]))
            rows.append({"row": number, "nakshatra": heading, "pada": int(m.group(2)), "start_deg": start,
                         "d9": row[2], "marma": marma[0] if marma else None,
                         "point": point[0].replace(" - ", " ", 1),
                         "portal": portal[0]})
    need([r["row"] for r in rows] == list(range(1, 109)), "{}: expected rows 1 to 108 in order".format(register.name))
    need(all(r["pada"] == (r["row"] - 1) % 4 + 1 for r in rows), "{}: pada numbers out of step".format(register.name))
    need(len({r["nakshatra"] for r in rows}) == 27, "{}: expected 27 nakshatras".format(register.name))
    return rows


def build_studies(source):
    rows = []
    for path in sorted((source / "Studies").glob("*.md")):
        stem = re.sub(r"^HD ", "", path.stem)
        ascii_stem = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode("ascii")
        h1, lead, _ = read_note(path)
        rows.append({"id": re.sub(r"[^a-z0-9]+", "_", ascii_stem.lower()).strip("_"), "title": h1,
                     "lead": first_paragraph(lead, path.name)})
    need(len({r["id"] for r in rows}) == len(rows), "Studies: duplicate ids")
    return rows


# --- assembly ---------------------------------------------------------------------------------------------------

def check_strings(node, path="$"):
    if isinstance(node, str):
        for bad in FORBIDDEN:
            need(bad not in node, "forbidden {!r} in {}: {!r}".format(bad, path, node[:120]))
    elif isinstance(node, dict):
        for key, value in node.items():
            check_strings(value, "{}.{}".format(path, key))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            check_strings(value, "{}[{}]".format(path, i))


def build(source):
    gates = {}
    for path in sorted((source / "Gates").glob("HD Gate *.md")):
        entry = build_gate(path)
        gates[entry["gate"]] = entry
    channels = dict(build_channel(p) for p in sorted((source / "Channels").glob("HD Channel *.md")))
    centres = dict(build_centre(p) for p in sorted((source / "Centres").glob("HD Centre - *.md")))
    circuits = build_circuits(source)

    need(sorted(gates) == list(range(1, 65)), "expected gates 1 to 64, found {}".format(sorted(gates)))
    need(sorted(channels) == sorted(CHANNELS),
         "channel set differs: missing {}, unexpected {}".format(sorted(set(CHANNELS) - set(channels)),
                                                                sorted(set(channels) - set(CHANNELS))))
    need(sorted(centres) == sorted(CENTER_ORDER), "expected the nine centres, found {}".format(sorted(centres)))

    partners = {g: [] for g in gates}
    for key in CHANNELS:
        a, b = (int(x) for x in key.split("-"))
        partners[a].append(b)
        partners[b].append(a)
    lenses = [ln["lens"] for ln in gates[1]["lines"]]
    for g, entry in gates.items():
        need(entry["center"] == GATE_CENTER[g], "gate {}: centre {} disagrees with the partition".format(
            g, entry["center"]))
        need(entry["partners"] == sorted(partners[g]), "gate {}: partners {} differ from the channel list".format(
            g, entry["partners"]))
        need([ln["lens"] for ln in entry["lines"]] == lenses, "gate {}: line lenses differ".format(g))
        need(gates[entry["opposite"]]["opposite"] == g, "gate {}: opposite is not mutual".format(g))
        need(entry["centre_question"] == centres[entry["center"]]["question"],
             "gate {}: centre question differs from the {} centre note".format(g, entry["center"]))

    membership = {key: row for row in circuits for key in row["channels"]}
    need(sorted(membership) == sorted(CHANNELS), "the channel register does not list the 36 channels once each")
    for key, entry in channels.items():
        row = membership[key]
        need(entry["circuit"] == row["label"], "channel {}: circuit {!r} differs from the register {!r}".format(
            key, entry["circuit"], row["label"]))
        entry["group"], entry["circuit_id"] = row["group"], row["id"]
        for end in entry["ends"]:
            need(end["center"] == GATE_CENTER[end["gate"]], "channel {}: gate {} centre differs".format(
                key, end["gate"]))
            need(end["title"] == gates[end["gate"]]["title"], "channel {}: gate {} title differs".format(
                key, end["gate"]))

    entries = {}
    for g in sorted(gates):
        entries["human_design.gates#{}".format(g)] = gates[g]
    for key in sorted(channels, key=lambda k: tuple(int(x) for x in k.split("-"))):
        entries["human_design.channels#{}".format(key)] = channels[key]
    for cid in CENTER_ORDER:
        entries["human_design.centers#{}".format(cid)] = centres[cid]

    pack = {
        "schema": "eshana.content@1",
        "id": "eshana.human_design_atlas",
        "version": "0.1",
        "attribution": ATTRIBUTION,
        "epistemic": "interpretation",
        "entries": entries,
        "tables": {
            "line_lenses": lenses,
            "circuits": circuits,
            "chakras": build_chakras(source),
            "padas": build_padas(source),
            "studies": build_studies(source),
        },
    }
    need(len(pack["tables"]["chakras"]) == 8 and len(pack["tables"]["studies"]) == 15,
         "expected 8 chakra rows and 15 studies")
    check_strings(pack)
    return pack


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="the Human Design Atlas folder")
    parser.add_argument("--check", action="store_true", help="exit 1 if the file on disk differs from a rebuild")
    args = parser.parse_args(argv)

    if not args.source.is_dir():
        if args.check:
            print("human_design_atlas: source folder not found, skipped")
            return 0
        print("human_design_atlas: source folder not found: {}".format(args.source), file=sys.stderr)
        return 2
    try:
        pack = build(args.source)
    except BuildError as error:
        print("human_design_atlas: {}".format(error), file=sys.stderr)
        return 2
    text = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=False) + "\n"

    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("human_design_atlas: {} is out of date; run scripts/build_hd_atlas.py".format(OUT.name))
            return 1
        print("human_design_atlas: up to date")
        return 0

    OUT.write_text(text, encoding="utf-8")
    kinds = [key.split("#")[0].split(".")[1] for key in pack["entries"]]
    tables = pack["tables"]
    print("wrote {} ({:.1f} KB)".format(OUT.name, len(text.encode("utf-8")) / 1024.0))
    print("  entries: {} gates, {} channels, {} centers".format(kinds.count("gates"), kinds.count("channels"),
                                                              kinds.count("centers")))
    print("  tables: {} line lenses, {} circuits ({}), {} chakras, {} padas, {} studies".format(
        len(tables["line_lenses"]), len(tables["circuits"]),
        "/".join(str(len(row["channels"])) for row in tables["circuits"]), len(tables["chakras"]),
        len(tables["padas"]), len(tables["studies"])))
    if STATS["sentences_dropped_for_links"]:
        print("  sentences dropped because they held an outside link: {}".format(
            STATS["sentences_dropped_for_links"]))
    if STATS["inline_pointers"]:
        print("  note titles kept inside sentences: {}".format(", ".join(sorted(set(STATS["inline_pointers"])))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
