"""Who a chart matches (match_scan): 108 nakshatra padas, roles, cancellations, and the report's matching page data."""
import pytest

from eshana import ChartEngine, Context, EshanaError
from eshana.report import envelopes_for

# a sample birth with the Moon in Swati pada 1 (Libra 7.9°)
CTX = Context.from_local_birth("1988-03-07", "21:00", "Asia/Kolkata", 13.08, 80.27)


def scan(role):
    r = ChartEngine().match_scan(CTX, role=role)
    assert r["kind"] == "match_scan"
    assert len(r["scans"]) == 1
    return r["scans"][0]


def find(sc, nakshatra, pada):
    return next(c for c in sc["candidates"] if c["candidate"]["nakshatra"] == nakshatra and c["candidate"]["pada"] == pada)


def test_every_pada_once_and_the_roles():
    sc = scan("bride")
    assert sc["role"] == "bride"
    assert sc["moon"]["nakshatra"] == "Swati" and sc["moon"]["pada"] == 1
    assert len(sc["candidates"]) == 108
    assert sum(sc["summary"].values()) == 108
    # as the bride, every candidate is the groom
    assert {c["bride_moon"]["nakshatra"] for c in sc["candidates"]} == {"Swati"}
    g = scan("groom")
    assert {c["groom_moon"]["nakshatra"] for c in g["candidates"]} == {"Swati"}
    both = ChartEngine().match_scan(CTX)
    assert [s["role"] for s in both["scans"]] == ["bride", "groom"]
    with pytest.raises(EshanaError):
        ChartEngine().match_scan(CTX, role="partner")


def test_cancellations_follow_the_stated_rules():
    sc = scan("bride")
    dosha = lambda c, i: next(d for d in c["doshas"] if d["id"] == i)
    # Vishakha 1-3 are in Libra like Swati: the shared Antya nadi is cancelled (same sign, different nakshatra)
    v1 = find(sc, "Vishakha", 1)
    assert dosha(v1, "nadi")["present"] and dosha(v1, "nadi")["cancelled_by"] == ["same_sign_different_nakshatra"]
    assert v1["verdict"] != "not_advised"
    # a cancelled Nadi counts in full: 8 of 8, with the table's 0 beside it
    assert dosha(v1, "nadi")["kuta"] == {"score": 8.0, "max": 8.0, "table": 0.0}
    assert v1["ashtakoota"]["kootas"]["nadi"] == 8 and "nadi" in v1["ashtakoota"]["restored"]
    assert v1["ashtakoota"]["total"] == v1["ashtakoota"]["table_total"] + 8 and v1["ashtakoota"]["restored"] == ["nadi"]
    # the Gana (Deva with Rakshasa) has no cancellation: it stands, keeps its table score, and does not block
    assert dosha(v1, "gana")["stands"] and dosha(v1, "gana")["checks"] == []
    assert dosha(v1, "gana")["kuta"]["score"] == dosha(v1, "gana")["kuta"]["table"] and "gana" not in v1["blocking"]
    assert v1["reasons"][0].startswith("No blocking dosha stands")
    # Vishakha 4 is in Scorpio: no relief applies, the nadi dosha stands and blocks, and the reason says why
    v4 = find(sc, "Vishakha", 4)
    assert dosha(v4, "nadi")["stands"] and v4["verdict"] == "not_advised" and "nadi" in v4["blocking"]
    assert v4["reasons"][0].startswith("Nāḍī dosha stands") and "Libra is ruled by Venus, Scorpio by Mars" in v4["reasons"][0]
    assert not any(c["holds"] for c in dosha(v4, "nadi")["checks"])
    # the person's own star in another pada: nadi cancelled by the different pada, but the shared rajju blocks
    s2 = find(sc, "Swati", 2)
    assert "same_nakshatra_different_pada" in dosha(s2, "nadi")["cancelled_by"]
    assert s2["blocking"] == ["rajju"] and s2["eka_nakshatra"]
    assert s2["reasons"][0].startswith("Rajju dosha stands")
    # Rohini and Swati are a vedha pair
    assert "vedha" in find(sc, "Rohini", 1)["blocking"]
    # Punarvasu (Gemini) is 5/9 from Libra: Bhakoot has no cancellation, so it stands (Mercury and Venus being friends
    # does not lift it), scores 0 of 7 and does not block
    p1 = find(sc, "Punarvasu", 1)
    assert dosha(p1, "bhakoot")["stands"] and dosha(p1, "bhakoot")["cancelled_by"] == []
    assert dosha(p1, "bhakoot")["kuta"] == {"score": 0.0, "max": 7.0, "table": 0.0}
    assert p1["ashtakoota"]["total"] == p1["ashtakoota"]["table_total"] and p1["verdict"] != "not_advised"
    # Krittika 2 is in Taurus, ruled by Venus like Libra: the shared Antya nadi is cancelled by the common lord
    assert dosha(find(sc, "Krittika", 2), "nadi")["cancelled_by"] == ["same_sign_lord"]
    # Shravana 1 is in Capricorn: Saturn and Venus are friends, which does not cancel Nadi, so it stands
    sh = find(sc, "Shravana", 1)
    assert dosha(sh, "nadi")["stands"] and sh["verdict"] == "not_advised"


def test_the_report_scans_by_gender():
    envs = envelopes_for(CTX, name="Example", gender="female", systems=("vedic",))
    assert [s["role"] for s in envs["match_scan"]["scans"]] == ["bride"]
    envs = envelopes_for(CTX, name="Example", systems=("vedic",))
    assert [s["role"] for s in envs["match_scan"]["scans"]] == ["bride", "groom"]
