/* ESHANA Studio: a small WebGL2 scene kit for the 3D views (the BodyGraph in the body).
   It is ESHANA's own: no library is loaded and nothing is fetched. It draws four kinds of thing: lit meshes (solid,
   see-through or glass), tubes that carry a travelling pulse, soft glowing points, and thin lines. A page builds
   geometry with the helpers, hands it to a stage and moves the camera; labels are drawn by the page on a 2D canvas
   laid over the stage, using stage.project().

   The stage follows the studio's rules for staying light (see the sky in studio-core.js): one animation loop at
   most, at most 30 frames a second while something moves and none when nothing does, a capped pixel count however
   large or dense the window, a pause whenever the tab is hidden, the window is not focused or nobody has touched
   anything for a while, and everything released when the page is left. */
const GL3 = (() => {
  const FPS = 30, IDLE_MS = 45000, MAX_PIXELS = 1.7e6, MAX_DPR = 1.5;
  const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const len = a => Math.hypot(a[0], a[1], a[2]), unit = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const hex = c => { const n = parseInt(c.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };

  /* ── matrices (column-major) ── */
  function perspective(fovy, aspect, near, far) {
    const f = 1 / Math.tan(fovy / 2), m = new Float32Array(16);
    m[0] = f / aspect; m[5] = f; m[10] = (far + near) / (near - far); m[11] = -1; m[14] = 2 * far * near / (near - far); return m;
  }
  function lookAt(eye, at, up) {
    const z = unit(sub(eye, at)), x = unit(cross(up, z)), y = cross(z, x);
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
  }
  function matmul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    return o;
  }

  /* ── geometry: plain arrays a page fills and hands to the stage ── */
  const geo = () => ({ p: [], n: [], c: [], u: [], i: [] });
  function push(g, p, n, c, u) { g.p.push(p[0], p[1], p[2]); g.n.push(n[0], n[1], n[2]); g.c.push(c[0], c[1], c[2], c[3] == null ? 0 : c[3]); g.u.push(u || 0); return g.p.length / 3 - 1; }
  /* an ellipsoid (a sphere when rad is a number); col is [r, g, b, glow] */
  function addEllipsoid(g, c, rad, col, seg = 10) {
    const r = typeof rad === 'number' ? [rad, rad, rad] : rad, rows = seg, cols = seg * 2, base = g.p.length / 3;
    for (let a = 0; a <= rows; a++) for (let b = 0; b <= cols; b++) {
      const th = a / rows * Math.PI, ph = b / cols * 2 * Math.PI, d = [Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph)];
      push(g, [c[0] + d[0] * r[0], c[1] + d[1] * r[1], c[2] + d[2] * r[2]], unit([d[0] / r[0], d[1] / r[1], d[2] / r[2]]), col);
    }
    for (let a = 0; a < rows; a++) for (let b = 0; b < cols; b++) { const k = base + a * (cols + 1) + b; g.i.push(k, k + 1, k + cols + 1, k + 1, k + cols + 2, k + cols + 1); }
    return g;
  }
  /* a flat shape (points [x, y], anticlockwise seen from the front) given thickness from z0 (back) to z1 (front) */
  function addPrism(g, poly, z0, z1, col) {
    const n = poly.length, cx = poly.reduce((s, q) => s + q[0], 0) / n, cy = poly.reduce((s, q) => s + q[1], 0) / n;
    for (const [z, nz] of [[z1, 1], [z0, -1]]) {
      const c = push(g, [cx, cy, z], [0, 0, nz], col), ring = poly.map(q => push(g, [q[0], q[1], z], [0, 0, nz], col));
      for (let k = 0; k < n; k++) { const a = ring[k], b = ring[(k + 1) % n]; if (nz > 0) g.i.push(c, a, b); else g.i.push(c, b, a); }
    }
    for (let k = 0; k < n; k++) {
      const a = poly[k], b = poly[(k + 1) % n], nx = b[1] - a[1], ny = a[0] - b[0], nn = unit([nx, ny, 0]);
      const i0 = push(g, [a[0], a[1], z1], nn, col), i1 = push(g, [b[0], b[1], z1], nn, col), i2 = push(g, [b[0], b[1], z0], nn, col), i3 = push(g, [a[0], a[1], z0], nn, col);
      g.i.push(i0, i3, i2, i0, i2, i1);
    }
    return g;
  }
  /* a tube along a list of points; u runs u0..u1 along it (the pulse and the two-colour split read it) */
  function addTube(g, pts, r, col = [1, 1, 1, 0], seg = 8, u0 = 0, u1 = 1) {
    const n = pts.length; if (n < 2) return g;
    const tan = pts.map((_, k) => unit(sub(pts[Math.min(n - 1, k + 1)], pts[Math.max(0, k - 1)])));
    let nor = unit(cross(tan[0], Math.abs(tan[0][1]) < .9 ? [0, 1, 0] : [1, 0, 0]));
    const base = g.p.length / 3, rad = typeof r === 'function' ? r : () => r;
    for (let k = 0; k < n; k++) {
      nor = unit(sub(nor, mul(tan[k], dot(nor, tan[k])))); const bin = cross(tan[k], nor), t = k / (n - 1);
      for (let a = 0; a <= seg; a++) { const an = a / seg * 2 * Math.PI, d = add(mul(nor, Math.cos(an)), mul(bin, Math.sin(an))); push(g, add(pts[k], mul(d, rad(t))), d, col, u0 + (u1 - u0) * t); }
    }
    for (let k = 0; k < n - 1; k++) for (let a = 0; a < seg; a++) { const q = base + k * (seg + 1) + a; g.i.push(q, q + seg + 1, q + 1, q + 1, q + seg + 1, q + seg + 2); }
    return g;
  }
  /* points along a quadratic curve from a to b pulled toward c */
  const bezier = (a, c, b, n = 16) => Array.from({ length: n + 1 }, (_, k) => { const t = k / n, s = 1 - t; return [s * s * a[0] + 2 * s * t * c[0] + t * t * b[0], s * s * a[1] + 2 * s * t * c[1] + t * t * b[1], s * s * a[2] + 2 * s * t * c[2] + t * t * b[2]]; });
  /* a smooth curve through points (Catmull-Rom) */
  function spline(pts, per = 8) {
    const out = [], P = k => pts[Math.max(0, Math.min(pts.length - 1, k))];
    for (let k = 0; k < pts.length - 1; k++) for (let j = 0; j < per; j++) {
      const t = j / per, t2 = t * t, t3 = t2 * t, p0 = P(k - 1), p1 = P(k), p2 = P(k + 1), p3 = P(k + 2);
      out.push([0, 1, 2].map(d => .5 * (2 * p1[d] + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t2 + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t3)));
    }
    out.push(pts[pts.length - 1]); return out;
  }
  /* the surface where a distance function crosses zero, as a smooth mesh (surface nets on a grid) */
  function surfaceNets(f, lo, hi, cell, col = [1, 1, 1, 0]) {
    const nx = Math.ceil((hi[0] - lo[0]) / cell) + 1, ny = Math.ceil((hi[1] - lo[1]) / cell) + 1, nz = Math.ceil((hi[2] - lo[2]) / cell) + 1;
    const val = new Float32Array(nx * ny * nz), at = (i, j, k) => i + nx * (j + ny * k);
    for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) val[at(i, j, k)] = f(lo[0] + i * cell, lo[1] + j * cell, lo[2] + k * cell);
    const g = geo(), vert = new Int32Array(nx * ny * nz).fill(-1), e = 1e-3;
    const CORN = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
    const EDGE = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
    for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const v = CORN.map(c => val[at(i + c[0], j + c[1], k + c[2])]); let mask = 0; for (let q = 0; q < 8; q++) if (v[q] < 0) mask |= 1 << q;
      if (mask === 0 || mask === 255) continue;
      let sx = 0, sy = 0, sz = 0, m = 0;
      for (const [a, b] of EDGE) if ((v[a] < 0) !== (v[b] < 0)) { const t = v[a] / (v[a] - v[b]); sx += CORN[a][0] + (CORN[b][0] - CORN[a][0]) * t; sy += CORN[a][1] + (CORN[b][1] - CORN[a][1]) * t; sz += CORN[a][2] + (CORN[b][2] - CORN[a][2]) * t; m++; }
      const p = [lo[0] + (i + sx / m) * cell, lo[1] + (j + sy / m) * cell, lo[2] + (k + sz / m) * cell];
      const nrm = unit([f(p[0] + e, p[1], p[2]) - f(p[0] - e, p[1], p[2]), f(p[0], p[1] + e, p[2]) - f(p[0], p[1] - e, p[2]), f(p[0], p[1], p[2] + e) - f(p[0], p[1], p[2] - e)]);
      vert[at(i, j, k)] = push(g, p, nrm, col);
    }
    const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (flip) g.i.push(a, c, b, a, d, c); else g.i.push(a, b, c, a, c, d); };
    for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
      const s0 = val[at(i, j, k)] < 0;
      if (s0 !== (val[at(i + 1, j, k)] < 0)) quad(vert[at(i, j - 1, k - 1)], vert[at(i, j, k - 1)], vert[at(i, j, k)], vert[at(i, j - 1, k)], !s0);
      if (s0 !== (val[at(i, j + 1, k)] < 0)) quad(vert[at(i - 1, j, k - 1)], vert[at(i - 1, j, k)], vert[at(i, j, k)], vert[at(i, j, k - 1)], !s0);
      if (s0 !== (val[at(i, j, k + 1)] < 0)) quad(vert[at(i - 1, j - 1, k)], vert[at(i, j - 1, k)], vert[at(i, j, k)], vert[at(i - 1, j, k)], !s0);
    }
    return g;
  }

  /* ── shaders ── */
  const VS_MESH = `#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor; layout(location=2) in vec4 aCol; layout(location=3) in float aU;
uniform mat4 uVP; uniform vec3 uPivot, uOff; uniform float uScale, uInflate, uGlowPass, uLitA, uLitB;
out vec3 vPos, vNor; out vec4 vCol; out float vU;
void main(){ float grow = uGlowPass > .5 ? mix(-.0022, uInflate, aU < .5 ? uLitA : uLitB) : uInflate; // an unlit half is a thin ghost
  vec3 p = uPivot + (aPos + aNor * grow - uPivot) * uScale + uOff; vPos = p; vNor = aNor; vCol = aCol; vU = aU; gl_Position = uVP * vec4(p, 1.); }`;
  const FS_MESH = `#version 300 es
precision highp float;
in vec3 vPos, vNor; in vec4 vCol; in float vU;
uniform vec3 uEye, uLight; uniform vec4 uColor; uniform float uEmis, uFres, uRim;
out vec4 o;
void main(){
  vec3 n = normalize(vNor), v = normalize(uEye - vPos); if (!gl_FrontFacing) n = -n;
  float ndv = clamp(dot(n, v), 0., 1.), diff = clamp(dot(n, normalize(uLight)), 0., 1.);
  vec3 base = uColor.rgb * vCol.rgb;
  vec3 c = base * (.34 + .66 * diff) + base * (uEmis + vCol.a) + vec3(1.) * uRim * pow(1. - ndv, 3.);
  float a = uColor.a; if (uFres > 0.) a = clamp(uColor.a + (1. - uColor.a) * pow(1. - ndv, uFres) * .8, 0., 1.);
  o = vec4(c, a);
}`;
  const FS_TUBE = `#version 300 es
precision highp float;
in vec3 vPos, vNor; in vec4 vCol; in float vU;
uniform vec3 uEye, uA1, uA2, uB1, uB2; uniform float uTime, uFlow, uBi, uLevel, uPulses, uGlowPass, uLitA, uLitB, uStripes, uGhost, uGlow;
out vec4 o;
float train(float x){ float p = fract(x); return smoothstep(0., .1, p) * (1. - smoothstep(.1, .5, p)); }
void main(){
  vec3 n = normalize(vNor), v = normalize(uEye - vPos);
  float ndv = abs(dot(n, v)); bool first = vU < .5; // a tube is round whichever way its faces wind
  vec3 base = mix(first ? uA1 : uB1, first ? uA2 : uB2, step(.5, fract(vU * uStripes)));
  float lit = first ? uLitA : uLitB; base = mix(vec3(.5, .56, .82), base, lit);
  float pulse = 0.;
  if (uFlow != 0.) { pulse = train(vU * uPulses - uTime * uFlow); if (uBi > .5) pulse = max(pulse, train((1. - vU) * uPulses - uTime * abs(uFlow))); }
  pulse *= lit;
  if (uGlowPass < .5) { if (lit < .5) discard; o = vec4((base * (.42 + .58 * ndv) + base * pulse * 1.1 + vec3(1.) * pulse * .3) * uLevel, 1.); }
  else { float a = pow(ndv, 1.5) * (lit > .5 ? (.3 + .9 * pulse) * uGlow * uLevel : uGhost); o = vec4(base * a, a); }
}`;
  const VS_POINT = `#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aCol; layout(location=2) in float aSize;
uniform mat4 uVP; uniform float uPx; out vec4 vCol;
void main(){ gl_Position = uVP * vec4(aPos, 1.); gl_PointSize = clamp(aSize * uPx / gl_Position.w, 1., 96.); vCol = aCol; }`;
  const FS_POINT = `#version 300 es
precision highp float; in vec4 vCol; out vec4 o;
void main(){ float r = length(gl_PointCoord - .5) * 2.; float a = pow(max(0., 1. - r), 2.2) * vCol.a; o = vec4(vCol.rgb * a, a); }`;
  const VS_LINE = `#version 300 es
layout(location=0) in vec3 aPos; uniform mat4 uVP; uniform vec3 uPivot, uOff; uniform float uScale;
void main(){ gl_Position = uVP * vec4(uPivot + (aPos - uPivot) * uScale + uOff, 1.); }`;
  const FS_LINE = `#version 300 es
precision highp float; uniform vec4 uColor; out vec4 o; void main(){ o = uColor; }`;

  /* a stage on a canvas; null when the browser has no WebGL2 */
  function create(canvas, opts = {}) {
    const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'low-power' });
    if (!gl) return null;
    const compile = (vs, fs) => {
      const p = gl.createProgram();
      for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
        const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(sh));
        gl.attachShader(p, sh);
      }
      gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('program: ' + gl.getProgramInfoLog(p));
      const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
      for (let k = 0; k < n; k++) { const info = gl.getActiveUniform(p, k); u[info.name] = gl.getUniformLocation(p, info.name); }
      return { p, u };
    };
    const P = { mesh: compile(VS_MESH, FS_MESH), tube: compile(VS_MESH, FS_TUBE), point: compile(VS_POINT, FS_POINT), line: compile(VS_LINE, FS_LINE) };
    const items = [], buffers = [];
    const buffer = (data, target = gl.ARRAY_BUFFER, usage = gl.STATIC_DRAW) => { const b = gl.createBuffer(); gl.bindBuffer(target, b); gl.bufferData(target, data, usage); buffers.push(b); return b; };
    function upload(g) {
      const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      const bufs = [[g.p, 3], [g.n, 3], [g.c, 4], [g.u, 1]].map(([arr, size], loc) => { const b = buffer(new Float32Array(arr)); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); return b; });
      const ib = buffer(new Uint32Array(g.i), gl.ELEMENT_ARRAY_BUFFER); gl.bindVertexArray(null);
      return { vao, count: g.i.length, bufs, ib };
    }
    /* kind: 'solid' (default), 'clear' (see-through, drawn after the solids) or 'glass' (edges show, the middle does not) */
    function mesh(g, o = {}) {
      const it = Object.assign({ type: 'mesh', kind: 'solid', color: [1, 1, 1, 1], emis: 0, fres: 0, rim: .12, pivot: [0, 0, 0], off: [0, 0, 0], scale: 1, visible: true }, o, upload(g));
      it.recolor = (c) => { gl.bindBuffer(gl.ARRAY_BUFFER, it.bufs[2]); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(c), gl.DYNAMIC_DRAW); };
      items.push(it); return it;
    }
    /* a tube whose first half takes colours a1/a2 and second half b1/b2 (two colours make stripes); lit 0..1 per half */
    function tube(g, o = {}) {
      const it = Object.assign({ type: 'tube', a1: [1, 1, 1], a2: null, b1: [1, 1, 1], b2: null, litA: 1, litB: 1, flow: 0, bi: false, level: 1, pulses: 2.5, glow: true, ghost: .3, inflate: .006, core: 0,
        pivot: [0, 0, 0], off: [0, 0, 0], scale: 1, visible: true }, o, upload(g));
      items.push(it); return it;
    }
    function lines(pos, o = {}) {
      const vao = gl.createVertexArray(); gl.bindVertexArray(vao); buffer(new Float32Array(pos)); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);
      const it = Object.assign({ type: 'line', vao, count: pos.length / 3, color: [1, 1, 1, .6], pivot: [0, 0, 0], off: [0, 0, 0], scale: 1, visible: true }, o); items.push(it); return it;
    }
    /* up to `max` glowing points; set([[x, y, z, r, g, b, alpha, size], …]) replaces them */
    function points(max) {
      const vao = gl.createVertexArray(), data = new Float32Array(max * 8); gl.bindVertexArray(vao);
      const b = buffer(data, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 12);
      gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 32, 28); gl.bindVertexArray(null);
      const it = { type: 'point', vao, count: 0, visible: true, set(list) { const n = Math.min(max, list.length); for (let k = 0; k < n; k++) data.set(list[k], k * 8); it.count = n; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, data.subarray(0, n * 8)); } };
      items.push(it); return it;
    }

    /* ── camera: turn, tilt, distance and the point looked at ── */
    const cam = Object.assign({ theta: 0, phi: .08, dist: 2.6, target: [0, 1, 0], fov: 32 * Math.PI / 180 }, opts.camera || {});
    let W = 1, H = 1, ratio = 1, VP = perspective(cam.fov, 1, .05, 30), eye = [0, 1, 3];
    function matrices() {
      const cp = Math.cos(cam.phi); eye = [cam.target[0] + cam.dist * cp * Math.sin(cam.theta), cam.target[1] + cam.dist * Math.sin(cam.phi), cam.target[2] + cam.dist * cp * Math.cos(cam.theta)];
      VP = matmul(perspective(cam.fov, W / H, .05, 30), lookAt(eye, cam.target, [0, 1, 0]));
    }
    function resize() {
      const r = canvas.getBoundingClientRect(); W = Math.max(1, r.width); H = Math.max(1, r.height);
      ratio = Math.min(MAX_DPR, window.devicePixelRatio || 1, Math.sqrt(MAX_PIXELS / (W * H)));
      const w = Math.round(W * ratio), hh = Math.round(H * ratio);
      if (canvas.width !== w || canvas.height !== hh) { canvas.width = w; canvas.height = hh; }
      touch();
    }
    /* where a point lands on the canvas, in CSS pixels; z < 1 is in front of the far plane, w > 0 in front of the eye */
    function project(p) {
      const x = VP[0] * p[0] + VP[4] * p[1] + VP[8] * p[2] + VP[12], y = VP[1] * p[0] + VP[5] * p[1] + VP[9] * p[2] + VP[13], w = VP[3] * p[0] + VP[7] * p[1] + VP[11] * p[2] + VP[15];
      return { x: (x / w * .5 + .5) * W, y: (1 - (y / w * .5 + .5)) * H, w, visible: w > .05 };
    }

    let time = 0, frames = 0, bg = opts.background || [.027, .035, .09];
    function draw() {
      matrices(); frames++;
      gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(bg[0], bg[1], bg[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
      const common = (pr, it) => { gl.uniformMatrix4fv(pr.u.uVP, false, VP); if (pr.u.uEye) gl.uniform3fv(pr.u.uEye, eye); if (pr.u.uPivot) { gl.uniform3fv(pr.u.uPivot, it.pivot); gl.uniform3fv(pr.u.uOff, it.off); gl.uniform1f(pr.u.uScale, it.scale); } };
      const drawMesh = (it) => { const pr = P.mesh; common(pr, it); gl.uniform3fv(pr.u.uLight, [.35, .8, .9]); gl.uniform4fv(pr.u.uColor, it.color); gl.uniform1f(pr.u.uEmis, it.emis); gl.uniform1f(pr.u.uFres, it.fres); gl.uniform1f(pr.u.uRim, it.rim); gl.uniform1f(pr.u.uInflate, 0); gl.uniform1f(pr.u.uGlowPass, 0);
        gl.bindVertexArray(it.vao); gl.drawElements(gl.TRIANGLES, it.count, gl.UNSIGNED_INT, 0); };
      const drawTube = (it, glowPass) => { const pr = P.tube; common(pr, it); gl.uniform3fv(pr.u.uA1, it.a1); gl.uniform3fv(pr.u.uA2, it.a2 || it.a1); gl.uniform3fv(pr.u.uB1, it.b1); gl.uniform3fv(pr.u.uB2, it.b2 || it.b1);
        gl.uniform1f(pr.u.uTime, time); gl.uniform1f(pr.u.uFlow, it.flow); gl.uniform1f(pr.u.uBi, it.bi ? 1 : 0); gl.uniform1f(pr.u.uLevel, it.level); gl.uniform1f(pr.u.uPulses, it.pulses); gl.uniform1f(pr.u.uGlowPass, glowPass ? 1 : 0);
        gl.uniform1f(pr.u.uLitA, it.litA); gl.uniform1f(pr.u.uLitB, it.litB); gl.uniform1f(pr.u.uStripes, 26); gl.uniform1f(pr.u.uGhost, it.ghost); gl.uniform1f(pr.u.uGlow, it.glow ? 1 : 0); gl.uniform1f(pr.u.uInflate, glowPass ? it.inflate : it.core);
        gl.bindVertexArray(it.vao); gl.drawElements(gl.TRIANGLES, it.count, gl.UNSIGNED_INT, 0); };
      const live = items.filter(it => it.visible);
      // 1 solids, 2 tube cores
      gl.disable(gl.BLEND); gl.depthMask(true); gl.disable(gl.CULL_FACE);
      gl.useProgram(P.mesh.p); for (const it of live) if (it.type === 'mesh' && it.kind === 'solid') drawMesh(it);
      gl.useProgram(P.tube.p); for (const it of live) if (it.type === 'tube') drawTube(it, false);
      // 3 lines and see-through things over them, without hiding what comes later
      gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
      gl.useProgram(P.line.p); for (const it of live) if (it.type === 'line') { common(P.line, it); gl.uniform4fv(P.line.u.uColor, it.color); gl.bindVertexArray(it.vao); gl.drawArrays(gl.LINES, 0, it.count); }
      gl.useProgram(P.mesh.p); for (const it of live) if (it.type === 'mesh' && it.kind === 'clear') drawMesh(it);
      gl.enable(gl.CULL_FACE);
      for (const face of [gl.FRONT, gl.BACK]) { gl.cullFace(face); for (const it of live) if (it.type === 'mesh' && it.kind === 'glass') drawMesh(it); }
      gl.disable(gl.CULL_FACE);
      // 4 light: tube glow and points add to what is there
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.useProgram(P.tube.p); for (const it of live) if (it.type === 'tube' && (it.glow || it.litA < 1 || it.litB < 1)) drawTube(it, true);
      gl.useProgram(P.point.p); gl.uniformMatrix4fv(P.point.u.uVP, false, VP); gl.uniform1f(P.point.u.uPx, canvas.height / (2 * Math.tan(cam.fov / 2)));
      for (const it of live) if (it.type === 'point' && it.count) { gl.bindVertexArray(it.vao); gl.drawArrays(gl.POINTS, 0, it.count); }
      gl.bindVertexArray(null); gl.depthMask(true);
      if (stage.onFrame) stage.onFrame(time);
    }

    /* ── one loop, at most: frames only while something moves or was just touched ── */
    let rafId = 0, last = 0, lastInput = performance.now(), dirty = true, dead = false, clock = performance.now();
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const moving = () => stage.animate && !still && document.hasFocus() && performance.now() - lastInput < IDLE_MS;
    const awake = () => !dead && !document.hidden && canvas.isConnected && (dirty || moving());
    const schedule = () => { if (!rafId && awake()) rafId = requestAnimationFrame(frame); };
    function frame(t) {
      rafId = 0; if (!awake()) return;
      if (dirty || t - last >= 1000 / FPS - 1) {
        if (stage.animate && !still) time += Math.min(.1, (t - clock) / 1000) * stage.speed; clock = t; last = t; dirty = false;
        if (stage.onTick) stage.onTick(time);
        draw();
      }
      schedule();
    }
    function touch() { dirty = true; schedule(); }
    const wake = () => { lastInput = performance.now(); clock = performance.now(); schedule(); };
    const onVis = () => { clock = performance.now(); schedule(); };
    document.addEventListener('visibilitychange', onVis); addEventListener('focus', wake); addEventListener('resize', resize);

    /* ── pointer: drag turns, shift-drag (or two fingers) moves, pinch or ctrl-wheel zooms ── */
    const ptr = new Map(); let pinch = 0, moved = 0;
    const down = e => { ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* ignore */ } if (ptr.size === 2) { const [a, b] = [...ptr.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } wake(); };
    const move = e => {
      wake(); const prev = ptr.get(e.pointerId); if (!prev) { if (stage.onHover) stage.onHover(e); return; }
      const dx = e.clientX - prev[0], dy = e.clientY - prev[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy);
      if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / d); pinch = d; pan(dx / 2, dy / 2); }
      else if (e.shiftKey || e.buttons === 4 || e.buttons === 2) pan(dx, dy);
      else { cam.theta -= dx * .008; cam.phi = Math.max(-1.35, Math.min(1.35, cam.phi + dy * .006)); }
      touch();
    };
    const up = e => { const was = ptr.has(e.pointerId); ptr.delete(e.pointerId); pinch = 0; if (was && moved < 5 && stage.onPick) stage.onPick(e); };
    function pan(dx, dy) { const k = cam.dist * Math.tan(cam.fov / 2) * 2 / H, right = [Math.cos(cam.theta), 0, -Math.sin(cam.theta)]; cam.target = add(cam.target, add(mul(right, -dx * k), [0, dy * k, 0])); }
    function zoom(f) { cam.dist = Math.max(.35, Math.min(7, cam.dist * f)); touch(); }
    const wheel = e => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); wake(); zoom(Math.exp(e.deltaY * .0045)); };
    canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', wheel, { passive: false }); canvas.addEventListener('contextmenu', e => e.preventDefault());
    canvas.addEventListener('pointerleave', () => { if (stage.onHover) stage.onHover(null); });
    canvas.addEventListener('keydown', e => { const k = e.key; if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '=', '-'].includes(k)) return; e.preventDefault(); wake();
      if (k === 'ArrowLeft') cam.theta -= .12; else if (k === 'ArrowRight') cam.theta += .12; else if (k === 'ArrowUp') cam.phi = Math.min(1.35, cam.phi + .08); else if (k === 'ArrowDown') cam.phi = Math.max(-1.35, cam.phi - .08);
      else zoom(k === '-' ? 1.15 : .87); touch(); });
    // a context taken away by the browser (a graphics restart) stops the loop; the page says so and offers the flat chart
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); if (!dead && stage.onLost) stage.onLost(); });

    /* the share of the canvas that is not background, read straight after a draw (for tests) */
    function coverage() {
      draw(); const w = canvas.width, hh = canvas.height, px = new Uint8Array(w * hh * 4), b = bg.map(v => Math.round(v * 255)); let n = 0;
      gl.readPixels(0, 0, w, hh, gl.RGBA, gl.UNSIGNED_BYTE, px);
      for (let k = 0; k < px.length; k += 4) if (Math.abs(px[k] - b[0]) + Math.abs(px[k + 1] - b[1]) + Math.abs(px[k + 2] - b[2]) > 24) n++;
      return n / (w * hh);
    }
    function dispose() {
      if (dead) return; dead = true; if (rafId) cancelAnimationFrame(rafId); rafId = 0;
      document.removeEventListener('visibilitychange', onVis); removeEventListener('focus', wake); removeEventListener('resize', resize);
      for (const b of buffers) gl.deleteBuffer(b); for (const it of items) if (it.vao) gl.deleteVertexArray(it.vao);
      const lose = gl.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext();
    }
    const stage = { gl, cam, mesh, tube, lines, points, project, resize, touch, wake, zoom, dispose, coverage, animate: true, speed: 1, onFrame: null, onTick: null, onPick: null, onHover: null, onLost: null,
      running: () => rafId !== 0, frames: () => frames, size: () => [W, H, canvas.width, canvas.height], fps: FPS, idleMs: IDLE_MS, maxPixels: MAX_PIXELS, set background(c) { bg = c; touch(); } };
    resize(); return stage;
  }
  return { create, geo, addEllipsoid, addPrism, addTube, bezier, spline, surfaceNets, hex, add, sub, mul, dot, cross, len, unit, mix };
})();
