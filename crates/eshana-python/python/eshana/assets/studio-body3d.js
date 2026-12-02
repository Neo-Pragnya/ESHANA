/* ESHANA Studio: the standing figure and what is placed in it for the 3D views.
   Everything here is ESHANA's own schematic geometry, in metres: +X is the figure's left (the viewer's right when
   it faces you), +Y is up from the floor, +Z is the front. The figure is a smooth shape made from rounded limbs, not
   a scan of anyone; organs, vertebrae, marma sites, channel courses and points are placed where a teaching chart
   would put them, to the nearest few centimetres. None of it is anatomy to measure from.

   The BodyGraph is a diagram laid into this body, not part of it: its Spleen centre sits to the viewer's left by
   the diagram's convention, while the organ of that name is drawn on the body's own left. */
const BODY3 = (() => {
  const { add, sub, mul, dot, len, unit } = GL3;
  /* ── the figure as a distance function: negative inside ── */
  const smin = (a, b, k) => { const hh = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - hh * hh * k * .25; };
  const cone = (p, a, b, ra, rb) => { const pa = sub(p, a), ba = sub(b, a), t = Math.max(0, Math.min(1, dot(pa, ba) / dot(ba, ba))); return len(sub(pa, mul(ba, t))) - (ra + (rb - ra) * t); };
  const ball = (p, c, r) => { const q = [(p[0] - c[0]) / r[0], (p[1] - c[1]) / r[1], (p[2] - c[2]) / r[2]], k = len(q); return (k - 1) * Math.min(r[0], r[1], r[2]) * (k < 1 ? 1 : .9); };
  const J = { shoulder: [.2, 1.4, 0], elbow: [.27, 1.12, 0], wrist: [.32, .86, .03], hand: [.345, .72, .05], hip: [.09, .9, 0], knee: [.1, .5, .01], ankle: [.1, .09, -.01], toe: [.11, .03, .13] };
  function sdf(x, y, z) {
    const p = [Math.abs(x), y, z]; // the figure is symmetric: measure the left half
    let d = ball(p, [0, 1.605, .008], [.083, .115, .098]);
    d = smin(d, cone(p, [0, 1.43, -.005], [0, 1.53, 0], .052, .047), .03);
    d = smin(d, ball(p, [0, 1.25, 0], [.165, .175, .105]), .05);
    d = smin(d, cone(p, [0, 1.395, -.005], [.165, 1.4, -.005], .06, .052), .05);
    d = smin(d, ball(p, [0, 1.06, .004], [.138, .14, .096]), .06);
    d = smin(d, ball(p, [0, .925, 0], [.168, .115, .106]), .06);
    d = smin(d, cone(p, J.shoulder, J.elbow, .047, .039), .035);
    d = smin(d, cone(p, J.elbow, J.wrist, .037, .027), .02);
    d = smin(d, cone(p, J.wrist, J.hand, .028, .02), .02);
    d = smin(d, cone(p, J.hip, J.knee, .082, .053), .05);
    d = smin(d, cone(p, J.knee, J.ankle, .051, .034), .025);
    d = smin(d, cone(p, [.1, .045, -.025], J.toe, .04, .028), .03);
    return d;
  }
  const BOUNDS = [[-.42, -.02, -.2], [.42, 1.76, .2]];
  /* move a point onto the skin (or `lift` metres outside it): marma sites, points and channel courses sit on the surface */
  function onSkin(q, lift = .004) {
    let p = q.slice();
    for (let k = 0; k < 6; k++) {
      const d = sdf(p[0], p[1], p[2]) - lift, e = .002;
      const g = unit([sdf(p[0] + e, p[1], p[2]) - sdf(p[0] - e, p[1], p[2]), sdf(p[0], p[1] + e, p[2]) - sdf(p[0], p[1] - e, p[2]), sdf(p[0], p[1], p[2] + e) - sdf(p[0], p[1], p[2] - e)]);
      p = sub(p, mul(g, d));
    }
    return p;
  }
  const mirror = p => [-p[0], p[1], p[2]];

  /* ── the eight practice chakras on the midline (index 0 the lower crown, 7 the upper crown) ── */
  const CHAKRAS = [
    { id: 'kula_sahasrara', name: 'Kula Sahasrāra', label: 'Lower crown', at: [0, .012, .02], col: '#c2255c' },
    { id: 'muladhara', name: 'Mūlādhāra', label: 'Root', at: [0, .875, -.01], col: '#ff453a' },
    { id: 'svadhisthana', name: 'Svādhiṣṭhāna', label: 'Sacral', at: [0, .965, .005], col: '#ff8f1f' },
    { id: 'manipura', name: 'Maṇipūra', label: 'Solar plexus', at: [0, 1.085, .015], col: '#ffd60a' },
    { id: 'anahata', name: 'Anāhata', label: 'Heart', at: [0, 1.29, .015], col: '#34d058' },
    { id: 'vishuddhi', name: 'Viśuddhi', label: 'Throat', at: [0, 1.46, .0], col: '#2ea8ff' },
    { id: 'ajna', name: 'Ājñā', label: 'Brow', at: [0, 1.62, .02], col: '#7b61ff' },
    { id: 'akula_sahasrara', name: 'Akula Sahasrāra', label: 'Upper crown', at: [0, 1.775, 0], col: '#e9d8ff' },
  ];
  const CHAKRA_ALIAS = { sahasrara: 'akula_sahasrara' };
  /* Iḍā (left, lunar), Piṅgalā (right, solar) and Suṣumṇā (centre) as a haṭha-yoga account draws them */
  function nadi(side) {
    const pts = [], y0 = .875, y1 = 1.62;
    for (let k = 0; k <= 60; k++) { const t = k / 60, a = t * Math.PI * 5; pts.push(side === 0 ? [0, y0 + (1.74 - y0) * t, -.015] : [side * .034 * Math.sin(a), y0 + (y1 - y0) * t, -.015 + .026 * Math.cos(a) * side]); }
    return pts;
  }

  /* ── the spine: 24 vertebrae, sacrum and coccyx, by region ── */
  const SPINE = [];
  const spineAt = y => [0, y, -.062 - .018 * Math.sin((y - .92) / .6 * Math.PI * 2 - .6)];
  [['cervical', 'C', 7, 1.535, 1.43], ['thoracic', 'T', 12, 1.412, 1.135], ['lumbar', 'L', 5, 1.112, .995]].forEach(([region, letter, n, top, bottom]) => {
    for (let k = 0; k < n; k++) SPINE.push({ id: letter + (k + 1), region, at: spineAt(top + (bottom - top) * k / (n - 1)), r: [.015 + .006 * (region !== 'cervical') + .003 * (region === 'lumbar'), .0085, .013] });
  });
  SPINE.push({ id: 'Sacrum', region: 'sacral', at: [0, .945, -.074], r: [.034, .03, .016] }, { id: 'Coccyx', region: 'sacral', at: [0, .9, -.066], r: [.012, .014, .01] });
  const REGION = { cranial: { name: 'Cranial', col: '#c4b5fd' }, cervical: { name: 'Cervical', col: '#7dd3fc' }, thoracic: { name: 'Thoracic', col: '#86efac' }, lumbar: { name: 'Lumbar', col: '#fde047' }, sacral: { name: 'Sacral', col: '#fda4af' } };

  /* ── organs: where a teaching chart places them, on the body's own sides ── */
  const ORGANS = [
    { id: 'brain', name: 'Brain', region: 'cranial', col: '#d8b4fe', parts: [[[-.034, 1.64, .0], [.034, .052, .076]], [[.034, 1.64, .0], [.034, .052, .076]], [[0, 1.585, -.045], [.034, .024, .028]]] },
    { id: 'thyroid', name: 'Thyroid', col: '#f9a8d4', parts: [[[-.016, 1.46, .028], [.012, .016, .009]], [[.016, 1.46, .028], [.012, .016, .009]]] },
    { id: 'lungs', name: 'Lungs', col: '#93c5fd', parts: [[[-.078, 1.3, -.005], [.052, .105, .06]], [[.08, 1.305, -.005], [.047, .098, .058]]] },
    { id: 'heart', name: 'Heart', col: '#f43f5e', parts: [[[.018, 1.275, .032], [.04, .05, .036]]] },
    { id: 'liver', name: 'Liver', col: '#b45309', parts: [[[-.058, 1.15, .02], [.085, .044, .062]]] },
    { id: 'stomach', name: 'Stomach', col: '#fb923c', parts: [[[.058, 1.14, .03], [.05, .04, .04]]] },
    { id: 'spleen_organ', name: 'Spleen (organ)', col: '#a855f7', parts: [[[.118, 1.15, -.03], [.026, .04, .024]]] },
    { id: 'pancreas', name: 'Pancreas', col: '#fde68a', parts: [[[.008, 1.105, .0], [.062, .014, .015]]] },
    { id: 'kidneys', name: 'Kidneys', col: '#be123c', parts: [[[-.062, 1.085, -.05], [.024, .042, .021]], [[.062, 1.095, -.05], [.024, .042, .021]]] },
    { id: 'intestines', name: 'Intestines', col: '#fda4af', tube: [[[-.09, .955, .02], [-.092, 1.06, .03], [-.05, 1.085, .045], [.05, 1.085, .045], [.092, 1.06, .03], [.09, .955, .015], [.03, .925, .0]],
      [[-.04, 1.05, .04], [.04, 1.04, .05], [.045, 1.015, .05], [-.045, 1.01, .05], [-.045, .985, .05], [.045, .98, .05], [.04, .958, .045], [-.03, .955, .04]]], r: [.017, .011] },
    { id: 'bladder', name: 'Bladder', col: '#fcd34d', parts: [[[0, .915, .045], [.034, .028, .03]]] },
    { id: 'reproductive', name: 'Reproductive organs', col: '#f472b6', parts: [[[0, .905, -.005], [.03, .024, .024]]] },
  ];

  /* ── marma sites (the classical 107), keyed by name and region; given for the left, mirrored for the right ── */
  const MARMA = {
    'Kakshadhara|arm': [.165, 1.365, .06], 'Lohitaksha|arm': [.185, 1.33, .03], 'Urvi|arm': [.235, 1.26, .03], 'Ani|arm': [.26, 1.165, .03], 'Kurpara|arm': [.272, 1.12, -.03],
    'Indrabasti|arm': [.295, .99, .035], 'Manibandha|arm': [.32, .86, .045], 'Kurchashiras|hand': [.326, .835, .055], 'Kurcha|hand': [.332, .8, .06], 'Talahridaya|hand': [.336, .775, .065], 'Kshipra|hand': [.342, .755, .075],
    'Vitapa|leg': [.045, .895, .09], 'Lohitaksha|leg': [.09, .87, .09], 'Urvi|leg': [.095, .7, .08], 'Ani|leg': [.1, .56, .07], 'Janu|leg': [.1, .5, .07], 'Indrabasti|leg': [.1, .3, -.06],
    'Gulpha|leg': [.125, .09, -.01], 'Kurchashiras|foot': [.1, .05, -.07], 'Kurcha|foot': [.105, .06, .08], 'Talahridaya|foot': [.105, -.01, .06], 'Kshipra|foot': [.1, .05, .15],
    'Guda|trunk': [0, .855, -.04], 'Basti|trunk': [0, .93, .12], 'Nabhi|trunk': [0, 1.06, .12], 'Hridaya|trunk': [0, 1.29, .12], 'Stanamula|trunk': [.075, 1.265, .12], 'Stanarohita|trunk': [.075, 1.305, .12],
    'Apalapa|trunk': [.135, 1.34, .08], 'Apastambha|trunk': [.045, 1.325, .12],
    'Katikataruna|back': [.075, .92, -.12], 'Kukundara|back': [.045, .955, -.12], 'Nitamba|back': [.115, .985, -.1], 'Parshvasandhi|back': [.115, 1.045, -.1], 'Brihati|back': [.07, 1.27, -.12],
    'Amsaphalaka|back': [.1, 1.34, -.12], 'Amsa|back': [.13, 1.43, -.03],
    'Nila|head and neck': [.028, 1.47, .06], 'Manya|head and neck': [.05, 1.485, .03], 'Krikatika|head and neck': [.03, 1.525, -.08], 'Vidhura|head and neck': [.08, 1.575, -.035], 'Phana|head and neck': [.02, 1.59, .12],
    'Apanga|head and neck': [.058, 1.615, .09], 'Avarta|head and neck': [.045, 1.642, .1], 'Shankha|head and neck': [.085, 1.625, .04], 'Utkshepa|head and neck': [.082, 1.66, .03],
    'Sthapani|head and neck': [0, 1.625, .12], 'Adhipati|head and neck': [0, 1.74, 0],
  };
  /* sites that come several to a side or along the midline */
  const MARMA_SET = {
    'Matrika|head and neck': [[.035, 1.5, .05], [.048, 1.5, .02], [.05, 1.47, .035], [.04, 1.455, .06]],
    'Shringataka|head and neck': [[-.03, 1.6, .03], [.03, 1.6, .03], [0, 1.585, .06], [0, 1.6, -.01]],
    'Simanta|head and neck': [[0, 1.73, .04], [0, 1.72, -.05], [-.05, 1.715, 0], [.05, 1.715, 0], [0, 1.69, .085]],
  };
  const INNER = new Set(['Shringataka|head and neck', 'Guda|trunk']); // inside the body rather than on the skin
  function marmaSites(list) {
    const seen = {}, out = [];
    for (const m of list || []) {
      const key = `${m.name}|${m.region}`, nth = seen[key + m.side] = (seen[key + m.side] || 0) + 1;
      let at = MARMA[key];
      if (MARMA_SET[key]) { const set = MARMA_SET[key]; at = set[(m.side ? nth - 1 : nth - 1) % set.length]; }
      if (!at) continue;
      if (m.side === 'right') at = mirror(at);
      out.push({ label: m.label, name: m.name, region: m.region, side: m.side, nth, at: INNER.has(key) ? at : onSkin(at) });
    }
    return out;
  }

  /* ── the fourteen channels as courses on the left side (the twelve are mirrored), in the order their points count ── */
  const CHANNELS = {
    Lung: { code: 'LU', n: 11, col: '#e5e7eb', pts: [[.14, 1.37, .09], [.2, 1.36, .05], [.245, 1.22, .05], [.265, 1.12, .05], [.3, .98, .06], [.325, .86, .06], [.345, .76, .08]] },
    'Large Intestine': { code: 'LI', n: 20, col: '#cbd5e1', pts: [[.35, .72, .07], [.335, .77, .05], [.325, .86, .0], [.3, .99, -.01], [.275, 1.12, -.01], [.24, 1.27, -.01], [.2, 1.43, 0], [.09, 1.48, .03], [.04, 1.55, .1], [.02, 1.585, .12]] },
    Stomach: { code: 'ST', n: 45, col: '#fde047', pts: [[.03, 1.6, .12], [.03, 1.565, .12], [.06, 1.545, .08], [.035, 1.47, .07], [.075, 1.4, .1], [.075, 1.27, .13], [.04, 1.06, .13], [.05, .93, .12], [.1, .8, .1], [.115, .5, .07], [.115, .44, .06], [.11, .1, .04], [.115, .04, .15]] },
    Spleen: { code: 'SP', n: 21, col: '#facc15', pts: [[.085, .04, .14], [.075, .09, .0], [.07, .3, .0], [.07, .5, .03], [.06, .75, .07], [.07, .93, .11], [.08, 1.1, .12], [.12, 1.25, .1], [.16, 1.22, .03]] },
    Heart: { code: 'HT', n: 9, col: '#f87171', pts: [[.18, 1.34, .01], [.235, 1.22, -.02], [.262, 1.12, -.02], [.295, .98, .0], [.315, .86, .03], [.34, .74, .03]] },
    'Small Intestine': { code: 'SI', n: 19, col: '#fb7185', pts: [[.345, .73, .02], [.325, .86, .0], [.3, .99, -.04], [.275, 1.12, -.05], [.23, 1.3, -.06], [.11, 1.32, -.12], [.1, 1.43, -.05], [.06, 1.5, .02], [.075, 1.57, .07], [.085, 1.595, .01]] },
    Bladder: { code: 'BL', n: 67, col: '#60a5fa', pts: [[.02, 1.62, .12], [.02, 1.72, .06], [.02, 1.7, -.07], [.03, 1.55, -.09], [.03, 1.4, -.12], [.03, 1.2, -.12], [.03, 1.06, -.11], [.025, .93, -.12], [.08, .82, -.1], [.1, .65, -.09], [.1, .5, -.07], [.1, .32, -.07], [.115, .1, -.04], [.13, .04, .12]] },
    Kidney: { code: 'KI', n: 27, col: '#3b82f6', pts: [[.105, -.01, .08], [.075, .09, -.03], [.07, .3, -.03], [.07, .5, 0], [.05, .75, .04], [.015, .93, .12], [.015, 1.1, .13], [.04, 1.3, .13], [.04, 1.4, .1]] },
    Pericardium: { code: 'PC', n: 9, col: '#f472b6', pts: [[.1, 1.28, .13], [.19, 1.34, .04], [.245, 1.22, .02], [.268, 1.12, .02], [.3, .98, .04], [.315, .9, .05], [.335, .775, .065], [.348, .71, .06]] },
    'Triple Energizer': { code: 'TE', n: 23, col: '#fb923c', pts: [[.345, .715, .04], [.325, .86, .0], [.3, .99, -.02], [.275, 1.12, -.03], [.24, 1.27, -.03], [.19, 1.43, -.02], [.08, 1.5, -.03], [.09, 1.57, -.02], [.09, 1.62, .02], [.06, 1.635, .1]] },
    Gallbladder: { code: 'GB', n: 44, col: '#4ade80', pts: [[.06, 1.615, .09], [.09, 1.6, .01], [.085, 1.67, 0], [.04, 1.53, -.09], [.12, 1.43, -.03], [.16, 1.25, .02], [.15, 1.08, .03], [.14, .9, -.07], [.14, .7, 0], [.135, .5, 0], [.13, .3, 0], [.125, .09, 0], [.125, .04, .13]] },
    Liver: { code: 'LR', n: 14, col: '#22c55e', pts: [[.1, .04, .15], [.085, .1, .03], [.075, .3, .02], [.075, .5, .03], [.06, .75, .07], [.03, .91, .11], [.09, 1.05, .11], [.09, 1.18, .11]] },
    'Conception Vessel': { code: 'CV', n: 24, mid: true, col: '#f0abfc', pts: [[0, .86, .03], [0, .93, .12], [0, .98, .13], [0, 1.06, .13], [0, 1.13, .13], [0, 1.29, .13], [0, 1.4, .1], [0, 1.455, .07], [0, 1.52, .08], [0, 1.56, .12]] },
    'Governing Vessel': { code: 'GV', n: 28, mid: true, col: '#a5b4fc', pts: [[0, .875, -.08], [0, .95, -.13], [0, 1.1, -.12], [0, 1.3, -.13], [0, 1.45, -.09], [0, 1.53, -.09], [0, 1.68, -.09], [0, 1.74, 0], [0, 1.675, .11], [0, 1.59, .13]] },
  };
  let courses = null;
  /* each course laid on the skin, as a smooth list of points */
  function channelCourses() {
    if (courses) return courses; courses = {};
    for (const [name, c] of Object.entries(CHANNELS)) courses[name] = Object.assign({ name }, c, { path: GL3.spline(c.pts, 6).map(p => onSkin(p, .005)) });
    return courses;
  }
  /* points whose place is given; any other point is put along its channel by its number (approximate) */
  const POINT = {
    BL23: [.03, 1.06, -.11], BL32: [.025, .93, -.12], BL40: [.1, .5, -.07], BL57: [.1, .32, -.07], CV1: [0, .86, .02], CV4: [0, .98, .13], CV12: [0, 1.13, .13], CV17: [0, 1.29, .13], CV22: [0, 1.455, .07],
    GB1: [.06, 1.615, .09], GB20: [.04, 1.53, -.09], GB30: [.14, .9, -.07], GV16: [0, 1.535, -.09], GV20: [0, 1.74, 0], GV24: [0, 1.675, .11], HT1: [.18, 1.34, .01], HT7: [.315, .86, .03], KI1: [.105, -.01, .08],
    KI3: [.075, .09, -.03], LI4: [.335, .77, .05], LI11: [.275, 1.12, -.01], LI20: [.02, 1.585, .12], LR14: [.09, 1.18, .11], LU1: [.14, 1.37, .09], PC6: [.315, .9, .05], PC8: [.335, .775, .065], SI11: [.11, 1.32, -.12],
    SI19: [.085, 1.595, .01], SP4: [.08, .06, .07], ST4: [.03, 1.565, .12], ST6: [.06, 1.545, .08], ST36: [.115, .44, .06],
  };
  const along = (path, t) => { const k = Math.max(0, Math.min(path.length - 1.001, t * (path.length - 1))), i = Math.floor(k); return GL3.mix(path[i], path[i + 1], k - i); };
  /* where a point such as "PC7" or "PC7 dàlíng" sits: { at, channel, exact } or null */
  function pointSite(code) {
    const m = String(code || '').match(/^([A-Z]{2})(\d+)/); if (!m) return null;
    const entry = Object.entries(CHANNELS).find(([, c]) => c.code === m[1]); if (!entry) return null;
    const id = m[1] + m[2], [name, c] = entry;
    if (POINT[id]) return { id, channel: name, exact: true, mid: !!c.mid, at: onSkin(POINT[id], .006) };
    return { id, channel: name, exact: false, mid: !!c.mid, at: along(channelCourses()[name].path, (Math.min(c.n, +m[2]) - 1) / Math.max(1, c.n - 1)) };
  }
  /* internal portals of the contemplative map, on or near the midline */
  const PORTALS = {
    Brahmarandhra: [0, 1.735, 0], 'Bindu Visarga': [0, 1.7, -.06], 'Guru Cakra': [0, 1.675, .0], 'Candra Reservoir': [0, 1.61, -.02], 'Rudra Granthi': [0, 1.62, .03], 'Talu Cakra': [0, 1.585, .02], 'Lalana Cakra': [0, 1.57, .03],
    'Indra Yoni': [0, 1.555, .0], 'Jalandhara Bandha': [0, 1.47, .01], 'Vishnu Granthi': [0, 1.29, .02], 'Shankhini Nadi': [0, 1.2, -.02], 'Surya Reservoir': [0, 1.1, .02], 'Uddiyana Bandha': [0, 1.05, .03],
    'Kanda Mula': [0, .95, .0], 'Yoni Mudra': [0, .9, .03], 'Brahma Granthi': [0, .885, -.01], 'Mula Bandha': [0, .862, .0],
  };

  /* ── the BodyGraph laid into the body: the flat chart's own geometry (studio-charts.js) given height and depth ── */
  const Y_MAP = [[28, 1.745], [108, 1.66], [132, 1.642], [210, 1.562], [252, 1.5], [336, 1.4], [360, 1.345], [480, 1.185], [528, 1.09], [616, .985], [640, .955], [722, .855]];
  const yOf = y => { if (y <= Y_MAP[0][0]) return Y_MAP[0][1]; for (let k = 1; k < Y_MAP.length; k++) if (y <= Y_MAP[k][0]) { const [a, b] = [Y_MAP[k - 1], Y_MAP[k]]; return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0]); } return Y_MAP[Y_MAP.length - 1][1]; };
  const xOf = x => (x - 200) * .00098;
  const CENTER_Z = { head: .0, ajna: .02, throat: .03, g: .05, heart: .06, sacral: .05, root: .03, spleen: .005, solar_plexus: .005 };
  const THICK = .022;
  /* the corners of a centre's outline, read from its path (M, L, H and V only) */
  function shapePoly(d) {
    const out = []; let x = 0, y = 0;
    for (const m of d.matchAll(/([MLHV])\s*([-\d.\s]*)/g)) { const n = m[2].trim().split(/\s+/).map(Number); if (m[1] === 'H') x = n[0]; else if (m[1] === 'V') y = n[0]; else { x = n[0]; y = n[1]; } out.push([xOf(x), yOf(y)]); }
    return out;
  }
  let layout = null;
  /* centres as outlines with depth, gates as points on their front faces, channels as curves that bow out to the front */
  function bodygraph() {
    if (layout) return layout;
    const centers = {}, gates = {}, channels = {};
    for (const [id, d] of Object.entries(HDS_SHAPE)) {
      let poly = shapePoly(d); const area = poly.reduce((s, p, k) => { const q = poly[(k + 1) % poly.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0);
      if (area < 0) poly = poly.reverse();
      const cx = poly.reduce((s, p) => s + p[0], 0) / poly.length, cy = poly.reduce((s, p) => s + p[1], 0) / poly.length;
      centers[id] = { id, poly, z0: CENTER_Z[id] - THICK / 2, z1: CENTER_Z[id] + THICK / 2, at: [cx, cy, CENTER_Z[id]] };
    }
    for (const [c, list] of Object.entries(HD_CENTER_GATES)) for (const g of list) { const [x, y] = HDS_GATE[g]; gates[g] = { gate: g, center: c, at: [xOf(x), yOf(y), CENTER_Z[c] + THICK / 2 + .004] }; }
    for (const [a, b] of HD_CHANNELS) {
      const p = gates[a].at, q = gates[b].at, mid = GL3.mix(p, q, .5), d = len(sub(q, p)), side = Math.abs(mid[0]) < .012 ? 0 : Math.sign(mid[0]);
      const wide = Math.abs(q[0] - p[0]) > .04 && Math.abs(q[1] - p[1]) > .04;
      const ctrl = [mid[0] + (wide ? side * .03 : 0), mid[1], mid[2] + .012 + d * .32];
      channels[`${Math.min(a, b)}-${Math.max(a, b)}`] = { id: `${Math.min(a, b)}-${Math.max(a, b)}`, a, b, path: GL3.bezier(p, ctrl, q, 20), mid: GL3.bezier(p, ctrl, q, 2)[1], length: d };
    }
    return (layout = { centers, gates, channels, pivot: [0, 1.265, .05] });
  }
  return { sdf, BOUNDS, onSkin, mirror, CHAKRAS, CHAKRA_ALIAS, nadi, SPINE, REGION, ORGANS, marmaSites, CHANNELS, channelCourses, pointSite, PORTALS, bodygraph, J };
})();
