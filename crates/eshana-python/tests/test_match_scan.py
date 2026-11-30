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
    assert v1["ashtakoota"]["adjusted"] > v1["ashtakoota"]["total"]
    # Vishakha 4 is in Scorpio: no relief applies, the nadi dosha stands and blocks
    v4 = find(sc, "Vishakha", 4)
    assert dosha(v4, "nadi")["stands"] and v4["verdict"] == "not_advised" and "nadi" in v4["blocking"]
    # the person's own star in another pada: nadi cancelled by the different pada, but the shared rajju blocks
    s2 = find(sc, "Swati", 2)
    assert "same_nakshatra_different_pada" in dosha(s2, "nadi")["cancelled_by"]
    assert s2["blocking"] == ["rajju"] and s2["eka_nakshatra"]
    # Rohini and Swati are a vedha pair
    assert "vedha" in find(sc, "Rohini", 1)["blocking"]
    # Punarvasu (Gemini) is 5/9 from Libra, but Mercury and Venus are mutual friends: bhakoot cancelled
    p1 = find(sc, "Punarvasu", 1)
    assert dosha(p1, "bhakoot")["cancelled_by"] == ["friendly_sign_lords"]
    assert p1["verdict"] == "excellent"


def test_the_report_scans_by_gender():
    envs = envelopes_for(CTX, name="Example", gender="female", systems=("vedic",))
    assert [s["role"] for s in envs["match_scan"]["scans"]] == ["bride"]
    envs = envelopes_for(CTX, name="Example", systems=("vedic",))
    assert [s["role"] for s in envs["match_scan"]["scans"]] == ["bride", "groom"]
