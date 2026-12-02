#!/usr/bin/env python3
"""Write eshana/data/body_atlas.json: the body-correspondence index behind the studio's body pages.

The text comes from the Manifestation Atlas and the Marma and Meridian Atlas around it, two folders of Obsidian
notes written by the ESHANA author. The notes live outside this repository, so the pack is generated here and
committed; pass --source to point at another copy of the Manifestation Atlas folder (its parent folder must hold the
Marma, Channels and Kundalini Gates folders).

What is shipped is an index, not the articles: the seven chakra guides (theme, opening paragraph, question, marma
companions), the names of the 107 marma notes, 14 channels and 17 internal portals, the nerve-function chart as
labels and regions, and one compact row per manifestation note: its name, the one-sentence situation the note
traces, and the chakras, marmas, channel, point, houses and grahas the note itself chose for its reading. Chakra,
marma and channel entries are the notes' editorial reading choices.

What is never shipped: any clinical paragraph, dialogue, case text or reference; links to outside sites; and the
record at the end of each note that keeps the original wording, historical categories and source attributions of
the catalogue it grew from. A manifestation whose title marks a historical named pair, a reservoir label, an
unresolved source term or a quoted personal name is left out entirely, and so is one whose own situation sentence
says the title is a personal or undefined archive name. Four titles that pair two things as the old catalogue did, and
any note whose alias ends in a person's name, are left out as well.

A correspondence here records how these notes read an experience. It does not locate a cause, diagnose a condition
or recommend a treatment. Everything is interpretation (epistemic: interpretation). Edit the notes or this script,
not the JSON.

    python3 scripts/build_body_atlas.py [--source DIR] [--check]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "crates/eshana-python/python/eshana/data/body_atlas.json"
DEFAULT_SOURCE = (Path.home() / "Documents/ChatGPT/Prana Shakthi Yoga & BioSemiotics/Marma and Meridian Atlas"
                  / "Manifestation Atlas")

ATTRIBUTION = {
    "source": "Manifestation Atlas and Marma and Meridian Atlas: study notes written by the ESHANA author "
              "(Neo-Pragnya). Chakra, marma and channel entries are the notes' editorial reading choices.",
    "license": "Apache-2.0 (ESHANA documentation)",
}
CAUTION = ("A correspondence here records how these notes read an experience. It does not locate a cause, diagnose a "
           "condition or recommend a treatment; a new or worrying symptom needs medical assessment.")

CHAKRA_ORDER = ["muladhara", "svadhisthana", "manipura", "anahata", "vishuddhi", "ajna", "sahasrara"]
CHAKRA_SPELLINGS = {
    "muladhara": "muladhara", "svadhisthana": "svadhisthana", "svadhishthana": "svadhisthana",
    "manipura": "manipura", "anahata": "anahata", "vishuddhi": "vishuddhi", "visuddhi": "vishuddhi",
    "vishuddha": "vishuddhi", "visuddha": "vishuddhi", "ajna": "ajna", "sahasrara": "sahasrara",
}
GRAHAS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
REGIONS = ["cranial", "cervical", "thoracic", "lumbar", "sacral"]
EXCLUDE_MARKERS = ("reservoir", "historical named pair", "unresolved source term")
ARCHIVE_NAME = "personal or undefined archive name"
# Titles that pair two things as the old catalogue did, without any marker in the title to say so (reviewed by hand).
HISTORICAL_PAIRS = {"Rickettsia - Alzheimer", "Enterovirus V. Oxiuro", "Enterovirus, Oxiuro", "Lymphatic System, Bronchi"}
FORBIDDEN = ("http", "[[", "]]", "![", "<br", "```", "> [!", "](")

WIKI = re.compile(r"\[\[([^\[\]]+)\]\]")
MD_LINK = re.compile(r"\[[^\[\]]*\]\((?:[^()]|\([^()]*\))*\)")
QUOTED_DOUBLE = re.compile(r"[\"“]([^\"“”]+)[\"”]")
QUOTED_SINGLE = re.compile(r"(?:^|(?<=[\s(]))['‘]([^'‘’\"“”]+)['’\"”]")
SENTENCE_END = re.compile(r"[.?!][”\"’)]*(?=\s|$)")


class BuildError(Exception):
    """A note did not have the shape this script expects."""


def need(condition, message):
    if not condition:
        raise BuildError(message)


def fold(text):
    """Lower case without diacritics, for matching names."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower().strip()


def plain(text):
    """A paragraph as plain text: outside links dropped, wiki links read as their label, markers removed."""
    s = " ".join(text.split())
    s = re.sub(r"<[^>]+>", " ", s)
    s = MD_LINK.sub("", s)
    s = WIKI.sub(lambda m: m.group(1).split("|", 1)[-1], s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"(?<![*\w])\*(?!\s)([^*]+?)(?<!\s)\*(?![*\w])", r"\1", s)
    s = re.sub(r"\s+", " ", s)
    return re.sub(r"\s+([.,;:?!])", r"\1", s).strip()


def body_of(text):
    """The note without its frontmatter."""
    if text.startswith("---"):
        return text.split("\n---", 1)[1].split("\n", 1)[1]
    return text


def frontmatter(text):
    """(title, aliases) from the YAML header; both are written there as JSON strings."""
    title, aliases = None, []
    if text.startswith("---"):
        head = text.split("\n---", 1)[0]
        m = re.search(r"^title:\s*(.+)$", head, flags=re.M)
        if m:
            try:
                title = json.loads(m.group(1))
            except ValueError:
                title = m.group(1).strip().strip('"')
        m = re.search(r"^aliases:\s*(\[.*\])\s*$", head, flags=re.M)
        if m:
            try:
                aliases = [str(a) for a in json.loads(m.group(1))]
            except ValueError:
                aliases = [m.group(1)]
    return title, aliases


def h2_section(body, fragment):
    """The text under the first H2 whose heading contains `fragment`, up to the next H2; '' if absent."""
    m = re.search(r"^## [^\n]*" + re.escape(fragment) + r"[^\n]*\n(.*?)(?=^## |\Z)", body, flags=re.M | re.S)
    return m.group(1) if m else ""


def table_row(section_text, label):
    """The remaining cells of the table row whose first cell is `label`, as one string; '' if absent."""
    m = re.search(r"^\|\s*" + re.escape(label) + r"\s*\|(.*)$", section_text, flags=re.M)
    return m.group(1) if m else ""


def unique(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def first_sentence(text):
    """The first sentence of a paragraph; a full stop after a single capital (as in 'E. coli') does not end it."""
    for m in SENTENCE_END.finditer(text):
        if re.search(r"(?:^|[\s(])(?:[A-Z]|e\.g|i\.e|vs|cf|Dr|St)$", text[:m.start()]):
            continue
        return text[:m.end()].strip()
    return text.strip()


# --- reference lists --------------------------------------------------------------------------------------------

def build_marmas(atlas):
    rows = []
    for path in sorted((atlas / "Marma").glob("Marma - *.md")):
        label = path.stem[len("Marma - "):]
        m = re.match(r"(.+?) \((.+)\)$", label)
        need(m, "{}: unexpected marma file name".format(path.name))
        parts = [p.strip() for p in m.group(2).split(",")]
        sides = [p for p in parts[1:] if p in ("left", "right")]
        need(all(p in ("left", "right") or p.isdigit() for p in parts[1:]) and len(sides) <= 1,
             "{}: unexpected marma qualifier".format(path.name))
        rows.append({"name": m.group(1), "region": parts[0], "side": sides[0] if sides else None, "label": label})
    rows.sort(key=lambda r: r["label"])
    need(len(rows) == 107, "expected 107 marma notes, found {}".format(len(rows)))
    return rows


def build_channels(atlas):
    names = sorted(p.stem[len("Channel - "):] for p in (atlas / "Channels").glob("Channel - *.md"))
    need(len(names) == 14, "expected 14 channel notes, found {}".format(len(names)))
    return [{"name": name, "label": "{} channel".format(name)} for name in names]


def build_portals(atlas):
    names = sorted(p.stem[len("Gate - "):] for p in (atlas / "Kundalini Gates").glob("Gate - *.md"))
    need(len(names) == 17, "expected 17 portal notes, found {}".format(len(names)))
    return names


def build_chakras(source, marma_labels):
    reading = body_of((source / "Manifestation Atlas - Reading chakras and nerve patterns.md").read_text(
        encoding="utf-8"))
    themes = {}
    for m in re.finditer(r"^- \[\[Manifestation chakra guide - ([^\]|]+)(?:\|[^\]]*)?\]\]\s*[—–-]\s*(.+)$",
                         h2_section(reading, "Seven chakra guides"), flags=re.M):
        themes[CHAKRA_SPELLINGS.get(fold(m.group(1)))] = plain(m.group(2))
    need(sorted(themes) == sorted(CHAKRA_ORDER), "the reading note does not list the seven chakra guides")

    guides = {}
    for path in sorted((source / "Chakras").glob("Manifestation chakra guide - *.md")):
        body = body_of(path.read_text(encoding="utf-8"))
        m = re.search(r"^# (.+?) in the Manifestation Atlas\s*$", body, flags=re.M)
        need(m, "{}: unexpected H1".format(path.name))
        name = m.group(1).strip()
        cid = CHAKRA_SPELLINGS.get(fold(name))
        need(cid, "{}: unknown chakra {!r}".format(path.name, name))
        lead = [b.strip() for b in re.split(r"\n\s*\n", body[m.end():].split("\n## ", 1)[0]) if b.strip()]
        intro = [b for b in lead if not b.startswith(("*", "|", ">", "!", "#"))]
        question = [b for b in lead if re.match(r"\*[^*].*\*$", b, flags=re.S)]
        need(intro and len(question) == 1, "{}: intro or question not found".format(path.name))
        marmas = unique(re.findall(r"\[\[Marma - ([^\]|]+)", h2_section(body, "Marma companions")))
        need(marmas and all(label in marma_labels for label in marmas),
             "{}: marma companions missing or unknown: {}".format(path.name, marmas))
        guides[cid] = {"id": cid, "name": name, "theme": themes[cid], "intro": plain(intro[0]),
                       "question": plain(question[0]), "marmas": marmas}
    need(sorted(guides) == sorted(CHAKRA_ORDER), "expected seven chakra guides, found {}".format(sorted(guides)))
    return [guides[cid] for cid in CHAKRA_ORDER]


def build_nerve_chart(source):
    """(rows for the pack, {folded article name: regions})."""
    path = source / "Indexes/Manifestation Atlas - Nerve-function chart.md"
    rows, by_article = [], {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in WIKI.sub(lambda m: m.group(0).replace("|", "\x01"), line).strip("|").split("|")]
        if len(cells) != 3 or cells[0] == "Chart wording" or re.match(r":?-+:?$", cells[0]):
            continue
        regions = [r.strip().lower() for r in cells[1].split(",") if r.strip()]
        need(regions and all(r in REGIONS for r in regions), "{}: unexpected regions {!r}".format(path.name, cells[1]))
        article = re.search(r"\[\[Manifestation - ([^\]\x01]+)", cells[2])
        need(article, "{}: row {!r} has no article".format(path.name, cells[0]))
        rows.append({"label": plain(cells[0]), "regions": regions})
        by_article[fold(article.group(1))] = regions
    need(rows, "{}: no chart rows found".format(path.name))
    return rows, by_article


# --- manifestations ---------------------------------------------------------------------------------------------

def exclusion_reason(title, aliases):
    """Why a note is left out, or None. The frontmatter keeps the quotation marks that file names lose."""
    low = title.lower()
    for marker in EXCLUDE_MARKERS:
        if marker in low:
            return marker
    if title in HISTORICAL_PAIRS or any(re.search(r" - [A-Z][a-zé]+$", x) for x in aliases if x != title):
        return "historical pair"
    for text in [title] + list(aliases):
        # Double quotation marks first, so that a possessive ("Alzheimer's Disease - ...") cannot swallow them. A
        # single mark opens a quotation only at the start of a word. A quoted clinical name of a fear stays.
        for pattern in (QUOTED_DOUBLE, QUOTED_SINGLE):
            for m in pattern.finditer(text):
                if not m.group(1).strip().lower().endswith("phobia"):
                    return "quoted name"
    return None


def chakra_ids(names):
    return unique(cid for cid in (CHAKRA_SPELLINGS.get(fold(n)) for n in names) if cid)


def build_manifestation(path, marma_labels, channel_names, chart, drops):
    text = path.read_text(encoding="utf-8")
    title, aliases = frontmatter(text)
    body = body_of(text)
    if not title:
        m = re.search(r"^# (.+)$", body, flags=re.M)
        need(m, "{}: no title".format(path.name))
        title = m.group(1).strip()
    reason = exclusion_reason(title, aliases)
    if reason:
        return None, title, reason

    row = {"n": title}
    m = re.search(r"^\*\*A situation to trace\*\*\s*·\s*(.+)$", h2_section(body, "Trauma patterns"), flags=re.M)
    if m:
        row["q"] = first_sentence(plain(m.group(1)))
        # A few titles are a bare name from the old catalogue ("Abraham", "Moses (Moisés)"). No quotation marks
        # betray them, but the note says so itself in the situation it traces.
        if ARCHIVE_NAME in row["q"].lower():
            return None, title, "archive name"

    reading = h2_section(body, "Chakra and Marma reading")
    lenses = h2_section(body, "Chakras, Marma and meridians")
    chakras = chakra_ids(re.findall(r"\*\*(.+?)\*\*", table_row(lenses, "Chakra inquiry")))
    if not chakras:
        chakras = chakra_ids(re.findall(r"\[\[Manifestation chakra guide - ([^\]|]+)", reading))

    marmas = unique(re.findall(r"\[\[Marma - ([^\]|]+)", table_row(lenses, "Regional landmark")))
    if not marmas:
        marmas = unique(re.findall(r"\[\[Marma - ([^\]|]+)", reading))
    unknown = [label for label in marmas if label not in marma_labels]
    drops["marma"] += unknown
    marmas = [label for label in marmas if label in marma_labels]

    meridian = table_row(lenses, "Meridian landmark")
    channels = unique(re.findall(r"\[\[Channel - ([^\]|]+)", meridian))
    if not channels:
        channels = unique(re.findall(r"\[\[Channel - ([^\]|]+)", reading))
    unknown = [name for name in channels if name not in channel_names]
    drops["channel"] += unknown
    channels = [name for name in channels if name in channel_names]
    points = unique(re.findall(r"\[\[([A-Z]{2}\d{1,2}) - ", meridian))
    if not points:
        points = unique(re.findall(r"\[\[([A-Z]{2}\d{1,2}) - ", reading))

    chart_row = table_row(h2_section(body, "Grahas, houses"), "Grahas and houses")
    houses = unique(int(n) for n in re.findall(r"\[\[(\d{1,2})(?:st|nd|rd|th) House(?:\|[^\]]*)?\]\]", chart_row))
    need(all(1 <= n <= 12 for n in houses), "{}: house out of range".format(path.name))
    grahas = unique(g for g in (fold(n) for n in re.findall(r"\[\[([A-Z][a-z]+) \([^)\]]+\)(?:\|[^\]]*)?\]\]",
                                                              chart_row)) if g in GRAHAS)

    for key, value in (("c", chakras), ("m", marmas), ("ch", channels), ("p", points), ("h", houses),
                       ("g", grahas), ("r", chart.get(fold(path.stem[len("Manifestation - "):])))):
        if value:
            row[key] = list(value)
    return row, title, None


def build_manifestations(source, marma_labels, channel_names, chart):
    rows, excluded, drops = [], [], {"marma": [], "channel": []}
    paths = sorted((source / "Manifestations").glob("*/Manifestation - *.md"))
    need(paths, "no manifestation notes under {}".format(source / "Manifestations"))
    for path in paths:
        row, title, reason = build_manifestation(path, marma_labels, channel_names, chart, drops)
        if row is None:
            excluded.append((title, reason))
        else:
            rows.append(row)
    rows.sort(key=lambda r: (r["n"].casefold(), r["n"]))
    names = [r["n"] for r in rows]
    need(len(set(names)) == len(names), "duplicate manifestation names: {}".format(
        sorted({n for n in names if names.count(n) > 1})))
    charted = sum(1 for r in rows if "r" in r)
    stats = {"files": len(paths), "excluded": sorted(excluded, key=lambda e: e[0].casefold()), "drops": drops,
             "chart_rows_unmatched": len(chart) - charted}
    return rows, stats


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
    atlas = source.parent
    for folder in (atlas / "Marma", atlas / "Channels", atlas / "Kundalini Gates", source / "Chakras",
                   source / "Manifestations"):
        need(folder.is_dir(), "folder not found: {}".format(folder))
    marmas = build_marmas(atlas)
    marma_labels = {r["label"] for r in marmas}
    channels = build_channels(atlas)
    nerve_chart, chart = build_nerve_chart(source)
    manifestations, stats = build_manifestations(source, marma_labels, {c["name"] for c in channels}, chart)
    pack = {
        "schema": "eshana.body_atlas@1",
        "id": "eshana.body_atlas",
        "version": "0.1",
        "attribution": ATTRIBUTION,
        "epistemic": "interpretation",
        "caution": CAUTION,
        "chakras": build_chakras(source, marma_labels),
        "marmas": marmas,
        "channels": channels,
        "portals": build_portals(atlas),
        "nerve_chart": nerve_chart,
        "manifestations": manifestations,
    }
    check_strings(pack)
    return pack, stats


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="the Manifestation Atlas folder")
    parser.add_argument("--check", action="store_true", help="exit 1 if the file on disk differs from a rebuild")
    args = parser.parse_args(argv)

    if not args.source.is_dir():
        if args.check:
            print("body_atlas: source folder not found, skipped")
            return 0
        print("body_atlas: source folder not found: {}".format(args.source), file=sys.stderr)
        return 2
    try:
        pack, stats = build(args.source)
    except BuildError as error:
        print("body_atlas: {}".format(error), file=sys.stderr)
        return 2
    text = json.dumps(pack, ensure_ascii=False, indent=1, sort_keys=False) + "\n"

    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("body_atlas: {} is out of date; run scripts/build_body_atlas.py".format(OUT.name))
            return 1
        print("body_atlas: up to date")
        return 0

    OUT.write_text(text, encoding="utf-8")
    rows = pack["manifestations"]
    print("wrote {} ({:.1f} KB)".format(OUT.name, len(text.encode("utf-8")) / 1024.0))
    print("  {} chakras, {} marmas, {} channels, {} portals, {} nerve-chart rows".format(
        len(pack["chakras"]), len(pack["marmas"]), len(pack["channels"]), len(pack["portals"]),
        len(pack["nerve_chart"])))
    print("  manifestations: {} notes, {} kept, {} excluded".format(stats["files"], len(rows),
                                                                    len(stats["excluded"])))
    print("  fields: " + ", ".join("{} {}".format(key, sum(1 for r in rows if key in r))
                                   for key in ("q", "c", "m", "ch", "p", "h", "g", "r")))
    reasons = {}
    for _, reason in stats["excluded"]:
        reasons[reason] = reasons.get(reason, 0) + 1
    print("  excluded by reason: " + ", ".join("{} {}".format(k, v) for k, v in sorted(reasons.items())))
    print("  excluded, first 15: " + "; ".join(title for title, _ in stats["excluded"][:15]))
    for kind in ("marma", "channel"):
        if stats["drops"][kind]:
            print("  unknown {} links dropped: {} ({})".format(kind, len(stats["drops"][kind]),
                                                               ", ".join(sorted(set(stats["drops"][kind])))))
    if stats["chart_rows_unmatched"]:
        print("  nerve-chart rows without a kept manifestation: {}".format(stats["chart_rows_unmatched"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
