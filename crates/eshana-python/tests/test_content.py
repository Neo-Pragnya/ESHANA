"""Attributed content stays beside the engine's output, keyed by factor ids the engine really produces."""
import pytest

from eshana import ChartEngine, Context
from eshana import content as C

CTX = Context.from_local_birth("1990-05-15", "14:30", "Asia/Kolkata", 28.6139, 77.2090)


@pytest.fixture(scope="module")
def known():
    return C.known_factor_ids()


def test_bundled_reading_notes_are_a_valid_attributed_pack(known):
    pack = C.from_reading_reference()
    assert C.validate(pack, known) == []
    assert len(pack["entries"]) >= 40


def test_unknown_ids_and_missing_attribution_are_refused(known):
    bad = {"schema": C.SCHEMA, "attribution": {"source": "x"}, "entries": {"vedic.yogas#no_such_yoga": "…"}}
    problems = C.validate(bad, known)
    assert any("license" in p for p in problems) and any("no_such_yoga" in p for p in problems)


def test_attach_never_touches_the_envelope():
    env = ChartEngine().vedic_chart(CTX, ayanamsha="lahiri", features=["yogas"]).raw
    before = repr(env)
    out = C.attach(env, [C.from_reading_reference()])
    assert repr(env) == before
    assert out["envelope"]["interpretations"] == [] and out["envelope"] == env
    present = set(C.facts_in(env))
    assert out["content"] and all(c["factor_id"] in present and c["attribution"]["source"] for c in out["content"])


def test_naming_is_one_to_one_for_signs():
    for scheme in ("iast", "english", "devanagari"):
        n = C.Naming(scheme)
        assert [n.sign_index(n.sign(i)) for i in range(12)] == list(range(12))
        assert n.body("saturn") != "saturn"
    with pytest.raises(C.ContentError):
        C.Naming("klingon")


# ── Human Design and body notes ──────────────────────────────────────────────────────────────────────────────────
def test_human_design_ids_come_from_the_engine_structure(known):
    ids = C.human_design_factor_ids()
    assert len([i for i in ids if i.startswith("human_design.gates#")]) == 64
    assert len([i for i in ids if i.startswith("human_design.channels#")]) == 36
    assert len([i for i in ids if i.startswith("human_design.centers#")]) == 9
    assert {"human_design.channels#30-41", "human_design.centers#solar_plexus", "human_design.gates#64"} <= ids <= known


def test_human_design_notes_are_a_valid_pack_covering_every_factor(known):
    pack = C.from_human_design_atlas()
    assert C.validate(pack, known) == []
    assert set(pack["entries"]) == C.human_design_factor_ids()
    assert pack["epistemic"] == "interpretation" and pack["attribution"]["license"]
    structure = ChartEngine.info()["human_design_structure"]
    for c in structure["centers"]:  # the notes place every gate in the centre the engine does
        for g in c["gates"]:
            assert pack["entries"][f"human_design.gates#{g}"]["center"] == c["id"]
            assert len(pack["entries"][f"human_design.gates#{g}"]["lines"]) == 6
    for ch in structure["channels"]:  # and every channel in the circuit the engine does
        assert pack["entries"][f"human_design.channels#{ch['id']}"]["circuit_id"] == ch["circuit"]
    assert len(pack["tables"]["padas"]) == 108 and len(pack["tables"]["chakras"]) == 8


def test_notes_attach_to_the_factors_of_a_chart():
    env = ChartEngine().human_design(Context.from_utc("2000-01-01T12:00:00Z"))
    out = C.attach(env, [C.from_human_design_atlas()])
    got = {c["factor_id"] for c in out["content"]}
    assert {"human_design.channels#13-33", "human_design.gates#41", "human_design.centers#throat"} <= got
    assert "human_design.centers#head" not in got  # the Head is open in this chart
    assert out["envelope"]["interpretations"] == [] and all(c["epistemic"] == "interpretation" for c in out["content"])


def test_packs_ship_no_links_or_markup():
    def strings(x):
        if isinstance(x, str):
            yield x
        elif isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from strings(v)
        elif isinstance(x, list):
            for v in x:
                yield from strings(v)
    for pack in (C.from_human_design_atlas(), C.body_atlas()):
        for s in strings(pack):
            assert not any(bad in s for bad in ("http", "[[", "]]", "![", "<br", "```", "> [!")), s[:80]


def test_body_notes_are_consistent_and_cautioned():
    atlas = C.body_atlas()
    assert len(atlas["chakras"]) == 7 and len(atlas["marmas"]) == 107 and len(atlas["channels"]) == 14
    assert "does not" in atlas["caution"] and atlas["epistemic"] == "interpretation"
    marmas, chakras = {m["label"] for m in atlas["marmas"]}, {c["id"] for c in atlas["chakras"]}
    channels = {c["name"] for c in atlas["channels"]}
    for m in atlas["manifestations"]:
        assert set(m.get("c", [])) <= chakras and set(m.get("m", [])) <= marmas and set(m.get("ch", [])) <= channels, m["n"]
        assert "Reservoir" not in m["n"]
    # what the Human Design notes point at in the body exists in the body notes
    hd = C.from_human_design_atlas()
    for row in hd["tables"]["padas"]:
        assert row["marma"] is None or row["marma"] in marmas
    for k, e in hd["entries"].items():
        if k.startswith("human_design.centers#"):
            assert e["companions"]["marma"] in marmas and e["companions"]["channel"] in channels


def test_body_lookup_finds_by_name_and_carries_the_caution():
    hits = C.body_lookup("vertigo")
    assert hits and hits[0]["name"] == "Vertigo" and hits[0]["chakras"] and hits[0]["caution"]
    assert hits[0]["attribution"]["source"] and hits[0]["attribution"]["license"]
    assert C.body_lookup("") == [] and C.body_lookup("zzzz-no-such") == []
    assert len(C.body_lookup("a", limit=5)) == 5
