/* ESHANA Studio: Human Design in 3D.
   The BodyGraph as a lit structure inside a standing figure: nine centres with depth, 64 gates, 36 channels that carry
   a travelling pulse where they are complete, and, on request, what sits around it in the body: the eight practice
   chakras, the three nāḍīs, the spine by region, the organs, the 107 marma sites, the fourteen channels and their
   points. Every fact shown comes from an engine envelope (human_design.bodygraph, human_design.flow and
   human_design.overlay); the words beside a selection come from the attributed study notes embedded in the file
   (D.hd_atlas, D.body_atlas) and are marked as a reading. The geometry and the colours are ESHANA's own.

   Two conventions of the drawing, not of the system: the pulse runs from the pressure centres toward the Throat,
   and both ways where two centres rank the same; and the stage is dark in both themes, because light adds. */
const HD3 = { stage: null, items: null, sel: null, focus: null, overlay: null, overlayErr: null, hit: null, q: '', pick: null, seq: 0 };
const HD3_DEFAULT = { color: 'centers', lift: .3, flow: true, wiring: true, labels: true, tab: 'structure', speed: 1,
  show: { graph: true, body: true, chakras: false, nadis: false, spine: false, organs: false, marmas: false, channels: false } };
const HD3_COL = {
  center: { head: '#b79cff', ajna: '#6f8dff', throat: '#35c8f2', g: '#ffd54a', heart: '#ff5f7a', spleen: '#42d99a', solar_plexus: '#ffa23f', sacral: '#ff6a3c', root: '#d08a4e' },
  circuit: { knowing: '#b388ff', centering: '#ff6ad5', integration: '#ffd54a', understanding: '#3fd0ff', sensing: '#4ade80', ego: '#ff9f43', defense: '#ff6b81' },
  island: ['#3fd0ff', '#ffb347', '#b388ff', '#4ade80'], personality: '#e8ecff', design: '#ff3b55', base: '#ffb08a', other: '#4fd8ff', transit: '#3ff0c0',
};
const HD3_CENTER_NAME = { head: 'Head', ajna: 'Ajna', throat: 'Throat', g: 'G', heart: 'Heart / Ego', spleen: 'Spleen', solar_plexus: 'Solar Plexus', sacral: 'Sacral', root: 'Root' };
const HD3_CIRCUIT_NAME = { knowing: 'Individual · Knowing', centering: 'Individual · Centering', integration: 'Integration', understanding: 'Collective · Understanding', sensing: 'Collective · Sensing', ego: 'Tribal · Ego', defense: 'Tribal · Defense' };
const HD3_CATEGORY = { electromagnetic: 'Electromagnetic: one end each', companionship: 'Companionship: both have the whole channel', dominance: 'Dominance: one has the whole channel, the other neither gate',
  compromise: 'Compromise: one has the whole channel, the other one gate', natal: 'In the chart itself', transit: 'In the sky alone', transit_completes: 'Completed by the sky' };
/* rank for the direction of the pulse: pressure centres first, the Throat last */
const HD3_RANK = { root: 0, head: 0, sacral: 1, solar_plexus: 1, spleen: 1, ajna: 1, heart: 2, g: 3, throat: 4 };
const HD3_LAYERS = [['graph', 'BodyGraph'], ['body', 'Body'], ['chakras', 'Chakras'], ['nadis', 'Nāḍīs'], ['spine', 'Spine'], ['organs', 'Organs'], ['marmas', 'Marma sites'], ['channels', 'Channels and points']];
let HD3_BODY_GEO = null; // the figure's mesh, built once per file

const hd3S = () => { if (!S.hd3) S.hd3 = JSON.parse(JSON.stringify(HD3_DEFAULT)); S.hd3.show = Object.assign({}, HD3_DEFAULT.show, S.hd3.show || {}); return S.hd3; };
const hd3Atlas = () => (D.hd_atlas && D.hd_atlas.entries) || {};
const hd3Flow = () => (attrsOf(HD)['human_design.flow'] || {}).value || null;
const hd3Chan = (a, b) => `${Math.min(a, b)}-${Math.max(a, b)}`;
const hd3Title = g => { const e = hd3Atlas()['human_design.gates#' + g]; return e ? e.title : ''; };
const hd3Name = id => { const e = hd3Atlas()['human_design.channels#' + id]; return e ? e.name : ''; };

/* what the chart, and any overlay, puts where: gates by owner, complete channels with their category, centres */
function hd3Model() {
  const acts = { personality: HD.positions.personality.activations, design: HD.positions.design.activations };
  const P = new Set(acts.personality.map(a => a.gate)), Dn = new Set(acts.design.map(a => a.gate)), natal = new Set([...P, ...Dn]);
  const flow = hd3Flow(), bg = (attrsOf(HD)['human_design.bodygraph'] || {}).value || {};
  const ov = HD3.overlay && ((HD3.overlay.derived_attributes || [])[0] || {}).value || null;
  const extra = new Set(), bodiesAt = {};
  if (ov) {
    const src = ov.mode === 'transit' ? [HD3.overlay.positions.transit.activations] : ['personality', 'design'].map(k => HD3.overlay.positions.other[k].activations);
    for (const list of src) for (const a of list) { extra.add(a.gate); (bodiesAt[a.gate] = bodiesAt[a.gate] || []).push(a); }
  }
  const all = new Set([...natal, ...extra]), complete = {}, island = {};
  const natalChannels = new Set(bg.channels || []);
  for (const [a, b] of HD_CHANNELS) if (all.has(a) && all.has(b)) complete[hd3Chan(a, b)] = { natal: natalChannels.has(hd3Chan(a, b)) };
  if (ov) for (const c of ov.channels) Object.assign(complete[c.id] || (complete[c.id] = {}), c);
  else if (flow) for (const c of flow.channels) Object.assign(complete[c.id] || (complete[c.id] = {}), c);
  const centers = {};
  for (const c in HD_CENTER_GATES) centers[c] = { state: 'open', by: null, island: null };
  if (ov) { for (const c of ov.centers) centers[c.id] = { state: c.state, by: c.defined_by, island: null }; (ov.composite.islands || []).forEach((list, k) => list.forEach(c => { centers[c].island = k + 1; })); }
  else if (flow) for (const c of flow.centers) centers[c.id] = { state: c.state, by: 'natal', island: c.island, roles: c.roles };
  else for (const c in centers) centers[c].state = (bg.defined_centers || []).includes(c) ? 'defined' : HD_CENTER_GATES[c].some(g => natal.has(g)) ? 'undefined' : 'open';
  for (const id in complete) { const [a] = id.split('-').map(Number); island[id] = centers[GATE_CENTER3[a]].island; }
  return { acts, P, D: Dn, natal, extra, all, complete, centers, island, flow, bg, ov, bodiesAt };
}
const GATE_CENTER3 = {}; for (const c in HD_CENTER_GATES) for (const g of HD_CENTER_GATES[c]) GATE_CENTER3[g] = c;

/* ── build the scene once per visit to the page ── */
function hd3Build(canvas) {
  const st = GL3.create(canvas, { camera: { theta: .35, phi: .1, dist: 2.35, target: [0, 1.27, 0] } });
  if (!st) return null;
  const L = BODY3.bodygraph(), it = { centers: {}, outlines: {}, channels: {}, organs: {}, courses: {}, chakras: {} }, hx = GL3.hex, white = [1, 1, 1, 0];
  const graph = o => Object.assign(o, { graph: true, pivot: L.pivot });
  // the figure
  if (!HD3_BODY_GEO) HD3_BODY_GEO = GL3.surfaceNets(BODY3.sdf, BODY3.BOUNDS[0], BODY3.BOUNDS[1], .0135);
  it.body = st.mesh(HD3_BODY_GEO, { kind: 'glass', color: [.52, .66, 1, .035], fres: 2.4, rim: .1 });
  const floor = []; for (let k = 0; k < 48; k++) { const a = k / 48 * 2 * Math.PI, b = (k + 1) / 48 * 2 * Math.PI; for (const r of [.3, .5]) floor.push(Math.cos(a) * r, 0, Math.sin(a) * r, Math.cos(b) * r, 0, Math.sin(b) * r); }
  it.floor = st.lines(floor, { color: [.5, .6, 1, .16] });
  // centres: a solid when defined, glass when not, with an outline either way
  for (const c of Object.values(L.centers)) {
    const g = GL3.addPrism(GL3.geo(), c.poly, c.z0, c.z1, white), edge = [];
    c.poly.forEach((p, k) => { const q = c.poly[(k + 1) % c.poly.length]; for (const z of [c.z0, c.z1]) edge.push(p[0], p[1], z, q[0], q[1], z); edge.push(p[0], p[1], c.z0, p[0], p[1], c.z1); });
    it.centers[c.id] = [st.mesh(g, graph({ kind: 'solid' })), st.mesh(g, graph({ kind: 'clear' }))];
    it.outlines[c.id] = st.lines(edge, graph({}));
  }
  // gates: one mesh, recoloured when the state changes
  const gg = GL3.geo(); it.gateRange = {};
  for (const g of Object.values(L.gates)) { const from = gg.c.length; GL3.addEllipsoid(gg, g.at, .0068, white, 7); it.gateRange[g.gate] = [from, gg.c.length]; }
  it.gates = st.mesh(gg, graph({ kind: 'solid', rim: .2 })); it.gateCol = new Float32Array(gg.c);
  for (const ch of Object.values(L.channels)) it.channels[ch.id] = st.tube(GL3.addTube(GL3.geo(), ch.path, .005, white, 8), graph({ inflate: .009 }));
  // chakras, nāḍīs
  for (const ck of BODY3.CHAKRAS) it.chakras[ck.id] = st.mesh(GL3.addEllipsoid(GL3.geo(), ck.at, [.034, .007, .034], white, 10), { kind: 'clear', color: [...hx(ck.col), .8], emis: .55, layer: 'chakras' });
  it.nadis = [[0, '#fff3c4', .003], [1, '#9ad1ff', .0022], [-1, '#ffb066', .0022]].map(([side, col, r]) => st.tube(GL3.addTube(GL3.geo(), BODY3.nadi(side), r, white, 6),
    { a1: hx(col), b1: hx(col), flow: side === 0 ? .25 : .18, pulses: 6, inflate: .005, layer: 'nadis' }));
  // spine: one mesh, coloured by region
  const sg = GL3.geo(); it.spineRange = {};
  for (const v of BODY3.SPINE) { const from = sg.c.length; GL3.addEllipsoid(sg, v.at, v.r, white, 6); it.spineRange[v.id] = [from, sg.c.length]; }
  it.spine = st.mesh(sg, { kind: 'solid', rim: .15, layer: 'spine' }); it.spineCol = new Float32Array(sg.c);
  it.cord = st.tube(GL3.addTube(GL3.geo(), BODY3.SPINE.map(v => GL3.add(v.at, [0, 0, .012])), .0035, white, 6), { a1: hx('#fef3c7'), b1: hx('#fef3c7'), flow: .5, bi: true, pulses: 9, inflate: .004, layer: 'spine' });
  for (const o of BODY3.ORGANS) {
    const g = GL3.geo(); for (const [c, r] of o.parts || []) GL3.addEllipsoid(g, c, r, white, 9);
    (o.tube || []).forEach((pts, k) => GL3.addTube(g, GL3.spline(pts, 6), o.r[k], white, 8));
    it.organs[o.id] = st.mesh(g, { kind: 'clear', color: [...hx(o.col), .5], emis: .12, rim: .25, layer: 'organs' });
  }
  // channel courses: the twelve on both sides, the two vessels on the midline
  for (const c of Object.values(BODY3.channelCourses())) it.courses[c.name] = (c.mid ? [c.path] : [c.path, c.path.map(BODY3.mirror)]).map(path =>
    st.tube(GL3.addTube(GL3.geo(), path, .0022, white, 5), { a1: hx(c.col), b1: hx(c.col), pulses: 7, inflate: .004, layer: 'channels' }));
  it.marmas = BODY3.marmaSites((D.body_atlas || {}).marmas);
  it.points = st.points(900);
  HD3.stage = st; HD3.items = it; HD3.layout = L;
  return st;
}

/* the lift: the BodyGraph grows out of the body toward the viewer so it can be read */
function hd3Lift() { const k = hd3S().lift; return { scale: 1 + .75 * k, off: [0, 0, .2 * k] }; }
function hd3At(p) { const { scale, off } = hd3Lift(), v = HD3.layout.pivot; return [v[0] + (p[0] - v[0]) * scale + off[0], v[1] + (p[1] - v[1]) * scale + off[1], v[2] + (p[2] - v[2]) * scale + off[2]]; }

/* colours of one gate under the chosen colouring: [colour, second colour or null] */
function hd3GateColours(M, g, chId) {
  const o = hd3S(), hx = GL3.hex, C = HD3_COL, c = GATE_CENTER3[g];
  if (M.ov) { const mine = M.natal.has(g), theirs = M.extra.has(g), oc = M.ov.mode === 'transit' ? C.transit : C.other; return mine && theirs ? [hx(C.base), hx(oc)] : mine ? [hx(C.base), null] : [hx(oc), null]; }
  if (o.color === 'circuit' && chId) { const ch = HD_CHANNELS.find(([a, b]) => hd3Chan(a, b) === chId); return [hx(C.circuit[hd3Circuit(ch[0], ch[1])] || '#ffffff'), null]; }
  if (o.color === 'centers') return [hx(C.center[c]), null];
  if (o.color === 'islands') { const k = M.centers[c].island; return [k ? hx(C.island[(k - 1) % 4]) : [.75, .78, .9], null]; }
  const p = M.P.has(g), d = M.D.has(g); return p && d ? [hx(C.personality), hx(C.design)] : d ? [hx(C.design), null] : [hx(C.personality), null];
}
const HD3_CIRCUIT_OF = { '1-8': 'knowing', '2-14': 'knowing', '3-60': 'knowing', '4-63': 'understanding', '5-15': 'understanding', '6-59': 'defense', '7-31': 'understanding', '9-52': 'understanding', '10-20': 'integration',
  '10-34': 'centering', '10-57': 'integration', '11-56': 'sensing', '12-22': 'knowing', '13-33': 'sensing', '16-48': 'understanding', '17-62': 'understanding', '18-58': 'understanding', '19-49': 'ego', '20-34': 'integration',
  '20-57': 'knowing', '21-45': 'ego', '23-43': 'knowing', '24-61': 'knowing', '25-51': 'centering', '26-44': 'ego', '27-50': 'defense', '28-38': 'knowing', '29-46': 'sensing', '30-41': 'sensing', '32-54': 'ego', '34-57': 'integration',
  '35-36': 'sensing', '37-40': 'ego', '39-55': 'knowing', '42-53': 'sensing', '47-64': 'sensing' }; // display copy of human_design.flow@0.1 (the engine's table is the source: flow.channels[].circuit)
const hd3Circuit = (a, b) => HD3_CIRCUIT_OF[hd3Chan(a, b)];

/* push the state into the scene: what is visible, lit, coloured and moving */
function hd3Apply() {
  const st = HD3.stage, it = HD3.items; if (!st) return;
  const o = hd3S(), M = HD3.model = hd3Model(), hx = GL3.hex, C = HD3_COL, F = HD3.focus, sel = HD3.sel, lift = hd3Lift();
  const dim = (kind, id) => F && !(F[kind] && F[kind].has(id)) ? .22 : 1;
  for (const c in it.centers) {
    const s = M.centers[c], [solid, clear] = it.centers[c], col = hx(C.center[c]), k = dim('centers', c), picked = sel && sel.kind === 'center' && sel.id === c;
    solid.visible = o.show.graph && s.state === 'defined'; clear.visible = o.show.graph && s.state !== 'defined';
    const tint = M.ov && s.by === 'connection' ? hx(C.other) : M.ov && s.by === 'transit' ? hx(C.transit) : o.color === 'islands' && s.island ? hx(C.island[(s.island - 1) % 4]) : col;
    solid.color = [tint[0] * k, tint[1] * k, tint[2] * k, 1]; solid.emis = picked ? .5 : .16;
    clear.color = s.state === 'undefined' ? [.82, .86, 1, .2 * k] : [.6, .66, .9, .07 * k]; clear.fres = 1.6; clear.emis = picked ? .5 : 0;
    it.outlines[c].visible = o.show.graph; it.outlines[c].color = s.state === 'defined' ? [1, 1, 1, .5 * k] : s.state === 'undefined' ? [.85, .88, 1, .6 * k] : [.6, .66, .9, .3 * k];
  }
  // gates
  for (const g in it.gateRange) {
    const [a, b] = it.gateRange[g], on = M.all.has(+g), k = dim('gates', +g), picked = sel && sel.kind === 'gate' && sel.id === +g;
    const col = on ? hd3GateColours(M, +g)[0] : [.26, .29, .42], glow = on ? (picked ? .9 : .35) : 0;
    for (let q = a; q < b; q += 4) { it.gateCol[q] = col[0] * k; it.gateCol[q + 1] = col[1] * k; it.gateCol[q + 2] = col[2] * k; it.gateCol[q + 3] = glow * k; }
  }
  it.gates.recolor(it.gateCol); it.gates.visible = o.show.graph;
  // channels
  for (const [a, b] of HD_CHANNELS) {
    const id = hd3Chan(a, b), t = it.channels[id], ca = M.all.has(a), cb = M.all.has(b), done = ca && cb, k = dim('channels', id), picked = sel && sel.kind === 'channel' && sel.id === id;
    const first = HD3.layout.channels[id].a, [g1, g2] = first === a ? [a, b] : [b, a]; // the tube runs from its own first gate
    t.visible = o.show.graph && (o.wiring || ca || cb); t.litA = M.all.has(g1) ? 1 : 0; t.litB = M.all.has(g2) ? 1 : 0;
    [t.a1, t.a2] = t.litA ? hd3GateColours(M, g1, id) : [[.3, .3, .4], null]; [t.b1, t.b2] = t.litB ? hd3GateColours(M, g2, id) : [[.3, .3, .4], null];
    const ra = HD3_RANK[GATE_CENTER3[g1]], rb = HD3_RANK[GATE_CENTER3[g2]];
    t.flow = done && o.flow ? (ra === rb ? .32 : ra < rb ? .32 : -.32) : 0; t.bi = ra === rb;
    t.level = (done ? 1 : .85) * k * (picked ? 1.5 : 1); t.glow = done || picked; t.core = done ? 0 : -.001; t.ghost = .26 * k * (picked ? 2.2 : 1);
  }
  for (const list of [Object.values(it.centers).flat(), Object.values(it.outlines), Object.values(it.channels), [it.gates]]) for (const x of list) { x.scale = lift.scale; x.off = lift.off; }
  // the body and its layers
  it.body.visible = it.floor.visible = o.show.body;
  const H = HD3.hit || {};
  for (const ck of BODY3.CHAKRAS) { const m = it.chakras[ck.id], hot = H.chakras && H.chakras.has(ck.id); m.visible = o.show.chakras || !!hot; m.emis = hot ? 1.1 : .55; m.scale = hot ? 1.35 : 1; m.pivot = ck.at; }
  it.nadis.forEach(n => { n.visible = o.show.nadis; });
  it.spine.visible = it.cord.visible = o.show.spine || !!(H.regions && H.regions.size);
  for (const v of BODY3.SPINE) { const [a, b] = it.spineRange[v.id], col = hx(BODY3.REGION[v.region].col), hot = H.regions && H.regions.has(v.region), k = H.regions && H.regions.size && !hot ? .3 : 1;
    for (let q = a; q < b; q += 4) { it.spineCol[q] = col[0] * k; it.spineCol[q + 1] = col[1] * k; it.spineCol[q + 2] = col[2] * k; it.spineCol[q + 3] = hot ? .6 : .05; } }
  it.spine.recolor(it.spineCol);
  for (const og of BODY3.ORGANS) { const m = it.organs[og.id], hot = (sel && sel.kind === 'organ' && sel.id === og.id) || (H.regions && H.regions.has('cranial') && og.id === 'brain'); m.visible = o.show.organs || !!hot; m.emis = hot ? .7 : .12; m.color[3] = hot ? .85 : .5; }
  for (const [name, tubes] of Object.entries(it.courses)) { const hot = H.courses && H.courses.has(name); tubes.forEach(t => { t.visible = o.show.channels || !!hot; t.flow = hot ? .5 : 0; t.level = hot ? 1.5 : .55; t.glow = !!hot; }); }
  st.animate = o.flow; st.speed = o.speed; st.touch(); hd3Legend();
}

/* glowing points each frame: gates, defined centres, sparks on complete channels, and whatever the body layers light */
function hd3Points(time) {
  const st = HD3.stage, it = HD3.items, M = HD3.model, o = hd3S(), out = [], hx = GL3.hex, sel = HD3.sel, H = HD3.hit || {}; if (!M) return;
  const beat = .5 + .5 * Math.sin(time * 2.4);
  if (o.show.graph) {
    for (const g of M.all) { const col = hd3GateColours(M, g)[0], p = hd3At(HD3.layout.gates[g].at), n = (M.bodiesAt[g] || []).length + M.acts.personality.filter(a => a.gate === g).length + M.acts.design.filter(a => a.gate === g).length; out.push([p[0], p[1], p[2], col[0], col[1], col[2], .5, .034 + .008 * Math.min(3, n)]); }
    for (const c in M.centers) if (M.centers[c].state === 'defined') { const col = hx(HD3_COL.center[c]), p = hd3At(HD3.layout.centers[c].at); out.push([p[0], p[1], p[2] + .02, col[0], col[1], col[2], .16 + .08 * beat, .26]); }
    if (o.flow) for (const id in M.complete) { const ch = HD3.layout.channels[id], t = it.channels[id]; if (!t.visible || t.level < .5) continue;
      for (let k = 0; k < 2; k++) { let u = (time * Math.abs(t.flow || .3) * .8 + k / 2 + ch.a * .013) % 1; if (t.flow < 0 || (t.bi && k)) u = 1 - u; const q = hd3At(ch.path[Math.round(u * (ch.path.length - 1))]); out.push([q[0], q[1], q[2], 1, .96, .86, .75, .03]); } }
    if (sel && sel.kind === 'gate') { const p = hd3At(HD3.layout.gates[sel.id].at); out.push([p[0], p[1], p[2], 1, 1, 1, .5 + .4 * beat, .09]); }
    if (HD3.ghost) for (const g of HD3.ghost) { const p = hd3At(HD3.layout.gates[g].at); out.push([p[0], p[1], p[2], .3, 1, .8, .35 + .55 * beat, .1]); }
  }
  for (const ck of BODY3.CHAKRAS) if (it.chakras[ck.id].visible) { const col = hx(ck.col), hot = H.chakras && H.chakras.has(ck.id); out.push([ck.at[0], ck.at[1], ck.at[2], col[0], col[1], col[2], hot ? .55 + .35 * beat : .4, hot ? .3 : .17]); }
  const hotM = H.marmas || new Set();
  if (o.show.marmas || hotM.size) for (const m of it.marmas) { const hot = hotM.has(m.label); if (!o.show.marmas && !hot) continue; out.push([m.at[0], m.at[1], m.at[2], 1, hot ? .85 : .62, hot ? .35 : .3, hot ? .7 + .3 * beat : .55, hot ? .075 : .026]); }
  for (const p of H.points || []) for (const at of p.mid ? [p.at] : [p.at, BODY3.mirror(p.at)]) out.push([at[0], at[1], at[2], .5, 1, .95, .65 + .35 * beat, .07]);
  for (const name of H.portals || []) { const at = BODY3.PORTALS[name]; if (at) out.push([at[0], at[1], at[2], 1, .8, 1, .6 + .3 * beat, .09]); }
  it.points.set(out);
}

/* numbers and names, drawn on a canvas over the stage */
function hd3Labels() {
  const st = HD3.stage, cv = HD3.labels, M = HD3.model; if (!cv || !M) return;
  const [W, Hh] = st.size(), o = hd3S(), ctx = cv.getContext('2d'), H = HD3.hit || {};
  if (cv.width !== Math.round(W) || cv.height !== Math.round(Hh)) { cv.width = Math.round(W); cv.height = Math.round(Hh); }
  ctx.clearRect(0, 0, cv.width, cv.height); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const text = (s, p, size, fill, dy = 0) => { ctx.font = `600 ${size}px Inter,system-ui,sans-serif`; ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(5,8,24,.85)'; ctx.strokeText(s, p.x, p.y + dy); ctx.fillStyle = fill; ctx.fillText(s, p.x, p.y + dy); };
  if (o.show.graph && o.labels) {
    const k = hd3Lift().scale / st.cam.dist;
    for (const g in HD3.layout.gates) { const p = st.project(hd3At(HD3.layout.gates[g].at)); if (!p.visible) continue; const on = M.all.has(+g), size = Math.max(7, Math.min(15, 15 * k * 1.55)); if (!on && size < 9) continue;
      text(g, p, on ? size : size * .82, on ? '#fff' : 'rgba(170,180,225,.55)', -size * .95); }
    if (HD3.focus && HD3.focus.label) { const p = st.project(hd3At(HD3.layout.pivot)); text(HD3.focus.label, { x: p.x, y: 22 }, 13, '#ffe7a3'); }
  }
  // names go outward from the figure's midline, so the two sides do not write over each other
  const mid = st.project([0, 1, 0]).x, used = [];
  const tag = (s, at, fill) => { const p = st.project(at); if (!p.visible) return; const left = p.x < mid - 2; let y = p.y; while (used.some(u => u[0] === left && Math.abs(u[1] - y) < 13)) y += 13; used.push([left, y]);
    ctx.textAlign = left ? 'right' : 'left'; text(s, { x: p.x + (left ? -12 : 12), y }, 12, fill); };
  for (const ck of BODY3.CHAKRAS) if (HD3.items.chakras[ck.id].visible && (o.show.chakras ? st.cam.dist < 3.2 : true)) tag(ck.name, ck.at, ck.col);
  if (H.marmas) for (const m of HD3.items.marmas) if (H.marmas.has(m.label)) tag(m.label, m.at, '#ffd08a');
  for (const p of H.points || []) tag(p.id + (p.exact ? '' : ' (about here)'), p.at, '#9ff5e6');
  for (const name of H.portals || []) if (BODY3.PORTALS[name]) tag(name, BODY3.PORTALS[name], '#f3c6ff');
  if (HD3.sel && HD3.sel.kind === 'organ') { const og = BODY3.ORGANS.find(x => x.id === HD3.sel.id); tag(og.name, (og.parts ? og.parts[0][0] : og.tube[0][2]), og.col); }
}

/* what is under the pointer: the nearest thing that can be picked, nearest kinds first */
function hd3Hit(ev) {
  const st = HD3.stage, M = HD3.model, o = hd3S(), r = HD3.canvas.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top; let best = null;
  const near = (kind, id, at, reach, bias = 0) => { const p = st.project(at); if (!p.visible) return; const d = Math.hypot(p.x - x, p.y - y); if (d < reach && (!best || d + bias < best.d)) best = { kind, id, d: d + bias }; };
  if (o.show.graph) {
    for (const g in HD3.layout.gates) near('gate', +g, hd3At(HD3.layout.gates[g].at), 13);
    for (const id in HD3.layout.channels) { const ch = HD3.layout.channels[id]; if (!HD3.items.channels[id].visible) continue; for (const k of [5, 8, 10, 12, 15]) near('channel', id, hd3At(ch.path[k]), 9, 6); }
    for (const c in HD3.layout.centers) near('center', c, hd3At(HD3.layout.centers[c].at), 34 * hd3Lift().scale * 2.4 / st.cam.dist, 16);
  }
  for (const ck of BODY3.CHAKRAS) if (HD3.items.chakras[ck.id].visible) near('chakra', ck.id, ck.at, 16, 2);
  if (o.show.marmas) for (const m of HD3.items.marmas) near('marma', m.label, m.at, 10, 1);
  if (o.show.organs) for (const og of BODY3.ORGANS) for (const [c] of og.parts || [[og.tube[0][3]]]) near('organ', og.id, c, 26, 20);
  if (o.show.spine) for (const v of BODY3.SPINE) near('vertebra', v.id, v.at, 9, 4);
  return best;
}
function hd3Tip(ev, hit) {
  const M = HD3.model;
  if (hit.kind === 'gate') { const g = hit.id, who = [...['personality', 'design'].flatMap(k => M.acts[k].filter(a => a.gate === g).map(a => `${k} ${a.body.replace('_', ' ')} ${a.gate}.${a.line}`)), ...(M.bodiesAt[g] || []).map(a => `${M.ov.mode === 'transit' ? 'transit' : 'other'} ${a.body.replace('_', ' ')} ${a.gate}.${a.line}`)];
    return tip(ev, `Gate ${g}${hd3Title(g) ? ' · ' + hd3Title(g) : ''}`, [['Centre', HD3_CENTER_NAME[GATE_CENTER3[g]]], ['Activated by', who.join(', ') || 'not active'], ['Completes with', HD_CHANNELS.filter(c => c.includes(g)).map(c => c[0] === g ? c[1] : c[0]).join(', ')]]); }
  if (hit.kind === 'channel') { const c = M.complete[hit.id]; return tip(ev, `Channel ${hit.id.replace('-', '–')}${hd3Name(hit.id) ? ' · ' + hd3Name(hit.id) : ''}`, [['Circuit', HD3_CIRCUIT_NAME[HD3_CIRCUIT_OF[hit.id]]], ['State', c ? (c.category ? HD3_CATEGORY[c.category] : 'complete') : 'not complete']]); }
  if (hit.kind === 'center') { const s = M.centers[hit.id]; return tip(ev, HD3_CENTER_NAME[hit.id], [['State', s.state === 'open' ? 'open (no gate)' : s.state], ['Island', s.island], ['Gates', HD_CENTER_GATES[hit.id].filter(g => M.all.has(g)).join(', ') || 'none active']]); }
  if (hit.kind === 'chakra') { const ck = BODY3.CHAKRAS.find(x => x.id === hit.id); return tip(ev, ck.name, [['', ck.label]]); }
  if (hit.kind === 'marma') return tip(ev, hit.id, [['', 'marma site (schematic place)']]);
  if (hit.kind === 'organ') return tip(ev, BODY3.ORGANS.find(x => x.id === hit.id).name, [['', 'schematic place']]);
  if (hit.kind === 'vertebra') { const v = BODY3.SPINE.find(x => x.id === hit.id); return tip(ev, v.id, [['Region', BODY3.REGION[v.region].name]]); }
}

/* ── the body's own lights: what a selection, or a manifestation, points at ── */
function hd3Light(what) {
  const H = { chakras: new Set(), marmas: new Set(), courses: new Set(), points: [], portals: [], regions: new Set() };
  for (const c of what.chakras || []) H.chakras.add(BODY3.CHAKRA_ALIAS[c] || c);
  for (const m of what.marmas || []) if (m) H.marmas.add(m);
  for (const c of what.channels || []) if (c) H.courses.add(c);
  for (const p of what.points || []) { const site = BODY3.pointSite(p); if (site) { H.points.push(site); H.courses.add(site.channel); } }
  for (const p of what.portals || []) if (p) H.portals.push(p);
  for (const r of what.regions || []) H.regions.add(r);
  HD3.hit = H;
}
/* the practice chakras the notes place beside a centre */
function hd3ChakrasOf(center) { return ((D.hd_atlas && D.hd_atlas.tables.chakras) || []).filter(r => r.centers.includes(center)); }
function hd3Select(sel) {
  HD3.sel = sel; HD3.ghost = null;
  if (!sel) HD3.hit = null;
  else if (sel.kind === 'center') { const e = hd3Atlas()['human_design.centers#' + sel.id], k = (e && e.companions) || {}; hd3Light({ chakras: hd3ChakrasOf(sel.id).map(r => r.id), marmas: [k.marma], channels: [k.channel], points: [k.point], portals: [k.portal] }); }
  else if (sel.kind === 'gate') { const rows = hd3PadaRows(sel.id); hd3Light({ chakras: hd3ChakrasOf(GATE_CENTER3[sel.id]).map(r => r.id), marmas: rows.map(r => r.row.marma), points: rows.map(r => r.row.point), portals: rows.map(r => r.row.portal) }); }
  else if (sel.kind === 'channel') { const [a, b] = sel.id.split('-').map(Number); hd3Light({ chakras: [GATE_CENTER3[a], GATE_CENTER3[b]].flatMap(c => hd3ChakrasOf(c).map(r => r.id)) }); }
  else if (sel.kind === 'chakra') hd3Light({ chakras: [sel.id] });
  else if (sel.kind === 'marma') hd3Light({ marmas: [sel.id] });
  else if (sel.kind === 'vertebra') hd3Light({ regions: [BODY3.SPINE.find(v => v.id === sel.id).region] });
  else if (sel.kind === 'manifestation') { const m = sel.entry; hd3Light({ chakras: m.c, marmas: m.m, channels: m.ch, points: m.p, regions: m.r }); }
  else HD3.hit = null;
  if (sel && sel.kind !== 'manifestation' && hd3S().tab !== 'selected') hd3S().tab = 'selected';
  hd3Apply(); hd3Panel();
}
/* the sidereal quarter (of 108) of each activation of a gate, when the Vedic chart gives the ayanāṃśa of the birth */
function hd3PadaRows(gate) {
  const table = D.hd_atlas && D.hd_atlas.tables.padas, sun = VED && (VED.positions || []).find(p => p.id === 'sun'); if (!table || !sun || sun.tropical_longitude_deg == null) return [];
  const ayan = norm(sun.tropical_longitude_deg - sun.longitude_deg), M = HD3.model, out = [];
  for (const side of ['personality', 'design']) for (const a of M.acts[side]) if (a.gate === gate) { const sid = norm(a.longitude_deg - ayan), row = table[Math.floor(sid / NAV) % 108]; if (row) out.push({ side, a, sid, row }); }
  return out;
}

/* ── the side panel ── */
const hd3Chip = (label, onclick, col, title) => h('button', { class: 'chip hd3-chip', type: 'button', onclick, title, style: col ? `--c:${col}` : null }, col ? h('i', {}) : null, label);
const hd3Quote = (t) => t ? h('blockquote', { class: 'hd3-q' }, t) : null;
const hd3Reading = (...kids) => kids.some(Boolean) ? h('div', { class: 'hd3-reading' }, h('div', { class: 'hd3-reading-t' }, 'Reading · study notes'), ...kids) : null;
function hd3Panel() {
  const el = HD3.panel; if (!el) return; const o = hd3S(), M = HD3.model;
  const body = o.tab === 'selected' ? hd3Selected(M) : o.tab === 'overlay' ? hd3OverlayTab(M) : o.tab === 'body' ? hd3BodyTab(M) : hd3Structure(M);
  put(el, tabs([['structure', 'Structure'], ['selected', 'Selected'], ['overlay', 'Overlay'], ['body', 'Body']], o.tab, v => { o.tab = v; save(); hd3Panel(); }), h('div', { class: 'hd3-pane' }, body));
}
function hd3Focus(f) { HD3.focus = f; hd3Apply(); }
function hd3Structure(M) {
  const F = M.flow, bg = M.bg, ty = HD_TYPE[bg.type] || [bg.type];
  if (!F) return [note('This file has no human_design.flow attribute (it was made by an older engine), so only the BodyGraph is shown.')];
  const src = M.ov ? M.ov.composite : null;
  const islands = src ? src.islands.map((centers, k) => ({ id: k + 1, centers, channels: Object.keys(M.complete).filter(id => M.island[id] === k + 1) })) : F.islands;
  const clear = HD3.focus ? h('button', { class: 'btn', type: 'button', onclick: () => hd3Focus(null) }, 'Show everything') : null;
  return [
    h('div', { class: 'hd3-facts' }, facts([['Type', ty[0]], ['Authority', (bg.authority || '').replace(/_/g, ' ')], ['Definition', ((src ? src.definition : F.definition) || '').replace(/_/g, ' ') + (src ? ' (with the overlay)' : '')], ['Profile', bg.profile]])),
    h('h4', {}, `Islands of definition (${islands.length})`),
    islands.length ? h('div', { class: 'hd3-list' }, islands.map(i => hd3Chip(i.centers.map(c => HD3_CENTER_NAME[c]).join(' · '), () => hd3Focus({ centers: new Set(i.centers), channels: new Set(i.channels), gates: new Set(i.channels.flatMap(c => c.split('-').map(Number))), label: `Island ${i.id}` }), HD3_COL.island[(i.id - 1) % 4], i.channels.join(', '))))
      : note('No channel is complete, so no centre is defined.'),
    h('h4', {}, 'Motors and the Throat'),
    F.motor_routes.length ? h('div', { class: 'hd3-list' }, F.motor_routes.map(r => r.reaches_throat
      ? hd3Chip(r.centers.map(c => HD3_CENTER_NAME[c]).join(' → '), () => hd3Focus({ centers: new Set(r.centers), channels: new Set(r.hops.flatMap(x => x.channels)), gates: new Set(r.hops.flatMap(x => x.channels).flatMap(c => c.split('-').map(Number))), label: `${HD3_CENTER_NAME[r.motor]} reaches the Throat` }), HD3_COL.center[r.motor], r.hops.map(x => x.channels.join(' / ')).join(' then '))
      : h('span', { class: 'chip' }, `${HD3_CENTER_NAME[r.motor]}: no route to the Throat`))) : note('No motor centre is defined.'),
    h('h4', {}, `One gate away (${F.bridges.length} bridge${F.bridges.length === 1 ? '' : 's'}, ${F.openings.length} openings)`),
    F.bridges.length ? h('div', { class: 'hd3-list' }, F.bridges.map(b => hd3Chip(`Gate ${b.gate} joins islands ${b.islands.join(' and ')}`, () => { HD3.focus = { centers: new Set(b.centers), channels: new Set([b.id]), gates: new Set(b.gates), label: `Gate ${b.gate} would complete ${b.id.replace('-', '–')}` }; HD3.ghost = [b.gate]; hd3Apply(); }, '#3ff0c0', `with gate ${b.from_gate} at the ${HD3_CENTER_NAME[b.from_center]}`)))
      : note(F.islands.length > 1 ? 'No single gate joins the islands: every bridge needs both ends of a channel.' : 'One island or none: there is nothing to bridge.'),
    h('details', {}, h('summary', {}, 'Every opening'), table(['Gate', 'Completes', 'With', 'Effect'], F.openings.map(x => [x.gate, x.id.replace('-', '–'), `${x.from_gate} (${HD3_CENTER_NAME[x.from_center]})`, x.effect.replace(/_/g, ' ')]))),
    h('h4', {}, `Hanging gates (${F.hanging_gates.length})`),
    h('div', { class: 'hd3-list' }, F.hanging_gates.map(x => hd3Chip(`${x.gate} · ${HD3_CENTER_NAME[x.center]}`, () => hd3Select({ kind: 'gate', id: x.gate }), x.layer === 'design' ? HD3_COL.design : HD3_COL.personality, `${x.layer}; the centre is ${x.center_state}`))),
    h('h4', {}, 'Circuits'),
    h('div', { class: 'hd3-bars' }, Object.entries(F.circuits.by_circuit).map(([k, n]) => h('button', { class: 'hd3-bar', type: 'button', style: `--c:${HD3_COL.circuit[k]};--n:${n}`, onclick: () => { const ids = F.channels.filter(c => c.circuit === k).map(c => c.id); hd3Focus({ channels: new Set(ids), centers: new Set(F.channels.filter(c => c.circuit === k).flatMap(c => c.centers)), gates: new Set(ids.flatMap(c => c.split('-').map(Number))), label: HD3_CIRCUIT_NAME[k] }); } },
      h('span', {}, HD3_CIRCUIT_NAME[k]), h('b', {}, n)))),
    h('h4', {}, 'Layers'), facts([['Personality only', F.layers.personality_only + ' gates'], ['Design only', F.layers.design_only + ' gates'], ['Both', F.layers.both + ' gates']]),
    clear, M.ov ? note('The islands above include the overlay. Routes, bridges, hanging gates, circuits and layers describe the chart alone.') : null,
    note('Structure from human_design.flow@0.1: graph facts about the active gates, not a reading.'),
  ];
}
function hd3Selected(M) {
  const sel = HD3.sel, A = hd3Atlas();
  if (!sel) return [note('Click a gate, a channel, a centre or anything in the body to see what the chart puts there and what the study notes say about it.')];
  if (sel.kind === 'gate') {
    const g = sel.id, e = A['human_design.gates#' + g], lines = new Set(), rows = hd3PadaRows(g);
    const who = [...['personality', 'design'].flatMap(k => M.acts[k].filter(a => a.gate === g).map(a => { lines.add(a.line); return [k === 'design' ? 'Design' : 'Personality', `${a.body.replace('_', ' ')} · ${a.gate}.${a.line} (colour ${a.color}, tone ${a.tone}, base ${a.base})`]; })),
      ...(M.bodiesAt[g] || []).map(a => [M.ov.mode === 'transit' ? 'Transit' : 'Other chart', `${a.body.replace('_', ' ')} · ${a.gate}.${a.line}`])];
    const partners = HD_CHANNELS.filter(c => c.includes(g)).map(c => c[0] === g ? c[1] : c[0]);
    return [h('h3', {}, `Gate ${g}`, e ? h('small', {}, ' · ' + e.title) : null), e && e.hexagram ? h('p', { class: 'hd3-hex' }, h('span', {}, e.hexagram.symbol), ` ${e.hexagram.han} · ${e.hexagram.pinyin} · ${e.hexagram.gloss}`) : null,
      facts([['Centre', h('button', { class: 'linklike', type: 'button', onclick: () => hd3Select({ kind: 'center', id: GATE_CENTER3[g] }) }, HD3_CENTER_NAME[GATE_CENTER3[g]])], ...who, who.length ? null : ['In this chart', 'not active'], ['Tropical arc', e && e.arc], ['Opposite on the wheel', e && e.opposite]]),
      h('div', { class: 'hd3-list' }, partners.map(p => hd3Chip(`${hd3Chan(g, p).replace('-', '–')} with ${p}${M.all.has(p) && M.all.has(g) ? ' ✓' : ''}`, () => hd3Select({ kind: 'channel', id: hd3Chan(g, p) }), HD3_COL.circuit[hd3Circuit(g, p)], hd3Name(hd3Chan(g, p))))),
      rows.length ? h('details', { open: true }, h('summary', {}, 'The same longitude in the sidereal sky'), table(['Activation', 'Nakṣatra · pāda', 'Marma', 'Point', 'Portal'], rows.map(r => [`${r.side} ${r.a.body.replace('_', ' ')}`, `${r.row.nakshatra} ${r.row.pada} (row ${r.row.row})`, r.row.marma || '—', r.row.point, r.row.portal])),
        note('The quarter comes from the activation’s longitude less the birth ayanāṃśa of the Vedic chart; the marma, point and portal are the notes’ assignment to that quarter, lit on the body.')) : null,
      e ? hd3Reading(h('p', {}, e.scene), h('p', {}, e.reading), h('table', { class: 'hd3-lines' }, e.lines.map(l => h('tr', { class: lines.has(l.line) ? 'on' : '' }, h('th', {}, `${g}.${l.line}`), h('td', {}, h('b', {}, l.lens), ' · ', l.question)))), hd3Quote(e.centre_question)) : null];
  }
  if (sel.kind === 'channel') {
    const id = sel.id, e = A['human_design.channels#' + id], [a, b] = id.split('-').map(Number), c = M.complete[id];
    const half = g => M.all.has(g) ? [M.P.has(g) && 'personality', M.D.has(g) && 'design', M.extra.has(g) && (M.ov.mode === 'transit' ? 'transit' : 'other chart')].filter(Boolean).join(' and ') : 'not active';
    return [h('h3', {}, `Channel ${id.replace('-', '–')}`, e ? h('small', {}, ' · ' + e.name) : null),
      facts([['Circuit', HD3_CIRCUIT_NAME[HD3_CIRCUIT_OF[id]]], ['State', c ? (c.category ? HD3_CATEGORY[c.category] : 'complete') : M.all.has(a) || M.all.has(b) ? 'one end active' : 'not active'], c && c.composition ? ['Layers', c.composition] : null,
        c && c.holder ? ['Whole channel held by', c.holder === 'a' ? 'this chart' : 'the other chart'] : null,
        [`Gate ${a} · ${HD3_CENTER_NAME[GATE_CENTER3[a]]}`, half(a)], [`Gate ${b} · ${HD3_CENTER_NAME[GATE_CENTER3[b]]}`, half(b)]]),
      h('div', { class: 'hd3-list' }, [a, b].map(g => hd3Chip(`Gate ${g}${hd3Title(g) ? ' · ' + hd3Title(g) : ''}`, () => hd3Select({ kind: 'gate', id: g }), HD3_COL.center[GATE_CENTER3[g]]))),
      e ? hd3Reading(h('p', {}, e.scene), h('p', {}, e.comparison), hd3Quote(e.question)) : null];
  }
  if (sel.kind === 'center') {
    const c = sel.id, e = A['human_design.centers#' + c], s = M.centers[c], k = (e && e.companions) || {}, roles = (ROLES3[c] || []).join(', ');
    return [h('h3', {}, HD3_CENTER_NAME[c], e ? h('small', {}, ' · ' + e.title) : null),
      facts([['State', s.state === 'open' ? 'open: no gate is active here' : s.state === 'undefined' ? 'undefined: a gate is active, no channel is complete' : 'defined'], ['Role', roles], ['Island', s.island], s.by && s.by !== 'natal' && s.by !== 'none' ? ['Defined by', s.by] : null]),
      h('div', { class: 'hd3-list' }, HD_CENTER_GATES[c].map(g => hd3Chip(String(g), () => hd3Select({ kind: 'gate', id: g }), M.all.has(g) ? hd3Hex(hd3GateColours(M, g)[0]) : null, hd3Title(g)))),
      e ? h('details', { open: true }, h('summary', {}, 'Beside it in the body (lit on the figure)'), facts([['Practice chakra', hd3ChakrasOf(c).map(r => `${r.name} (${r.label})`).join(', ')], ['Marma', k.marma], ['Channel', k.channel], ['Point', k.point], ['Internal portal', k.portal]]),
        note('A regional comparison from the notes: a centre is a place in a diagram, the others are places in other maps.')) : null,
      e ? hd3Reading(h('p', {}, e.intro), h('p', {}, e.chakra_note), h('p', {}, e.inquiry), hd3Quote(e.question)) : null]; // the notes' definition_note is a made-up example, easy to misread as this chart's
  }
  if (sel.kind === 'chakra') {
    const ck = BODY3.CHAKRAS.find(x => x.id === sel.id), row = ((D.hd_atlas && D.hd_atlas.tables.chakras) || []).find(r => r.id === sel.id), guide = ((D.body_atlas || {}).chakras || []).find(r => (BODY3.CHAKRA_ALIAS[r.id] || r.id) === sel.id);
    return [h('h3', {}, ck.name, h('small', {}, ' · ' + ck.label)), row ? facts([['Beside the BodyGraph', row.comparison]]) : null,
      row && row.centers.length ? h('div', { class: 'hd3-list' }, row.centers.map(c => hd3Chip(HD3_CENTER_NAME[c], () => hd3Select({ kind: 'center', id: c }), HD3_COL.center[c]))) : null,
      hd3Reading(row ? h('p', {}, row.note) : null, guide ? h('p', {}, guide.intro) : null, guide ? hd3Quote(guide.question) : null)];
  }
  if (sel.kind === 'marma') return [h('h3', {}, sel.id), note('A marma site of the classical 107, placed schematically on the figure.'), hd3Uses(m => (m.m || []).includes(sel.id))];
  if (sel.kind === 'organ') return [h('h3', {}, BODY3.ORGANS.find(x => x.id === sel.id).name), note('Drawn where a teaching chart places it; not anatomy to measure from.')];
  if (sel.kind === 'vertebra') { const v = BODY3.SPINE.find(x => x.id === sel.id); return [h('h3', {}, v.id, h('small', {}, ' · ' + BODY3.REGION[v.region].name + ' region')), hd3Uses(m => (m.r || []).includes(v.region))]; }
  return [];
}
const ROLES3 = { head: ['pressure'], ajna: ['awareness'], throat: ['expression'], g: ['identity'], heart: ['motor'], spleen: ['awareness'], solar_plexus: ['motor', 'awareness'], sacral: ['motor'], root: ['pressure', 'motor'] };
const hd3Hex = c => '#' + c.map(v => Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16).padStart(2, '0')).join('');
/* entries of the body notes that name something */
function hd3Uses(test) {
  const list = ((D.body_atlas || {}).manifestations || []).filter(test); if (!list.length) return null;
  return h('details', {}, h('summary', {}, `Named in ${list.length} entries of the body notes`), h('div', { class: 'hd3-list' }, list.slice(0, 60).map(m => hd3Chip(m.n, () => { hd3S().tab = 'body'; hd3Select({ kind: 'manifestation', entry: m }); }))));
}

/* ── overlays: the sky of a moment, or a second chart ── */
function hd3BaseRequest() { const c = HD.calculation || {}; return { when: { utc: HD.input.instant_utc }, config: { node_model: c.node_model, provider: c.provider } }; }
function hd3RunOverlay(extra) {
  HD3.overlayErr = null;
  if (!LIVE.ready) { HD3.overlayErr = 'This file has no live engine: make it with --live to choose any moment or person.'; return hd3Panel(); }
  const env = LIVE.execute(Object.assign({ op: 'human_design_overlay', base: hd3BaseRequest() }, extra));
  if (env.kind === 'error') HD3.overlayErr = `${env.error.code}: ${env.error.message}`; else HD3.overlay = env;
  HD3.focus = null; hd3Apply(); hd3Panel();
}
/* comparing two people is a choice, not a default: true when the file was made with a second person, or when the
   reader ticked "Compare two people" on the app's home page (kept in this browser) */
function hd3Comparing() {
  if ((D.hd_overlays || {}).connection) return true;
  try { return localStorage.getItem('eshana-studio-compare') === '1'; } catch (e) { return false; }
}
function hd3OverlayTab(M) {
  const pre = D.hd_overlays || {}, ov = M.ov, mode = ov ? ov.mode : 'none';
  const pick = (m) => { HD3.overlayErr = null; HD3.focus = null;
    if (m === 'none') HD3.overlay = null; else if (pre[m]) HD3.overlay = pre[m]; else if (m === 'transit') return hd3RunOverlay({ transit: { utc: (REF_UTC || new Date().toISOString()).slice(0, 19) + 'Z' } }); else { HD3.overlay = null; HD3.wantOther = true; }
    hd3Apply(); hd3Panel(); };
  // a second chart is offered only where comparing was asked for: the file carries one, or the reader ticked the app's checkbox
  const comparing = hd3Comparing(); if (!comparing) HD3.wantOther = false;
  const choices = [['none', 'The chart alone'], ['transit', 'The sky of a moment']].concat(comparing ? [['connection', 'A second chart']] : []);
  const out = [tabs(choices, HD3.wantOther && mode === 'none' ? 'connection' : mode, v => { HD3.wantOther = v === 'connection'; pick(v); })];
  if (HD3.overlayErr) out.push(h('p', { class: 'note na' }, HD3.overlayErr));
  if (mode === 'transit') {
    const at = HD3.overlay.positions.transit.instant_utc, input = h('input', { type: 'datetime-local', value: at.slice(0, 16), 'aria-label': 'Moment (UTC)' });
    const step = hours => hd3RunOverlay({ transit: { utc: new Date(Date.parse(HD3.overlay.positions.transit.instant_utc) + hours * 36e5).toISOString().slice(0, 19) + 'Z' } });
    out.push(h('div', { class: 'hd3-row' }, input, h('span', { class: 'note' }, 'UTC'), h('button', { class: 'btn', type: 'button', onclick: () => hd3RunOverlay({ transit: { utc: input.value + ':00Z' } }) }, 'Show'),
      LIVE.ready ? [h('button', { class: 'btn', type: 'button', onclick: () => step(-6) }, '−6 h'), h('button', { class: 'btn', type: 'button', onclick: () => step(6) }, '+6 h'), h('button', { class: 'btn', type: 'button', onclick: () => step(24) }, '+1 day')] : null));
    if (!LIVE.ready) out.push(note(`This file holds the sky of ${fmtTime(at)} only; make it with --live to step through time.`));
  }
  if (mode === 'connection' || HD3.wantOther) {
    if (LIVE.ready) { const d = h('input', { type: 'date', 'aria-label': 'Birth date' }), t = h('input', { type: 'time', 'aria-label': 'Birth time' }), z = h('input', { type: 'text', placeholder: 'Time zone, e.g. Asia/Kolkata', 'aria-label': 'Time zone', value: (HD.input || {}).civil_zone || '' });
      out.push(h('div', { class: 'hd3-row' }, d, t, z, h('button', { class: 'btn', type: 'button', onclick: () => hd3RunOverlay({ other: { when: { date: d.value, time: t.value, timezone: z.value } } }) }, 'Lay over'))); }
    else if (!pre.connection) out.push(note('Give the second birth when making the file (--partner), or choose Compare with… on the app’s home page.'));
  }
  if (ov) {
    const comp = ov.composite, who = ov.mode === 'transit' ? ['this chart', 'the sky'] : ['this chart', 'the other chart'];
    out.push(h('div', { class: 'hd3-legend-row' }, h('span', { class: 'hd3-sw', style: `--c:${HD3_COL.base}` }), who[0], h('span', { class: 'hd3-sw', style: `--c:${ov.mode === 'transit' ? HD3_COL.transit : HD3_COL.other}` }), who[1]),
      facts([['Together', `${comp.defined_centers.length} of 9 centres defined, ${comp.definition.replace(/_/g, ' ')} definition`], ['This chart alone', `${(ov.a || ov.natal).defined_centers.length} centres, ${(ov.a || ov.natal).definition.replace(/_/g, ' ')}`],
        ov.mode === 'transit' ? ['Islands joined', ov.islands_joined ? 'yes: the sky bridges two natal islands' : 'no'] : ['The other alone', `${ov.b.defined_centers.length} centres, ${ov.b.definition.replace(/_/g, ' ')}`]]));
    const groups = {}; for (const c of ov.channels) (groups[c.category] = groups[c.category] || []).push(c);
    for (const [cat, list] of Object.entries(groups)) out.push(h('h4', {}, `${HD3_CATEGORY[cat]} (${list.length})`), h('div', { class: 'hd3-list' }, list.map(c => hd3Chip(`${c.id.replace('-', '–')}${hd3Name(c.id) ? ' ' + hd3Name(c.id) : ''}`, () => hd3Select({ kind: 'channel', id: c.id }), HD3_COL.circuit[c.circuit],
      c.transit_bodies ? c.transit_bodies.map(b => `${b.bodies.join(', ')} at ${b.gate}`).join('; ') : c.holder ? `whole channel: ${c.holder === 'a' ? 'this chart' : 'the other'}` : ''))));
    const made = ov.centers.filter(c => c.defined_by === 'connection' || c.defined_by === 'transit');
    if (made.length) out.push(h('h4', {}, 'Centres defined only together'), h('div', { class: 'hd3-list' }, made.map(c => hd3Chip(HD3_CENTER_NAME[c.id], () => hd3Select({ kind: 'center', id: c.id }), HD3_COL.center[c.id]))));
    out.push(note('From human_design.overlay (human_design.flow@0.1). Type, authority and profile are read from the chart alone; an overlay changes none of them.'));
  }
  return out;
}

/* ── the body tab: layers, and a search of the body notes ── */
function hd3BodyTab() {
  const o = hd3S(), BA = D.body_atlas, sel = HD3.sel && HD3.sel.kind === 'manifestation' ? HD3.sel.entry : null;
  const out = [h('div', { class: 'hd3-list' }, HD3_LAYERS.map(([k, label]) => h('label', { class: 'chip hd3-toggle' }, h('input', { type: 'checkbox', checked: o.show[k], onchange: e => { o.show[k] = e.target.checked; save(); hd3Apply(); } }), label)))];
  if (!BA) return out.concat(note('This file was made without the body notes.'));
  const box = h('input', { type: 'search', class: 'hd3-search', placeholder: `Search ${BA.manifestations.length} entries: vertigo, grief, lower back…`, value: HD3.q, 'aria-label': 'Search the body notes' }), hits = h('div', { class: 'hd3-list hd3-hits' });
  const fill = () => { const q = HD3.q.trim().toLowerCase(); put(hits, !q ? [] : BA.manifestations.filter(m => m.n.toLowerCase().includes(q)).slice(0, 24).map(m => hd3Chip(m.n, () => hd3Select({ kind: 'manifestation', entry: m })))); };
  box.addEventListener('input', () => { HD3.q = box.value; fill(); }); fill();
  out.push(h('h4', {}, 'Body notes'), box, hits);
  if (sel) {
    const ck = id => BODY3.CHAKRAS.find(x => x.id === (BODY3.CHAKRA_ALIAS[id] || id)), centres = [...new Set((sel.c || []).flatMap(id => (((D.hd_atlas || {}).tables || {}).chakras || []).filter(r => r.id === (BODY3.CHAKRA_ALIAS[id] || id)).flatMap(r => r.centers)))];
    out.push(h('div', { class: 'hd3-reading' }, h('div', { class: 'hd3-reading-t' }, 'Reading · study notes'), h('h3', {}, sel.n), sel.q ? h('p', {}, h('i', {}, 'A situation to trace: '), sel.q) : null,
      facts([['Chakra inquiry', (sel.c || []).map(id => (ck(id) || {}).name || id).join(' · ')], ['Marma landmark', (sel.m || []).join(' · ')], ['Channel and point', [(sel.ch || []).join(', '), (sel.p || []).join(', ')].filter(Boolean).join(' · ')],
        ['Spinal regions (nerve chart)', (sel.r || []).map(r => BODY3.REGION[r].name).join(', ')], ['Bhāvas', (sel.h || []).join(', ')], ['Grahas', (sel.g || []).map(g => (G[g] || {}).en || g).join(', ')]]),
      centres.length ? h('div', { class: 'hd3-list' }, h('span', { class: 'note' }, 'BodyGraph centres beside those chakras:'), centres.map(c => hd3Chip(`${HD3_CENTER_NAME[c]} (${HD3.model.centers[c].state})`, () => hd3Select({ kind: 'center', id: c }), HD3_COL.center[c]))) : null));
  }
  out.push(h('p', { class: 'note hd3-caution' }, BA.caution), note('Places on the figure are schematic. A point without a placed position is put along its channel by its number.'));
  return out;
}

function hd3Legend() {
  const el = HD3.legend; if (!el) return; const o = hd3S(), M = HD3.model, sw = (c, t) => h('span', { class: 'hd3-key' }, h('span', { class: 'hd3-sw', style: `--c:${c}` }), t);
  const rows = M.ov ? [sw(HD3_COL.base, 'this chart'), sw(M.ov.mode === 'transit' ? HD3_COL.transit : HD3_COL.other, M.ov.mode === 'transit' ? 'the sky' : 'the other chart')]
    : o.color === 'circuit' ? Object.entries(HD3_COL.circuit).map(([k, c]) => sw(c, HD3_CIRCUIT_NAME[k].split(' · ').pop())) : o.color === 'centers' ? Object.entries(HD3_COL.center).map(([k, c]) => sw(c, HD3_CENTER_NAME[k]))
    : o.color === 'islands' ? (M.flow ? M.flow.islands : []).map(i => sw(HD3_COL.island[(i.id - 1) % 4], 'island ' + i.id)) : [sw(HD3_COL.personality, 'personality'), sw(HD3_COL.design, 'design'), sw('repeating-linear-gradient(90deg,#e8ecff 0 4px,#ff3b55 4px 8px)', 'both')];
  put(el, rows);
}

/* ── the page ── */
SIGIL['human-design-3d'] = '<path d="M12 2.5L15 7H9Z" class="ring"/><path d="M12 9L15.5 12.5L12 16L8.5 12.5Z" class="ring"/><rect x="9.5" y="17.5" width="5" height="4" class="ring"/><path d="M12 7V9M12 16V17.5" class="ray"/><ellipse cx="12" cy="12.5" rx="9.5" ry="3.4" class="ring" opacity=".55"/>';
page('human-design-3d', () => 'Human Design in 3D', 'Traditions', (b) => {
  if (!HD) return put(b, missing('Human Design in 3D', 'It needs an exact birth time.'));
  const o = hd3S(), bg = (attrsOf(HD)['human_design.bodygraph'] || {}).value || {};
  const canvas = h('canvas', { class: 'hd3-canvas', tabindex: '0', 'aria-label': 'The BodyGraph in three dimensions: drag or use the arrow keys to turn, plus and minus to zoom' }), labels = h('canvas', { class: 'hd3-labels', 'aria-hidden': 'true' });
  const legend = h('div', { class: 'hd3-legend' }), panel = h('div', { class: 'hd3-panel' }), stageBox = h('div', { class: 'hd3-stage' }, canvas, labels, legend);
  const view = (theta, phi, dist, target) => () => { const c = HD3.stage.cam; c.theta = theta; c.phi = phi; if (dist) { c.dist = dist; c.target = target; } HD3.stage.touch(); };
  const sel = (key, items) => h('select', { 'aria-label': 'Colour by', onchange: e => { o[key] = e.target.value; save(); hd3Apply(); } }, items.map(([v, t]) => h('option', { value: v, selected: o[key] === v }, t)));
  const check = (key, label) => h('label', { class: 'chip hd3-toggle' }, h('input', { type: 'checkbox', checked: o[key], onchange: e => { o[key] = e.target.checked; save(); hd3Apply(); } }), label);
  const bar = h('div', { class: 'hd3-bar-top' },
    h('label', {}, 'Colour by ', sel('color', [['layers', 'Personality and Design'], ['circuit', 'Circuit'], ['centers', 'Centre'], ['islands', 'Island']])),
    check('flow', 'Flow'), check('wiring', 'All 36 channels'), check('labels', 'Gate numbers'),
    h('label', { class: 'hd3-slider' }, 'Lift out of the body', h('input', { type: 'range', min: 0, max: 1, step: .05, value: o.lift, 'aria-label': 'Lift the BodyGraph out of the body', oninput: e => { o.lift = +e.target.value; save(); hd3Apply(); } })),
    h('span', { class: 'hd3-views' }, h('button', { class: 'btn', type: 'button', onclick: view(.0, .08) }, 'Front'), h('button', { class: 'btn', type: 'button', onclick: view(Math.PI / 2, .08) }, 'Side'), h('button', { class: 'btn', type: 'button', onclick: view(Math.PI, .08) }, 'Back'),
      h('button', { class: 'btn', type: 'button', onclick: view(.35, .1, 2.35, [0, 1.27, 0]) }, 'BodyGraph'), h('button', { class: 'btn', type: 'button', onclick: view(.35, .06, 4.1, [0, .9, 0]) }, 'Whole body'),
      h('button', { class: 'btn', type: 'button', 'aria-label': 'Zoom in', onclick: () => HD3.stage.zoom(.8) }, '+'), h('button', { class: 'btn', type: 'button', 'aria-label': 'Zoom out', onclick: () => HD3.stage.zoom(1.25) }, '−')));
  put(b, pageHead('human_design', 'Human Design in 3D', 'The BodyGraph inside the body: definition, flow, bridges and what sits beside each centre.'),
    h('div', { class: 'stats' }, ['type', 'authority', 'profile', 'definition'].map(k => stat(k, String(bg[k] || '—').replace(/_/g, ' ')))),
    bar, h('div', { class: 'hd3-wrap' }, stageBox, panel),
    note('Drag (or the arrow keys) to turn, Shift-drag to move, pinch, Ctrl-scroll or + and − to zoom, click anything to select it. The pulse on a complete channel runs from the pressure centres toward the Throat: a convention of this drawing.'));
  HD3.canvas = canvas; HD3.labels = labels; HD3.legend = legend; HD3.panel = panel; HD3.focus = null; HD3.ghost = null;
  let st = null; HD3.failed = null;
  try { st = hd3Build(canvas); if (!st) HD3.failed = 'the browser gave no WebGL2 context'; } catch (e) { HD3.failed = String(e && e.message || e); }
  const flat = why => put(stageBox, h('div', { class: 'hd3-nogl' }, h('p', {}, why + ' The flat chart shows the same BodyGraph.'), h('a', { class: 'btn', href: '#/human-design' }, 'Open the flat chart')));
  if (!st) { HD3.stage = null; flat('This browser cannot draw the 3D view (WebGL2 is not available).'); HD3.model = hd3Model(); hd3Panel(); return; }
  st.onLost = () => { HD3.failed = 'the browser took the graphics context away'; st.dispose(); HD3.stage = null; flat('The browser stopped the 3D view (its graphics were restarted). Open this page again to redraw it.'); };
  if (!HD3.overlay && o.tab === 'overlay') o.tab = 'structure';
  st.onTick = hd3Points; st.onFrame = hd3Labels;
  st.onPick = ev => { const hit = hd3Hit(ev); if (hit) hd3Select({ kind: hit.kind, id: hit.id }); else if (HD3.sel || HD3.focus) { HD3.focus = null; hd3Select(null); } };
  st.onHover = ev => { if (!ev) return untip(); const hit = hd3Hit(ev); canvas.style.cursor = hit ? 'pointer' : 'grab'; if (hit) hd3Tip(ev, hit); else untip(); };
  hd3Apply(); hd3Panel();
  // for the browser journeys: what is drawn, where a gate is on the page, and whether the loop is running
  window.eshanaHd3d = { running: () => st.running(), frames: () => st.frames(), size: () => st.size(), fps: st.fps, maxPixels: st.maxPixels, coverage: () => st.coverage(), select: hd3Select, stage: st,
    where: gate => { const p = st.project(hd3At(HD3.layout.gates[gate].at)), r = canvas.getBoundingClientRect(); return [r.left + p.x, r.top + p.y]; },
    state: () => ({ sel: HD3.sel && { kind: HD3.sel.kind, id: HD3.sel.id }, overlay: HD3.overlay ? HD3.overlay.mode : null, complete: Object.keys(HD3.model.complete), active: [...HD3.model.all],
      centers: Object.fromEntries(Object.entries(HD3.model.centers).map(([k, v]) => [k, v.state])), lit: HD3.hit ? { chakras: [...HD3.hit.chakras], marmas: [...HD3.hit.marmas], points: HD3.hit.points.map(x => x.id), courses: [...HD3.hit.courses] } : null }) };
  onLeave(() => { st.dispose(); HD3.stage = null; HD3.items = null; untip(); });
}, { blurb: 'the BodyGraph in the body: flow, bridges, overlays', section: 'human-design-3d' });
