"""The offline place finder: names (and historic names) to coordinates and time zones, the `eshana places` command,
`eshana report --city`, and the `eshana new` form's search endpoint."""
import json
import subprocess
import sys
import urllib.request

import pytest

from eshana import places as P


def test_gazetteer_loads_with_countries_and_zones():
    cs = dict(P.countries())
    assert len(cs) > 200 and cs["IN"] == "India" and cs["US"] == "United States"
    z = P.zone_countries()
    assert z["Asia/Kolkata"] == "IN" and z["Europe/London"] == "GB"


@pytest.mark.parametrize("query,country,label,tz", [
    ("Madurai", None, "Madurai, Tamil Nadu, India", "Asia/Kolkata"),
    ("madras", None, "Chennai, Tamil Nadu, India", "Asia/Kolkata"),        # historic name of a large city
    ("Bombay", "IN", "Mumbai, Maharashtra, India", "Asia/Kolkata"),
    ("sao paulo", None, "São Paulo, São Paulo, Brazil", "America/Sao_Paulo"),  # accents folded
    ("San Jose, California", None, "San Jose, California, United States", "America/Los_Angeles"),
])
def test_resolve_known_places(query, country, label, tz):
    p = P.find_place(query, country)
    assert p.label == label and p.timezone == tz
    assert -90 <= p.latitude <= 90 and -180 <= p.longitude <= 180


def test_ambiguous_and_unknown_places_are_refused_not_guessed():
    with pytest.raises(P.AmbiguousPlace) as e:
        P.find_place("Springfield", "US")
    assert len(e.value.candidates) > 2 and "--country" in str(e.value)
    with pytest.raises(LookupError):
        P.find_place("Qqqzzzville")
    with pytest.raises(ValueError):
        P.country_code("Atlantis")


def test_hyderabad_lists_both_countries_largest_first():
    names = [p.label for p in P.search("hyderabad")[:2]]
    assert names == ["Hyderabad, Telangana, India", "Hyderabad, Sindh, Pakistan"]
    assert [p.country for p in P.search("hyderabad", "PK")] == ["PK"] * len(P.search("hyderabad", "PK"))


def run(*args):
    return subprocess.run([sys.executable, "-m", "eshana", *args], capture_output=True, text=True, timeout=120)


def test_places_command():
    r = run("places", "madurai", "--country", "India", "--json")
    rows = json.loads(r.stdout)
    assert r.returncode == 0 and rows[0]["label"] == "Madurai, Tamil Nadu, India" and rows[0]["timezone"] == "Asia/Kolkata"
    assert run("places", "qqqzzzville").returncode == 1
    assert "IN  India" in run("places", "--countries").stdout


def test_report_city_fills_coordinates_zone_and_label(tmp_path):
    out = tmp_path / "c.html"
    r = run("report", "--name", "Asha Rao", "--date", "1990-05-15", "--time", "14:30", "--city", "Chennai",
            "--country", "IN", "--systems", "vedic", "--transit-days", "0", "--progression-years", "0", "-o", str(out))
    assert r.returncode == 0, r.stderr
    assert "place: Chennai, Tamil Nadu, India (13.0878, 80.2785, Asia/Kolkata)" in r.stderr
    page = out.read_text()
    assert "Chennai, Tamil Nadu, India" in page and "Asia/Kolkata" in page
    bad = run("report", "--date", "1990-05-15", "--time", "14:30", "--city", "Springfield", "--country", "US", "-o", str(out))
    assert bad.returncode == 2 and "matches several places" in bad.stderr


def test_report_without_output_writes_a_file_in_a_terminal_and_stdout_when_piped(tmp_path):
    # piped (as here): stdout, as before
    r = run("report", "--date", "2000-01-01", "--time", "12:00", "--tz", "UTC", "--systems", "numerology")
    assert r.returncode == 0 and r.stdout.startswith("<!doctype html>")
    # in a terminal: a file named after the person and date (script(1) gives the command a terminal)
    if sys.platform != "darwin":
        pytest.skip("terminal check uses macOS script(1)")
    cmd = [sys.executable, "-m", "eshana", "report", "--name", "Test Person", "--date", "2000-01-01", "--time", "12:00",
           "--tz", "UTC", "--systems", "numerology"]
    t = subprocess.run(["script", "-q", "/dev/null", *cmd], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert t.returncode == 0, t.stdout
    assert (tmp_path / "test-person-2000-01-01.html").exists(), t.stdout[:300]
    assert "<!doctype" not in t.stdout


def test_new_form_has_the_place_finder_and_its_endpoint_answers():
    from eshana import intake

    srv = None
    try:
        import threading
        from http.server import ThreadingHTTPServer
        from pathlib import Path
        st = intake._State(token="tok123", out=Path("."), out_is_dir=True, defaults={}, report_options={}, library=None)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), intake._handler(st))
        st.host_ok = (f"127.0.0.1:{srv.server_address[1]}",)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}/tok123"
        form = urllib.request.urlopen(base + "/").read().decode()
        assert 'id="place_country"' in form and 'id="place_search"' in form and "GeoNames" in form
        assert 'id="zone-countries"' in form
        hits = json.loads(urllib.request.urlopen(base + "/places?q=madu&country=IN").read())
        assert hits[0]["label"] == "Madurai, Tamil Nadu, India" and hits[0]["timezone"] == "Asia/Kolkata"
        assert json.loads(urllib.request.urlopen(base + "/places?q=madurai&country=XX").read()) == []
    finally:
        if srv:
            srv.shutdown()
