"""`eshana studio`: the local app. A real server on the loopback interface, driven over HTTP."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from eshana import app as A


@pytest.fixture()
def served(tmp_path):
    ready, stop, box = threading.Event(), threading.Event(), {}

    def on_ready(url):
        box["url"] = url
        ready.set()

    th = threading.Thread(target=A.serve, kwargs={"library": tmp_path / "people.json", "open_browser": False, "on_ready": on_ready,
                                                  "stop": stop, "report_options": {"transit_days": 0, "progression_years": 0}}, daemon=True)
    th.start()
    assert ready.wait(10)
    yield box["url"], tmp_path / "people.json"
    stop.set()
    th.join(10)


def call(url, body=None, headers=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw, code, ctype = r.read(), r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        raw, code, ctype = e.read(), e.code, e.headers.get("Content-Type", "")
    return code, (json.loads(raw) if "json" in ctype else raw.decode("utf-8", "replace"))


ASHA = {"name": "Asha", "date": "1990-05-15", "time": "14:30", "timezone": "Asia/Kolkata", "latitude": 28.6139, "longitude": 77.2090, "place_label": "New Delhi"}
RAVI = {"name": "Ravi", "date": "1992-08-20", "time": "09:15", "timezone": "Asia/Kolkata", "latitude": 19.076, "longitude": 72.8777}


def test_people_are_kept_in_the_library_file_and_checked_by_the_engine(served):
    url, lib = served
    assert call(url + "api/people") == (200, [])
    code, saved = call(url + "api/people", ASHA)
    assert code == 200 and saved["revision"] == 1 and saved["resolved"]["birth_utc"].startswith("1990-05-15T09:00:00")
    code, again = call(url + "api/people", {**ASHA, "time": "14:31"})
    assert code == 200 and again["revision"] == 2  # a change is a new revision; nothing is overwritten
    assert [p["name"] for p in call(url + "api/people")[1]] == ["Asha"]
    assert len(json.loads(lib.read_text())["profiles"]["Asha"]) == 2
    # a clock time that never happened is the engine's refusal, with its code
    code, err = call(url + "api/people", {"name": "Gap", "date": "2021-03-14", "time": "02:30", "timezone": "America/New_York"})
    assert code == 422 and err["code"] == "ESH-TIME-NONEXISTENT"
    code, err = call(url + "api/people", {"name": "", "date": "2000-01-01"})
    assert code == 400 and "name" in err["message"]
    code, err = call(url + "api/people", {"name": "Half", "date": "2000-01-01", "timezone": "UTC", "latitude": 10})
    assert code == 400 and "both" in err["message"]


def test_a_person_s_studio_has_the_three_d_page_and_is_live_when_the_engine_is_built(served):
    url, _ = served
    call(url + "api/people", ASHA)
    call(url + "api/people", RAVI)
    code, page = call(url + "chart/Asha")
    assert code == 200 and page.startswith("<!doctype html>") and 'id="human-design-3d"' in page
    assert ('id="eshana-engine"' in page) == A.has_engine()  # live when the build carries the browser engine (make wasm)
    code, both = call(url + "chart/Asha?partner=Ravi")
    assert code == 200 and '"connection"' in both and "Asha · with Ravi" in both
    assert call(url + "chart/Nobody")[0] == 404
    home = call(url)[1]
    assert "ESHANA STUDIO" in home and "people.json" in home
    # comparing two people is a choice: an unticked checkbox on the page, and the row offers it only when ticked
    assert '<input type="checkbox" id="compare">' in home and "comparing() && others.length" in home


def test_the_api_answers_with_the_engine_and_the_notes(served):
    url, _ = served
    code, env = call(url + "api/execute", {"op": "human_design", "when": {"utc": "2000-01-01T12:00:00Z"}})
    assert code == 200 and env["kind"] == "human_design" and env["derived_attributes"][1]["id"] == "human_design.flow"
    code, err = call(url + "api/execute", {"op": "human_design", "when": {"date": "2000-01-01", "timezone": "UTC"}})
    assert code == 422 and err["code"] == "ESH-TIME-UNCERTAIN"
    code, note = call(url + "api/atlas/human-design?id=human_design.gates%2341")
    assert code == 200 and note["text"]["gate"] == 41 and note["attribution"]["source"] and note["epistemic"] == "interpretation"
    assert len(call(url + "api/atlas/human-design")[1]["ids"]) == 109
    assert call(url + "api/atlas/human-design?id=human_design.gates%2399")[0] == 404
    code, hits = call(url + "api/atlas/body?q=vertigo")
    assert code == 200 and hits[0]["name"] == "Vertigo" and hits[0]["caution"]
    assert call(url + "api/info")[1]["human_design_structure"]["channels"][0]["id"] == "1-8"
    assert call(url + "places?q=madurai")[1][0]["timezone"] == "Asia/Kolkata"


def test_only_this_machine_and_this_token_are_answered(served):
    url, _ = served
    port = url.split(":")[2].split("/")[0]
    assert call(f"http://127.0.0.1:{port}/wrong-token/api/people")[0] == 404
    assert call(url + "api/people", headers={"Host": "evil.example"})[0] == 403
    assert call(url + "api/people", ASHA, headers={"Origin": "http://evil.example"})[0] == 403
    assert call(url + "api/execute", {"x": "y" * (A.MAX_BODY + 10)})[0] == 413
    assert call(url + "api/nope")[0] == 404
