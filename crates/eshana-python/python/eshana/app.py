"""The studio as a local app: ``eshana studio``.

``eshana report`` writes one file for one birth and ``eshana new`` asks for one birth and stops. This command stays:
it keeps a library of people (the revisioned profile file of :mod:`eshana.profiles`), opens anyone's studio with the
engine embedded, lays one person's chart over another's, and answers a small JSON API, so the same engine and the
same notes can be used from a page, a notebook or a script on this machine.

What runs where:

- **Front end.** The studio itself (every page of ``eshana report``, with the 3D Human Design page) and a home page
  that lists the people in the library and takes a new birth. Comparing two people is not offered by default: the
  home page has a checkbox, *Compare two people (matching and synastry)*, and only when it is ticked does each row
  offer *Compare with…*, which opens the first person's studio with the second as the partner.
- **Back end.** A server bound to ``127.0.0.1`` only. It runs the engine in this process, reads and appends to the
  library file, and serves the notes. Every URL carries a random token, and a request with another ``Host`` or
  ``Origin`` is refused, so other sites and other users of the machine cannot use it.
- **Storage.** One JSON file, named when the command starts (``--library``, default ``eshana-library.json`` in the
  current folder). Nothing else is written, and nothing leaves the machine.

The API, under ``/<token>/api``:

=========================  ==========================================================================================
``GET  people``            the library: every person's latest revision
``POST people``            add a person or a new revision (JSON: name, date, time, timezone or utc_offset_minutes,
                           latitude, longitude, place_label, notes); the engine checks the civil time
``POST execute``           any engine request (the JSON the CLI and Python build), answered with the engine's envelope
``GET  atlas/human-design`` the Human Design notes: ``?id=human_design.gates%2341`` for one entry, or the list of ids
``GET  atlas/body``        the body notes: ``?q=vertigo`` searches the register by name
``GET  info``              engine version, operations, the Human Design structure
=========================  ==========================================================================================
"""
from __future__ import annotations

import html
import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlsplit

MAX_BODY = 256 * 1024
PERSON_FIELDS = ("date", "time", "timezone", "utc_offset_minutes", "fold", "latitude", "longitude", "place_label", "notes")
EXIT_INTERRUPTED = 130


class _State:
    def __init__(self, library: Path, report_options: Dict[str, Any]):
        from .profiles import ProfileLibrary

        self.token = secrets.token_urlsafe(18)
        self.library = ProfileLibrary(library)
        self.report_options = report_options
        self.lock = threading.Lock()
        self.cache: Dict[Tuple[Any, ...], bytes] = {}
        self.host_ok: Tuple[str, ...] = ()


def _people(state: _State) -> List[Dict[str, Any]]:
    out = []
    for name in state.library.names():
        rev = state.library.get(name)
        out.append({"name": name, "revision": rev["revision"], "saved_at": rev.get("saved_at"), "fields": rev["fields"],
                    "resolved": rev["resolved"]})
    return out


def save_person(state: _State, data: Dict[str, Any]) -> Dict[str, Any]:
    """Add a person or a revision. Raises ``ValueError`` for a bad field and :class:`eshana.EshanaError` when the engine
    refuses the civil time (a gap, an overlap without a fold policy, no zone)."""
    name = str(data.get("name") or "").strip()
    if not name or len(name) > 80:
        raise ValueError("a name of 1 to 80 characters is required")
    fields: Dict[str, Any] = {}
    for k in PERSON_FIELDS:
        v = data.get(k)
        if v is None or v == "":
            continue
        if k in ("latitude", "longitude"):
            v = float(v)
        elif k == "utc_offset_minutes":
            v = int(v)
        else:
            v = str(v).strip()
        fields[k] = v
    if not fields.get("date"):
        raise ValueError("a birth date (YYYY-MM-DD) is required")
    if ("latitude" in fields) != ("longitude" in fields):
        raise ValueError("give both latitude and longitude, or neither")
    if "latitude" in fields and not (-90 <= fields["latitude"] <= 90 and -180 <= fields["longitude"] <= 180):
        raise ValueError("latitude is -90 to 90 and longitude -180 to 180")
    with state.lock:
        import datetime as _dt

        rev = state.library.save(name, saved_at=_dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **fields)
        state.cache.clear()
    return {"name": name, "revision": rev["revision"], "fields": rev["fields"], "resolved": rev["resolved"]}


def _context(state: _State, name: str) -> Tuple[Any, Dict[str, Any]]:
    """The person's birth as the charts use it: the stored civil input when there is a birth time (so the report can
    show local time), or the date alone when there is none."""
    from . import Context

    rev = state.library.get(name)
    f = rev["fields"]
    if f.get("timezone") or f.get("utc_offset_minutes") is not None:
        ctx = Context.from_local_birth(f["date"], f.get("time"), f.get("timezone"), f.get("latitude"), f.get("longitude"),
                                       utc_offset_minutes=f.get("utc_offset_minutes"), fold=f.get("fold"))
    else:
        ctx = state.library.context(name)
    return ctx, rev


def studio_page(state: _State, name: str, partner: Optional[str] = None) -> bytes:
    """A person's studio, with the engine embedded (when this build has it) and, when a partner is named, the two
    charts compared."""
    from .report import birth_report

    with state.lock:
        ctx, rev = _context(state, name)
        prev = None
        if partner:
            pctx, prev = _context(state, partner)
        key = (name, rev["revision"], partner, prev and prev["revision"])
        if key not in state.cache:
            opts = dict(state.report_options)
            if partner:
                opts["partner"] = pctx
            f = rev["fields"]
            page = birth_report(ctx, name=name, place_label=f.get("place_label"), live=has_engine(),
                                title=f"{name} · with {partner}" if partner else None, **opts)
            if len(state.cache) > 24:
                state.cache.clear()
            state.cache[key] = page.encode("utf-8")
        return state.cache[key]


def has_engine() -> bool:
    """Whether this build carries the engine for the browser (every wheel does; a source checkout has it after
    ``make wasm``). Without it a studio is served as a plain report: it shows what was computed and cannot recompute."""
    from importlib import resources

    try:
        return resources.files("eshana").joinpath("data/eshana_engine.wasm").is_file()
    except (OSError, ModuleNotFoundError):  # pragma: no cover
        return False


def _esc(v: Any) -> str:
    return html.escape("" if v is None else str(v), quote=True)


_CSS = """:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#070a1c;color:#eef0ff;font:15px/1.5 Inter,"Segoe UI",system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 22px 60px}h1{letter-spacing:.14em;font-size:20px;margin:0 0 4px}h2{font-size:15px;letter-spacing:.1em;text-transform:uppercase;color:#9aa1c7;margin:28px 0 10px}
p.lead{color:#9aa1c7;margin:0 0 18px}.card{background:#141838;border:1px solid rgba(160,170,230,.18);border-radius:16px;padding:14px 16px;margin-bottom:12px}
.person{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}.person b{font-size:17px}.person .meta{color:#9aa1c7;font-size:13px;flex:1;min-width:200px}
a.btn,button{border:1px solid rgba(160,170,230,.3);background:#1b2152;color:#eef0ff;border-radius:999px;padding:6px 14px;font:inherit;font-size:13px;cursor:pointer;text-decoration:none}
a.btn.primary,button.primary{background:#f2a33a;border-color:#f2a33a;color:#1b1205;font-weight:700}a.btn:hover,button:hover{border-color:#f2a33a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px 14px}label{display:block;font-size:12.5px;color:#9aa1c7;margin-bottom:3px}
label.check{display:inline-flex;align-items:center;gap:8px;font-size:14px;color:#eef0ff;margin:0 0 6px;cursor:pointer}label.check input{width:auto;margin:0;accent-color:#f2a33a}
.person select.with{width:auto;border-radius:999px;padding:6px 12px;font-size:13px}#compare-hint{margin:0 0 12px}
input,select{width:100%;background:#0d1230;border:1px solid rgba(160,170,230,.3);border-radius:10px;padding:7px 9px;color:#eef0ff;font:inherit}
.wide{grid-column:1/-1}.err{color:#ff8a8a;min-height:1.4em;margin:8px 0}.hint{color:#9aa1c7;font-size:12.5px;margin:6px 0 0}code{background:#0d1230;border-radius:6px;padding:1px 6px}
footer{color:#9aa1c7;font-size:12.5px;margin-top:26px}"""

_JS = """const base = location.pathname.replace(/\\/$/, ''), $ = (q) => document.querySelector(q);
async function api(path, body) { const r = await fetch(base + '/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {}); return [r.ok, await r.json()]; }
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
// comparing two people is asked for, not offered by default; the choice is kept in this browser
const comparing = () => $('#compare').checked;
try { $('#compare').checked = localStorage.getItem('eshana-studio-compare') === '1'; } catch (e) { /* private mode */ }
$('#compare').addEventListener('change', () => { try { localStorage.setItem('eshana-studio-compare', comparing() ? '1' : '0'); } catch (e) { /* ignore */ } people(); });
async function people() {
  const [, list] = await api('people'), box = $('#people');
  if (!list.length) { box.innerHTML = '<p class="hint">Nobody yet. Add a birth below.</p>'; return; }
  box.innerHTML = list.map(p => { const f = p.fields, u = base + '/chart/' + encodeURIComponent(p.name), others = list.filter(o => o.name !== p.name);
    return `<div class="card person" data-name="${esc(p.name)}"><b>${esc(p.name)}</b><span class="meta">${esc(f.date)} ${esc(f.time || '(time unknown)')} · ${esc(f.timezone || (f.utc_offset_minutes != null ? 'UTC' + (f.utc_offset_minutes >= 0 ? '+' : '') + f.utc_offset_minutes + ' min' : ''))}${f.place_label ? ' · ' + esc(f.place_label) : ''} · revision ${p.revision}</span>
      <a class="btn primary" href="${u}">Open studio</a><a class="btn" href="${u}#/human-design-3d">Human Design in 3D</a>
      ${comparing() && others.length ? `<select class="with" aria-label="Compare ${esc(p.name)} with" onchange="if (this.value) location.href = '${u}?partner=' + encodeURIComponent(this.value) + '#/matching'"><option value="">Compare with…</option>${others.map(o => `<option>${esc(o.name)}</option>`).join('')}</select>` : ''}</div>`; }).join('');
  $('#compare-hint').hidden = !comparing(); $('#compare-hint').textContent = list.length < 2 ? 'Add a second person to compare two charts.' : 'Choose who to compare with on a person’s row. The studio opens on Matching; the connection chart is under Human Design in 3D, Overlay.';
}
$('#add').addEventListener('submit', async (e) => {
  e.preventDefault(); const d = Object.fromEntries(new FormData(e.target).entries()); for (const k in d) if (d[k] === '') delete d[k];
  const [ok, res] = await api('people', d); $('#err').textContent = ok ? '' : (res.code ? res.code + ': ' : '') + res.message;
  if (ok) { e.target.reset(); people(); }
});
let timer = 0;
$('#place_search').addEventListener('input', (e) => { clearTimeout(timer); const q = e.target.value.trim(); if (q.length < 2) return;
  timer = setTimeout(async () => { const r = await fetch(base + '/places?q=' + encodeURIComponent(q)), hits = await r.json(); window.hits = hits;
    $('#place_hits').innerHTML = hits.map(h => `<option value="${esc(h.label)}"></option>`).join(''); const hit = hits.find(h => h.label === e.target.value);
    if (hit) { const f = $('#add'); f.latitude.value = hit.latitude; f.longitude.value = hit.longitude; f.timezone.value = hit.timezone; f.place_label.value = hit.label; } }, 150); });
$('#place_search').addEventListener('change', (e) => { const hit = (window.hits || []).find(h => h.label === e.target.value); if (hit) { const f = $('#add'); f.latitude.value = hit.latitude; f.longitude.value = hit.longitude; f.timezone.value = hit.timezone; f.place_label.value = hit.label; } });
people();"""


def render_home(state: _State) -> str:
    """The home page: who is in the library, and a form for a new birth."""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESHANA Studio</title><style>{_CSS}</style></head><body><main>
<h1>ESHANA STUDIO</h1><p class="lead">Charts for the people in your library, computed on this machine. Library: <code>{_esc(state.library.path)}</code></p>
<h2>People</h2>
<label class="check"><input type="checkbox" id="compare"> Compare two people (matching and synastry)</label>
<p class="hint" id="compare-hint" hidden></p>
<div id="people"></div>
<h2>Add a birth</h2>
<form id="add" class="card" autocomplete="off"><div class="grid">
<div><label for="name">Name</label><input id="name" name="name" required maxlength="80"></div>
<div><label for="date">Birth date</label><input id="date" name="date" type="date" required></div>
<div><label for="time">Birth time (leave empty if unknown)</label><input id="time" name="time" type="time" step="1"></div>
<div class="wide"><label for="place_search">Find the birth place (offline gazetteer)</label><input id="place_search" type="search" list="place_hits" placeholder="Type a town or city, e.g. Madurai"><datalist id="place_hits"></datalist></div>
<div><label for="place_label">Place name</label><input id="place_label" name="place_label"></div>
<div><label for="timezone">Time zone</label><input id="timezone" name="timezone" placeholder="Asia/Kolkata" required></div>
<div><label for="latitude">Latitude (°, north +)</label><input id="latitude" name="latitude" type="number" step="any" min="-90" max="90"></div>
<div><label for="longitude">Longitude (°, east +)</label><input id="longitude" name="longitude" type="number" step="any" min="-180" max="180"></div>
</div><p class="err" id="err" role="alert"></p><button class="primary" type="submit">Save and list</button>
<p class="hint">The engine checks the civil time (a clock time that never happened, or happened twice, is refused with its reason). Human Design needs the birth time; houses need the place.</p></form>
<footer>Served only to this machine (127.0.0.1). Stop it with Ctrl-C in the terminal. The same engine answers <code>POST {_esc('/' + state.token)}/api/execute</code>.</footer>
</main><script>{_JS}</script></body></html>"""


def _handler(state: _State) -> type:
    from . import EshanaError, execute
    from .profiles import ProfileError

    class H(BaseHTTPRequestHandler):
        server_version = "eshana-studio"
        sys_version = ""

        def log_message(self, *a: Any) -> None:  # quiet: the terminal shows the URL only
            pass

        def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8", strict: bool = True) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("X-Frame-Options", "DENY")
            if strict:
                self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                                 "script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, code: int, obj: Any) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _guard(self) -> Optional[str]:
            if self.headers.get("Host", "") not in state.host_ok:
                self._send(403, b"forbidden host", "text/plain")
                return None
            origin = self.headers.get("Origin")
            if origin is not None and origin not in {f"http://{h}" for h in state.host_ok}:
                self._send(403, b"forbidden origin", "text/plain")
                return None
            parts = urlsplit(self.path).path.split("/", 2)
            if len(parts) < 2 or not secrets.compare_digest(parts[1], state.token):
                self._send(404, b"not found", "text/plain")
                return None
            return parts[2] if len(parts) > 2 else ""

        def do_GET(self) -> None:  # noqa: N802
            rest = self._guard()
            if rest is None:
                return
            q = parse_qs(urlsplit(self.path).query)
            one = lambda k: (q.get(k) or [""])[0]  # noqa: E731
            try:
                if rest == "":
                    self._send(200, render_home(state).encode("utf-8"))
                elif rest.startswith("chart/"):
                    self._send(200, studio_page(state, unquote(rest[6:]), one("partner") or None), strict=False)
                elif rest == "places":
                    from .places import search as place_search

                    try:
                        hits = place_search(one("q")[:80], one("country") or None, limit=12)
                    except ValueError:
                        hits = []
                    self._json(200, [{"label": p.label, "latitude": p.latitude, "longitude": p.longitude,
                                      "timezone": p.timezone, "country": p.country} for p in hits])
                elif rest == "api/people":
                    with state.lock:
                        self._json(200, _people(state))
                elif rest == "api/info":
                    self._json(200, execute({"op": "info"}))
                elif rest == "api/atlas/human-design":
                    from .content import from_human_design_atlas

                    pack = from_human_design_atlas()
                    fid = one("id")
                    if not fid:
                        self._json(200, {"id": pack["id"], "attribution": pack["attribution"], "epistemic": pack["epistemic"],
                                         "ids": sorted(pack["entries"]), "tables": sorted(pack["tables"])})
                    elif fid in pack["entries"]:
                        self._json(200, {"factor_id": fid, "epistemic": pack["epistemic"], "attribution": pack["attribution"],
                                         "text": pack["entries"][fid]})
                    else:
                        self._json(404, {"code": "not_found", "message": f"no note for '{fid}'"})
                elif rest == "api/atlas/body":
                    from .content import body_lookup

                    self._json(200, body_lookup(one("q")[:80], limit=min(50, int(one("limit") or 20))))
                else:
                    self._send(404, b"not found", "text/plain")
            except ProfileError as e:
                self._json(404, {"code": "not_found", "message": str(e)})
            except EshanaError as e:
                self._json(422, {"code": e.code, "message": e.message})
            except ValueError as e:
                self._json(400, {"code": "bad_request", "message": str(e)})

        def do_POST(self) -> None:  # noqa: N802
            rest = self._guard()
            if rest is None:
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                self._json(413, {"code": "too_large", "message": f"the request body is limited to {MAX_BODY} bytes"})
                return
            try:
                data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
                if not isinstance(data, dict):
                    raise ValueError("a JSON object is expected")
                if rest == "api/people":
                    self._json(200, save_person(state, data))
                elif rest == "api/execute":
                    self._json(200, execute(data))
                else:
                    self._send(404, b"not found", "text/plain")
            except EshanaError as e:
                self._json(422, {"code": e.code, "message": e.message})
            except (ValueError, UnicodeDecodeError) as e:
                self._json(400, {"code": "bad_request", "message": str(e)})

    return H


def serve(library: Path | str = "eshana-library.json", *, port: int = 0, open_browser: bool = True,
          report_options: Optional[Dict[str, Any]] = None, on_ready: Optional[Callable[[str], None]] = None,
          stop: Optional[threading.Event] = None) -> str:
    """Serve the app until ``stop`` is set (or Ctrl-C); return the URL it was served at.

    ``on_ready`` is called with the URL once the server is listening. The server is shut down before returning.
    """
    state = _State(Path(library).expanduser(), dict(report_options or {}))
    srv = ThreadingHTTPServer(("127.0.0.1", port), _handler(state))
    srv.daemon_threads = True
    real_port = srv.server_address[1]
    state.host_ok = (f"127.0.0.1:{real_port}", f"localhost:{real_port}")
    url = f"http://127.0.0.1:{real_port}/{state.token}/"
    th = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.2}, name="eshana-studio", daemon=True)
    th.start()
    stop = stop or threading.Event()
    try:
        (on_ready or (lambda u: None))(url)
        if open_browser:
            webbrowser.open(url)
        while not stop.wait(0.5):
            pass
    finally:
        srv.shutdown()
        srv.server_close()
        th.join(5)
    return url


def main(argv: Optional[List[str]] = None) -> int:
    """``eshana studio``: the command-line front of :func:`serve`."""
    import argparse

    p = argparse.ArgumentParser(prog="eshana studio",
                                description="Run the studio as a local app: a library of people, each one's studio with the "
                                            "engine embedded, charts laid over each other, and a JSON API. Stays until Ctrl-C.",
                                epilog="For one file for one birth use `eshana report`; to be asked once and stop, `eshana new`.")
    p.add_argument("--library", default="eshana-library.json",
                   help="the people file, created on the first save (default: eshana-library.json in this folder)")
    p.add_argument("--port", type=int, default=0, help="local port (default: any free port)")
    p.add_argument("--no-browser", action="store_true", help="print the URL instead of opening a browser")
    p.add_argument("--ayanamsha", default="lahiri", help="ayanāṃśa for the Vedic pages (default lahiri)")
    p.add_argument("--transit-days", type=int, help="as in eshana report (0 = no transits)")
    p.add_argument("--progression-years", type=int, help="as in eshana report (0 = none)")
    a = p.parse_args(argv)
    ropts = {k: x for k, x in {"ayanamsha": a.ayanamsha, "transit_days": a.transit_days,
                               "progression_years": a.progression_years}.items() if x is not None}

    def ready(url: str) -> None:
        print(f"eshana studio: {url}", file=sys.stderr)
        print(f"  library: {Path(a.library).expanduser()}  (Ctrl-C to stop)", file=sys.stderr)

    try:
        serve(a.library, port=a.port, open_browser=not a.no_browser, report_options=ropts, on_ready=ready)
    except KeyboardInterrupt:
        print("eshana studio: stopped", file=sys.stderr)
        return EXIT_INTERRUPTED
    except (OSError, ValueError) as e:
        print(f"eshana studio: {e}", file=sys.stderr)
        return 2
    return 0


__all__ = ["serve", "save_person", "studio_page", "render_home", "has_engine", "main"]
