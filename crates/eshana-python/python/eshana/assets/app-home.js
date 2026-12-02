/* ESHANA Studio app: the home page of `eshana studio`. It lists the people in the library, takes a new birth and,
   when comparing is chosen, offers a second person. It talks only to the server that sent it (same origin, the
   token in the path). Inlined into the page by eshana/app.py. */
const base = location.pathname.replace(/\/$/, ''), $ = (q) => document.querySelector(q);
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
      <a class="btn primary" href="${u}">Open studio</a><a class="btn" href="${u}#/human-design/3d">Human Design in 3D</a>
      ${comparing() && others.length ? `<select class="with" aria-label="Compare ${esc(p.name)} with" onchange="if (this.value) location.href = '${u}?partner=' + encodeURIComponent(this.value) + '#/matching'"><option value="">Compare with…</option>${others.map(o => `<option>${esc(o.name)}</option>`).join('')}</select>` : ''}</div>`; }).join('');
  $('#compare-hint').hidden = !comparing(); $('#compare-hint').textContent = list.length < 2 ? 'Add a second person to compare two charts.' : 'Choose who to compare with on a person’s row. The studio opens on Matching; the connection chart is under Human Design, 3D BodyGraph, Overlay.';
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
people();
