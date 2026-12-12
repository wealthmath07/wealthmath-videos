'use strict';
// BLOCKTOWN engine: original blocky-3D story videos rendered with raw WebGL2 (no libraries).
// Driven by wm/blocktown.py: init(spec) once, then frames(Ts) -> JPEG data URLs.

// ============================================================ math
const V = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u],
};
const M4 = {
  id() { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; },
  mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    }
    return o;
  },
  T(x, y, z) { const m = M4.id(); m[12] = x; m[13] = y; m[14] = z; return m; },
  S(x, y, z) { const m = M4.id(); m[0] = x; m[5] = y === undefined ? x : y; m[10] = z === undefined ? x : z; return m; },
  RX(a) { const c = Math.cos(a), s = Math.sin(a), m = M4.id(); m[5] = c; m[6] = s; m[9] = -s; m[10] = c; return m; },
  RY(a) { const c = Math.cos(a), s = Math.sin(a), m = M4.id(); m[0] = c; m[2] = -s; m[8] = s; m[10] = c; return m; },
  RZ(a) { const c = Math.cos(a), s = Math.sin(a), m = M4.id(); m[0] = c; m[1] = s; m[4] = -s; m[5] = c; return m; },
  persp(fov, asp, n, f) {
    const t = 1 / Math.tan(fov / 2), m = new Float32Array(16);
    m[0] = t / asp; m[5] = t; m[10] = (f + n) / (n - f); m[11] = -1; m[14] = 2 * f * n / (n - f); return m;
  },
  ortho(l, r, b, t, n, f) {
    const m = M4.id();
    m[0] = 2 / (r - l); m[5] = 2 / (t - b); m[10] = -2 / (f - n);
    m[12] = -(r + l) / (r - l); m[13] = -(t + b) / (t - b); m[14] = -(f + n) / (f - n); return m;
  },
  lookAt(e, c, up) {
    const z = V.norm(V.sub(e, c)), x = V.norm(V.cross(up, z)), y = V.cross(z, x), m = M4.id();
    m[0] = x[0]; m[4] = x[1]; m[8] = x[2];
    m[1] = y[0]; m[5] = y[1]; m[9] = y[2];
    m[2] = z[0]; m[6] = z[1]; m[10] = z[2];
    m[12] = -V.dot(x, e); m[13] = -V.dot(y, e); m[14] = -V.dot(z, e); return m;
  },
};
function ch(...ms) { let o = ms[0]; for (let i = 1; i < ms.length; i++) o = M4.mul(o, ms[i]); return o; }
function xf(m, p) { return [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]]; }
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ease = t => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const eback = t => { t = clamp(t); const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function hex(h) {
  if (Array.isArray(h)) return h;
  h = String(h).replace('#', '');
  return [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255];
}
const shade = (c, k) => hex(c).map(v => clamp(v * k));

// ============================================================ GL setup
let W = 720, H = 1280, gl, glc, out, octx;
let progMain, progDepth, progSky, shadowFB, shadowTex, SM = 2048;
const MESH = {};

function compile(vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
  }
  gl.bindAttribLocation(p, 0, 'p'); gl.bindAttribLocation(p, 1, 'n'); gl.bindAttribLocation(p, 2, 'uv');
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  p.u = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); p.u[a.name] = gl.getUniformLocation(p, a.name); }
  return p;
}

const VS = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec2 uv;
uniform mat4 uM, uVP, uLVP; uniform float uBill;
out vec3 vN; out vec3 vW; out vec4 vL; out vec2 vUV;
void main(){ vec4 w = uM*vec4(p,1.0); vW=w.xyz; vN=mat3(uM)*n; vL=uLVP*w; vUV=uv; gl_Position=uVP*w; }`;
const FS = `#version 300 es
precision highp float; precision highp sampler2DShadow;
in vec3 vN; in vec3 vW; in vec4 vL; in vec2 vUV;
uniform vec3 uColor, uSunDir, uSunCol, uSky, uGround, uFog, uCam; uniform float uEmit, uFogNear, uFogFar, uUseTex, uAlpha, uSpec;
uniform sampler2DShadow uShadow; uniform sampler2D uTex; uniform float uTexel;
out vec4 o;
void main(){
  vec4 base = vec4(uColor, uAlpha);
  if (uUseTex > 0.5) { vec4 tx = texture(uTex, vUV); base = vec4(tx.rgb, tx.a*uAlpha); if (base.a < 0.01) discard; }
  vec3 N = normalize(vN);
  vec3 col;
  if (uEmit > 0.5) { col = base.rgb; }
  else {
    vec3 pr = vL.xyz / vL.w * 0.5 + 0.5; float sh = 0.0;
    if (pr.x<0.0||pr.x>1.0||pr.y<0.0||pr.y>1.0||pr.z>1.0) sh = 1.0; else {
      for (int i=-1;i<=1;i++) for (int j=-1;j<=1;j++) sh += texture(uShadow, vec3(pr.xy+vec2(i,j)*uTexel, pr.z-0.0015));
      sh /= 9.0; }
    float d = max(dot(N, uSunDir), 0.0);
    vec3 hemi = mix(uGround, uSky, N.y*0.5+0.5);
    vec3 V = normalize(uCam - vW); vec3 Hh = normalize(V + uSunDir);
    float sp = pow(max(dot(N,Hh),0.0), 24.0) * uSpec * sh;
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.12;
    col = base.rgb * (hemi + uSunCol * d * mix(0.35, 1.0, sh)) + uSunCol*sp + rim*uSky;
  }
  float f = smoothstep(uFogNear, uFogFar, length(uCam - vW));
  col = mix(col, uFog, f);
  o = vec4(col, base.a);
}`;
const VSD = `#version 300 es
layout(location=0) in vec3 p; uniform mat4 uM, uLVP; void main(){ gl_Position = uLVP*uM*vec4(p,1.0); }`;
const FSD = `#version 300 es
precision mediump float; out vec4 o; void main(){ o = vec4(1.0); }`;
const VSS = `#version 300 es
layout(location=0) in vec3 p; out vec2 q; void main(){ q = p.xy*0.5+0.5; gl_Position = vec4(p.xy, 0.9999, 1.0); }`;
const FSS = `#version 300 es
precision highp float; in vec2 q; uniform vec3 uTop, uBot; uniform float uStars, uAsp; out vec4 o;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
void main(){ float y = q.y; vec3 c = mix(uBot, uTop, smoothstep(0.15, 1.0, y));
  if (uStars > 0.5) { vec2 g = floor(vec2(q.x*uAsp, q.y)*260.0); float s = step(0.9965, h(g)) * smoothstep(0.35, 0.8, y); c += vec3(s*0.9); }
  o = vec4(c, 1.0); }`;

function upload(pos, nrm, uv) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const put = (loc, arr, k) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arr), gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, k, gl.FLOAT, false, 0, 0); };
  put(0, pos, 3); put(1, nrm, 3); put(2, uv, 2);
  gl.bindVertexArray(null);
  return { vao, n: pos.length / 3 };
}
// convex mesh from polygons (flat shaded, outward normals relative to origin)
function polyMesh(polys) {
  const P = [], N = [], U = [];
  for (const poly of polys) {
    let n = V.norm(V.cross(V.sub(poly[1], poly[0]), V.sub(poly[2], poly[0])));
    let c = [0, 0, 0]; poly.forEach(p => { c = V.add(c, p); }); c = V.mul(c, 1 / poly.length);
    let pts = poly;
    if (V.dot(n, c) < 0) { n = V.mul(n, -1); pts = poly.slice().reverse(); }
    for (let i = 1; i < pts.length - 1; i++) for (const q of [pts[0], pts[i], pts[i + 1]]) { P.push(...q); N.push(...n); U.push(0, 0); }
  }
  return upload(P, N, U);
}
function buildMeshes() {
  const h = 0.5;
  const bx = [];
  for (const [ax, s] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) {
    const a = (ax + 1) % 3, b = (ax + 2) % 3, f = [];
    for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const p = [0, 0, 0]; p[ax] = s * h; p[a] = u * h; p[b] = v * h; f.push(p); }
    bx.push(f);
  }
  MESH.box = polyMesh(bx);
  MESH.prism = polyMesh([[[-h, -h, -h], [h, -h, -h], [h, h, 0], [-h, h, 0]], [[-h, -h, h], [h, -h, h], [h, h, 0], [-h, h, 0]],
    [[-h, -h, -h], [h, -h, -h], [h, -h, h], [-h, -h, h]], [[-h, -h, -h], [-h, -h, h], [-h, h, 0]], [[h, -h, -h], [h, -h, h], [h, h, 0]]]);
  const cyl = (n, top) => {
    const ps = [], tp = [], bt = [];
    for (let i = 0; i < n; i++) {
      const a0 = i / n * Math.PI * 2, a1 = (i + 1) / n * Math.PI * 2;
      const p = a => [Math.cos(a) * h, 0, Math.sin(a) * h];
      const A = p(a0), B = p(a1);
      if (top) ps.push([[A[0], -h, A[2]], [B[0], -h, B[2]], [B[0], h, B[2]], [A[0], h, A[2]]]);
      else ps.push([[A[0], -h, A[2]], [B[0], -h, B[2]], [0, h, 0]]);
      tp.push([A[0], h, A[2]]); bt.push([A[0], -h, A[2]]);
    }
    if (top) ps.push(tp);
    ps.push(bt);
    return polyMesh(ps);
  };
  MESH.cyl = cyl(18, true); MESH.cone = cyl(9, false); MESH.cone4 = cyl(4, false);
  // icosphere
  const t = (1 + Math.sqrt(5)) / 2;
  let vs = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(V.norm);
  let fs = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  const mkS = (lv) => {
    let V2 = vs.slice(), F = fs.slice();
    for (let l = 0; l < lv; l++) {
      const cache = {}, nf = [];
      const mid = (a, b) => { const k = a < b ? a + '_' + b : b + '_' + a; if (cache[k] === undefined) { cache[k] = V2.length; V2.push(V.norm(V.mul(V.add(V2[a], V2[b]), 0.5))); } return cache[k]; };
      for (const [a, b, c] of F) { const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a); nf.push([a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]); }
      F = nf;
    }
    return polyMesh(F.map(f => f.map(i => V.mul(V2[i], h))));
  };
  MESH.sphere = mkS(2); MESH.ball = mkS(1);
  MESH.quad = upload([-h, -h, 0, h, -h, 0, h, h, 0, -h, -h, 0, h, h, 0, -h, h, 0], [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], [0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0]);
  MESH.tri = upload([-1, -1, 0, 3, -1, 0, -1, 3, 0], [0, 0, 1, 0, 0, 1, 0, 0, 1], [0, 0, 0, 0, 0, 0]);
}

// ============================================================ textures
const TEX = {};
function makeTex(cv) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
const FONT = 'Montserrat, "Archivo Black", "DejaVu Sans", sans-serif';
function textTex(text, o = {}) {
  const key = 'txt|' + text + '|' + JSON.stringify(o);
  if (TEX[key]) return TEX[key];
  const fs = 140, cv = document.createElement('canvas'), c = cv.getContext('2d');
  c.font = `900 ${fs}px ${FONT}`;
  const w = Math.ceil(c.measureText(text).width) + (o.board ? 120 : 70), hh = fs + (o.board ? 90 : 70);
  cv.width = w; cv.height = hh;
  c.font = `900 ${fs}px ${FONT}`; c.textAlign = 'center'; c.textBaseline = 'middle';
  if (o.board) {
    c.fillStyle = o.bg || '#ffffff'; rr(c, 6, 6, w - 12, hh - 12, 30); c.fill();
    c.lineWidth = 12; c.strokeStyle = o.edge || '#2b2b2b'; c.stroke();
    c.fillStyle = o.color || '#1d1d1d'; c.fillText(text, w / 2, hh / 2 + 6);
  } else {
    c.lineJoin = 'round'; c.lineWidth = 26; c.strokeStyle = o.edge || '#151515'; c.strokeText(text, w / 2, hh / 2 + 6);
    c.fillStyle = o.color || '#ffd84a'; c.fillText(text, w / 2, hh / 2 + 6);
  }
  return (TEX[key] = { t: makeTex(cv), asp: w / hh });
}
function rr(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

// cartoon faces (transparent decal on the head's front)
function faceTex(expr) {
  const key = 'face|' + expr;
  if (TEX[key]) return TEX[key];
  const S = 256, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const c = cv.getContext('2d'); c.lineCap = 'round'; c.lineJoin = 'round';
  const ink = '#2a1d17', ex = [84, 172], ey = 118;
  const eye = (x, y, w = 24, h = 36) => {
    c.fillStyle = ink; c.beginPath(); c.ellipse(x, y, w / 2, h / 2, 0, 0, 7); c.fill();
    c.fillStyle = '#fff'; c.beginPath(); c.arc(x + w * 0.16, y - h * 0.2, w * 0.2, 0, 7); c.fill();
  };
  const brow = (x, y, ang, len = 44) => { c.strokeStyle = ink; c.lineWidth = 11; c.beginPath(); c.moveTo(x - Math.cos(ang) * len / 2, y - Math.sin(ang) * len / 2); c.lineTo(x + Math.cos(ang) * len / 2, y + Math.sin(ang) * len / 2); c.stroke(); };
  const blush = () => { c.fillStyle = 'rgba(255,110,110,0.35)'; c.beginPath(); c.ellipse(52, 168, 22, 13, 0, 0, 7); c.ellipse(204, 168, 22, 13, 0, 0, 7); c.fill(); };
  const e = expr;
  if (e === 'blink' || e === 'sleep') { c.strokeStyle = ink; c.lineWidth = 9; for (const x of ex) { c.beginPath(); c.arc(x, ey - 6, 16, 0.2 * Math.PI, 0.8 * Math.PI); c.stroke(); } }
  else if (e === 'happy' || e === 'laugh') { c.strokeStyle = ink; c.lineWidth = 11; for (const x of ex) { c.beginPath(); c.arc(x, ey + 10, 18, 1.15 * Math.PI, 1.85 * Math.PI); c.stroke(); } }
  else if (e === 'money') { c.font = '900 70px ' + FONT; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineWidth = 10; c.strokeStyle = ink; for (const x of ex) { c.strokeText('$', x, ey); c.fillStyle = '#3DDC84'; c.fillText('$', x, ey); } }
  else if (e === 'cool') { c.fillStyle = '#111'; rr(c, 40, 92, 84, 50, 14); c.fill(); rr(c, 132, 92, 84, 50, 14); c.fill(); c.fillRect(110, 100, 36, 10); c.fillStyle = 'rgba(255,255,255,0.35)'; c.fillRect(56, 102, 22, 8); c.fillRect(148, 102, 22, 8); }
  else if (e === 'shocked') { for (const x of ex) eye(x, ey, 30, 42); }
  else if (e === 'smug' || e === 'bored') { for (const x of ex) { eye(x, ey + 4, 24, 30); c.fillStyle = '#00000000'; } c.strokeStyle = ink; c.lineWidth = 10; for (const x of ex) { c.beginPath(); c.moveTo(x - 18, ey - 6); c.lineTo(x + 18, ey - 6); c.stroke(); } }
  else eye(ex[0], ey), eye(ex[1], ey);
  // brows
  if (e === 'angry') { brow(ex[0], 78, 0.45); brow(ex[1], 78, -0.45); }
  else if (e === 'sad' || e === 'cry' || e === 'worried') { brow(ex[0], 76, -0.35); brow(ex[1], 76, 0.35); }
  else if (e === 'shocked') { brow(ex[0], 62, -0.15); brow(ex[1], 62, 0.15); }
  else if (e === 'smug') { brow(ex[0], 82, 0.12); brow(ex[1], 72, -0.25); }
  else if (e !== 'cool' && e !== 'money') { brow(ex[0], 76, -0.08, 38); brow(ex[1], 76, 0.08, 38); }
  // mouth
  c.strokeStyle = ink; c.fillStyle = ink; c.lineWidth = 10;
  const my = 192;
  if (e === 'happy' || e === 'laugh' || e === 'money' || e === 'excited') {
    c.beginPath(); c.moveTo(92, my - 12); c.quadraticCurveTo(128, my + 48, 164, my - 12); c.closePath(); c.fill();
    c.fillStyle = '#e8606a'; c.beginPath(); c.ellipse(128, my + 14, 18, 9, 0, 0, 7); c.fill();
    blush();
  } else if (e === 'smile' || e === 'neutral_happy') { c.beginPath(); c.moveTo(100, my - 6); c.quadraticCurveTo(128, my + 22, 156, my - 6); c.stroke(); blush(); }
  else if (e === 'cool') { c.beginPath(); c.moveTo(104, my - 2); c.quadraticCurveTo(136, my + 16, 162, my - 10); c.stroke(); }
  else if (e === 'smug') { c.beginPath(); c.moveTo(104, my + 4); c.quadraticCurveTo(140, my + 10, 162, my - 12); c.stroke(); }
  else if (e === 'sad' || e === 'cry' || e === 'worried') { c.beginPath(); c.moveTo(100, my + 12); c.quadraticCurveTo(128, my - 16, 156, my + 12); c.stroke(); }
  else if (e === 'shocked') { c.beginPath(); c.ellipse(128, my + 4, 18, 24, 0, 0, 7); c.fill(); }
  else if (e === 'angry') { c.beginPath(); c.moveTo(102, my + 6); c.quadraticCurveTo(128, my - 6, 154, my + 6); c.stroke(); }
  else if (e === 'talk') { c.beginPath(); c.ellipse(128, my, 20, 13, 0, 0, 7); c.fill(); }
  else { c.beginPath(); c.moveTo(108, my); c.lineTo(148, my); c.stroke(); }
  if (e === 'cry') { c.fillStyle = 'rgba(90,170,255,0.85)'; for (const x of ex) { c.beginPath(); c.ellipse(x, ey + 44, 9, 18, 0, 0, 7); c.fill(); } }
  return (TEX[key] = { t: makeTex(cv), asp: 1 });
}
function stripeTex(a, b) {
  const key = 'stripe|' + a + b; if (TEX[key]) return TEX[key];
  const cv = document.createElement('canvas'); cv.width = cv.height = 64; const c = cv.getContext('2d');
  for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? b : a; c.fillRect(i * 8, 0, 8, 64); }
  return (TEX[key] = { t: makeTex(cv), asp: 1 });
}

// ============================================================ draw list helpers
let L = [];          // opaque items
let LT = [];         // transparent / textured overlays
function put(mesh, M, color, o = {}) { L.push({ mesh: MESH[mesh], M, c: hex(color), e: o.emit ? 1 : 0, spec: o.spec || 0, shadow: o.shadow !== false }); }
function box(M, color, o) { put('box', M, color, o); }
function at(x, y, z, sx, sy, sz, ry = 0) { return ch(M4.T(x, y, z), M4.RY(ry), M4.S(sx, sy, sz)); }
function decal(tex, M, o = {}) { LT.push({ mesh: MESH.quad, M, tex: tex.t, a: o.alpha === undefined ? 1 : o.alpha, e: o.emit ? 1 : 0, d: o.d || 0 }); }

// ============================================================ characters
const SKINS = ['#f6d2ae', '#eab88e', '#d39a6a', '#a8704a', '#7a4e33', '#58371f'];
const HAIRC = ['#2b1b12', '#4a2e1c', '#7a4a24', '#d2581f', '#e0b050', '#1c1c1c', '#8a8a8a'];
const SHIRTS = ['#e74c3c', '#3498db', '#2ecc71', '#f1c40f', '#9b59b6', '#e67e22', '#1abc9c', '#ecf0f1', '#34495e', '#ff7eb6'];
const HAIRS = ['short', 'spiky', 'curly', 'long', 'cap', 'bun', 'flat', 'bald'];
function randLook(r) {
  const p = a => a[Math.floor(r() * a.length)];
  return { skin: p(SKINS), hair: p(HAIRS), hair_color: p(HAIRC), shirt: p(SHIRTS), pants: p(['#2f4b8a', '#3a3a3a', '#6b4f2a', '#22303f', '#7b8a99']), shoes: p(['#f2f2f2', '#222', '#c0392b']), beard: r() < 0.12 };
}
function lookOf(name) {
  const c = SPEC.cast || {};
  if (c[name]) return Object.assign(randLook(rng(hashStr(name))), c[name]);
  return randLook(rng(hashStr(name)));
}
function hashStr(s) { let h = 2166136261; for (const ch_ of String(s)) { h ^= ch_.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }

function pose(action, k, seed) {
  const P = { legA: 0, legB: 0, armA: 0, armB: 0, azA: -0.06, azB: 0.06, bob: 0, hx: 0, hy: 0, lean: 0, jump: 0, lie: 0, move: 0 };
  const s = Math.sin, br = s(k * 2.2 + seed) * 0.5 + 0.5;
  P.bob = br * 0.025; P.azA -= br * 0.03; P.azB += br * 0.03; P.hy = s(k * 0.7 + seed) * 0.08;
  switch (action) {
    case 'walk': { const w = s(k * 7.5); P.legA = w * 0.65; P.legB = -w * 0.65; P.armA = -w * 0.55; P.armB = w * 0.55; P.bob = Math.abs(Math.cos(k * 7.5)) * 0.09; P.move = 1.35; P.hy = 0; break; }
    case 'run': { const w = s(k * 12); P.legA = w * 1.0; P.legB = -w * 1.0; P.armA = -w * 1.0; P.armB = w * 1.0; P.bob = Math.abs(Math.cos(k * 12)) * 0.16; P.lean = 0.18; P.move = 3.6; P.hy = 0; break; }
    case 'wave': P.armB = -Math.PI * 0.92; P.azB = 0.25 + s(k * 9) * 0.38; break;
    case 'cheer': P.armA = P.armB = -Math.PI * 0.9; P.azA = -0.35 - s(k * 12) * 0.1; P.azB = 0.35 + s(k * 12) * 0.1; P.jump = Math.abs(s(k * 6.5)) * 0.55; break;
    case 'jump': P.jump = Math.abs(s(k * 5.5)) * 0.9; P.armA = P.armB = -0.5; P.azA = -0.5; P.azB = 0.5; break;
    case 'sad': P.hx = 0.42; P.armA = P.armB = 0.05; P.azA = -0.02; P.azB = 0.02; P.bob = -0.04; P.hy = 0; P.lean = 0.08; break;
    case 'cry': P.hx = 0.25; P.armA = P.armB = -2.4; P.azA = 0.35; P.azB = -0.35; P.bob = s(k * 14) * 0.02; break;
    case 'point': P.armB = -Math.PI / 2; P.azB = 0.1; break;
    case 'think': P.armB = -2.5; P.azB = -0.55; P.armA = -0.6; P.azA = 0.4; P.hy = 0.25; P.hx = -0.1; break;
    case 'shrug': { const u = 0.5 + 0.5 * s(k * 3); P.armA = P.armB = -0.5; P.azA = -0.75; P.azB = 0.75; P.bob = u * 0.05; P.hx = -0.05; P.hy = 0.15; break; }
    case 'hold': P.armA = P.armB = -1.15; P.azA = 0.18; P.azB = -0.18; break;
    case 'phone': P.armB = -2.1; P.azB = -0.3; P.hx = 0.25; break;
    case 'angry': P.armA = P.armB = 0.15; P.azA = -0.35; P.azB = 0.35; P.bob = s(k * 18) * 0.02; P.lean = 0.06; break;
    case 'dance': { const w = s(k * 7); P.armA = -1.6 + w * 0.8; P.armB = -1.6 - w * 0.8; P.azA = -0.4; P.azB = 0.4; P.hy = w * 0.25; P.bob = Math.abs(w) * 0.12; P.legA = w * 0.3; P.legB = -w * 0.3; break; }
    case 'shocked': P.armA = P.armB = -0.5; P.azA = -0.9; P.azB = 0.9; P.lean = -0.1; P.jump = Math.max(0, s(k * 9)) * 0.08 * Math.exp(-k); break;
    case 'sleep': P.lie = 1; P.hy = 0; break;
    case 'fall': P.lie = 2; P.azA = -1.2; P.azB = 1.2; P.hy = 0; break;
    case 'sit': P.legA = P.legB = -Math.PI / 2; P.armA = P.armB = -0.6; break;
    case 'type': P.armA = P.armB = -1.3 + s(k * 20) * 0.08; P.azA = 0.15; P.azB = -0.15; P.hx = 0.12; break;
  }
  return P;
}

function character(look, st, k) {
  const P = pose(st.action, k, st.seed || 0);
  const skin = look.skin, shirt = look.shirt, pants = look.pants || '#2f4b8a';
  const s = st.s || 1;
  let root;
  if (P.lie === 1) root = ch(M4.T(st.x, st.y || 0, st.z), M4.RY(st.ry || 0), M4.S(s), M4.T(0, 0.35, 1.3), M4.RX(-Math.PI / 2), M4.T(0, -1.3, 0));
  else if (P.lie === 2) root = ch(M4.T(st.x, st.y || 0, st.z), M4.RY(st.ry || 0), M4.S(s), M4.T(0, 0.27, 0.9), M4.RX(-Math.PI / 2), M4.T(0, -0.9, 0));
  else if (st.action === 'sit') root = ch(M4.T(st.x, (st.y || 0) - 0.45, st.z), M4.RY(st.ry || 0), M4.S(s));
  else root = ch(M4.T(st.x, (st.y || 0) + P.bob + P.jump, st.z), M4.RY(st.ry || 0), M4.S(s), M4.RX(P.lean));
  // legs
  for (const [sx, a] of [[-0.26, P.legA], [0.26, P.legB]]) {
    const L0 = ch(root, M4.T(sx, 0.92, 0), M4.RX(a));
    box(ch(L0, M4.T(0, -0.42, 0), M4.S(0.47, 0.84, 0.47)), pants);
    box(ch(L0, M4.T(0, -0.86, 0.05), M4.S(0.5, 0.14, 0.58)), look.shoes || '#f2f2f2');
  }
  // torso
  const torso = ch(root, M4.T(0, 1.4, 0));
  if (look.suit) {
    box(ch(torso, M4.S(1.02, 0.98, 0.52)), look.suit);
    box(ch(torso, M4.T(0, 0.18, 0.262), M4.S(0.3, 0.6, 0.02)), '#f4f4f4');
    box(ch(torso, M4.T(0, 0.08, 0.275), M4.S(0.12, 0.62, 0.02)), look.tie || '#c0392b');
  } else {
    box(ch(torso, M4.S(1.02, 0.98, 0.52)), shirt);
    if (look.stripes) for (const y of [-0.28, 0.0, 0.28]) box(ch(torso, M4.T(0, y, 0), M4.S(1.04, 0.12, 0.54)), look.stripes);
    if (look.logo) decal(textTex(look.logo, { color: look.logo_color || '#ffffff', edge: '#00000055' }), ch(torso, M4.T(0, 0.1, 0.262), M4.S(0.42, 0.42 / textTex(look.logo, { color: look.logo_color || '#ffffff', edge: '#00000055' }).asp, 1)));
  }
  if (look.chain) box(ch(torso, M4.T(0, 0.3, 0.27), M4.RZ(0), M4.S(0.5, 0.06, 0.03)), '#f5c542', { spec: 1 });
  // arms
  const sleeve = look.suit || shirt;
  const arms = {};
  for (const [nm, sx, ax, az] of [['A', -0.74, P.armA, P.azA], ['B', 0.74, P.armB, P.azB]]) {
    const A0 = ch(torso, M4.T(sx, 0.4, 0), M4.RZ(az), M4.RX(ax));
    box(ch(A0, M4.T(0, -0.25, 0), M4.S(0.44, 0.52, 0.44)), sleeve);
    box(ch(A0, M4.T(0, -0.68, 0), M4.S(0.42, 0.36, 0.42)), skin);
    arms[nm] = A0;
  }
  // head
  const head = ch(torso, M4.T(0, 0.5, 0), M4.RY(P.hy + (st.turn || 0)), M4.RX(P.hx), M4.T(0, 0.5, 0));
  box(ch(head, M4.S(1.0, 0.96, 0.96)), skin);
  let fx = st.face || 'neutral';
  if (fx !== 'sleep' && fx !== 'happy' && fx !== 'cool') { const bl = (k + (st.seed || 0) * 0.37) % 3.4; if (bl > 3.25) fx = 'blink'; }
  if (st.talk && fx === 'neutral') fx = Math.sin(k * 16) > 0 ? 'talk' : 'neutral';
  decal(faceTex(fx), ch(head, M4.T(0, -0.02, 0.485), M4.S(0.92, 0.92, 1)));
  hair(head, look);
  if (look.beard) {
    const bc = look.beard_color || look.hair_color;
    box(ch(head, M4.T(0, -0.33, 0.12), M4.S(1.04, 0.36, 0.8)), bc);
    box(ch(head, M4.T(0, -0.1, 0.47), M4.S(0.46, 0.1, 0.06)), bc);
  }
  if (look.glasses) { box(ch(head, M4.T(0, 0.12, 0.5), M4.S(0.86, 0.06, 0.03)), '#151515'); }
  // held item
  if (st.hold) holdItem(st.hold, ch(torso, M4.T(0, -0.2, 0.62)), arms.B, k);
  return { root, head, torso, top: xf(root, [0, 3.0, 0]) };
}
function hair(head, look) {
  const c = look.hair_color || '#4a2e1c', st = look.hair || 'short', r = rng(hashStr(c + st));
  const b = (x, y, z, sx, sy, sz) => box(ch(head, M4.T(x, y, z), M4.S(sx, sy, sz)), c);
  switch (st) {
    case 'bald': break;
    case 'short': b(0, 0.47, -0.04, 1.06, 0.2, 1.04); b(0, 0.18, -0.42, 1.06, 0.6, 0.22); b(-0.5, 0.26, -0.1, 0.08, 0.42, 0.8); b(0.5, 0.26, -0.1, 0.08, 0.42, 0.8); b(0, 0.4, 0.44, 1.06, 0.12, 0.14); break;
    case 'flat': b(0, 0.5, 0, 1.08, 0.28, 1.08); b(0, 0.15, -0.44, 1.08, 0.7, 0.2); break;
    case 'spiky':
      b(0, 0.47, -0.02, 1.06, 0.2, 1.04); b(0, 0.18, -0.42, 1.06, 0.6, 0.22);
      for (let i = 0; i < 9; i++) { const x = (i % 3 - 1) * 0.32, z = (Math.floor(i / 3) - 1) * 0.3; put('cone4', ch(head, M4.T(x, 0.72, z), M4.RX(0.35 + r() * 0.3), M4.RZ((r() - 0.5) * 0.6), M4.S(0.32, 0.45 + r() * 0.2, 0.32)), c); }
      break;
    case 'curly':
      for (let i = 0; i < 20; i++) { const a = r() * Math.PI * 2, rr_ = 0.42 + r() * 0.12; put('ball', ch(head, M4.T(Math.cos(a) * rr_, 0.45 + r() * 0.2, Math.sin(a) * rr_ - 0.08), M4.S(0.36 + r() * 0.12)), c); }
      b(0, 0.5, -0.05, 1.0, 0.3, 0.95); b(0, 0.1, -0.42, 1.1, 0.7, 0.26); break;
    case 'long': b(0, 0.47, -0.02, 1.06, 0.2, 1.04); b(0, -0.12, -0.44, 1.08, 1.2, 0.24); b(-0.52, 0.02, -0.12, 0.1, 0.9, 0.72); b(0.52, 0.02, -0.12, 0.1, 0.9, 0.72); b(0, 0.4, 0.44, 1.06, 0.14, 0.14); break;
    case 'bun': b(0, 0.47, -0.02, 1.06, 0.2, 1.04); b(0, 0.18, -0.42, 1.06, 0.6, 0.22); put('ball', ch(head, M4.T(0, 0.72, -0.2), M4.S(0.5)), c); break;
    case 'cap': { const cc = look.cap_color || '#c0392b'; box(ch(head, M4.T(0, 0.52, -0.02), M4.S(1.08, 0.24, 1.08)), cc); box(ch(head, M4.T(0, 0.43, 0.68), M4.S(0.9, 0.07, 0.5)), cc); b(0, 0.18, -0.44, 1.04, 0.5, 0.18); break; }
    case 'beanie': { const cc = look.cap_color || '#2c3e50'; box(ch(head, M4.T(0, 0.52, -0.02), M4.S(1.1, 0.36, 1.1)), cc); box(ch(head, M4.T(0, 0.34, 0), M4.S(1.14, 0.12, 1.14)), shade(cc, 0.8)); break; }
    case 'crown': b(0, 0.47, -0.02, 1.06, 0.2, 1.04); for (let i = 0; i < 5; i++) box(ch(head, M4.T(-0.4 + i * 0.2, 0.75, 0.42), M4.S(0.14, 0.3, 0.06)), '#f5c542', { spec: 1 }); box(ch(head, M4.T(0, 0.6, 0), M4.S(1.08, 0.14, 1.08)), '#f5c542', { spec: 1 }); break;
    case 'tophat': box(ch(head, M4.T(0, 0.5, 0), M4.S(1.3, 0.08, 1.3)), '#151515'); box(ch(head, M4.T(0, 0.85, 0), M4.S(0.85, 0.7, 0.85)), '#151515'); box(ch(head, M4.T(0, 0.62, 0), M4.S(0.87, 0.12, 0.87)), '#c0392b'); break;
  }
}
function cashStack(M, n = 1) {
  for (let i = 0; i < n; i++) {
    const m = ch(M, M4.T(0, i * 0.2, 0));
    box(ch(m, M4.S(0.8, 0.18, 0.4)), '#4caf50');
    box(ch(m, M4.S(0.18, 0.19, 0.41)), '#e8f5e9');
  }
}
function holdItem(kind, M, hand, k) {
  switch (kind) {
    case 'cash': cashStack(ch(M, M4.T(0, -0.05, 0)), 3); break;
    case 'bigcash': cashStack(ch(M, M4.T(0, -0.1, 0), M4.S(1.3)), 6); break;
    case 'phone': { const m = ch(hand, M4.T(0, -0.9, 0.12), M4.RX(Math.PI / 2 - 0.3)); box(ch(m, M4.S(0.36, 0.62, 0.06)), '#222'); box(ch(m, M4.T(0, 0, 0.035), M4.S(0.3, 0.52, 0.01)), '#7fd3ff', { emit: 1 }); break; }
    case 'card': box(ch(M, M4.T(0.25, 0.15, 0.05), M4.RX(-0.2), M4.S(0.7, 0.44, 0.04)), '#d4af37', { spec: 1 }); box(ch(M, M4.T(0.25, 0.22, 0.08), M4.RX(-0.2), M4.S(0.7, 0.08, 0.01)), '#222'); break;
    case 'bag': bag(ch(M, M4.T(0, 0.0, 0.1), M4.S(0.9))); break;
    case 'coffee': box(ch(hand, M4.T(0, -0.95, 0.1), M4.S(0.3, 0.4, 0.3)), '#f2f2f2'); box(ch(hand, M4.T(0, -0.95, 0.1), M4.S(0.31, 0.15, 0.31)), '#8d5a3b'); break;
    case 'gift': box(ch(M, M4.S(0.8, 0.6, 0.6)), '#e74c3c'); box(ch(M, M4.S(0.16, 0.62, 0.62)), '#f1c40f'); break;
    case 'trophy': { const m = ch(M, M4.T(0, 0.25, 0)); put('cyl', ch(m, M4.S(0.5, 0.5, 0.5)), '#f5c542', { spec: 1 }); box(ch(m, M4.T(0, -0.4, 0), M4.S(0.4, 0.2, 0.4)), '#8d5a3b'); break; }
    case 'book': box(ch(M, M4.T(0, 0.1, 0), M4.RX(-0.4), M4.S(0.7, 0.9, 0.12)), '#2980b9'); break;
  }
}
function bag(M) {
  put('sphere', ch(M, M4.S(1.0, 0.95, 0.9)), '#c9a86a');
  put('cone', ch(M, M4.T(0, 0.55, 0), M4.S(0.45, 0.35, 0.45)), '#b8945a');
  box(ch(M, M4.T(0, 0.45, 0), M4.S(0.5, 0.08, 0.5)), '#6b4f2a');
  decal(textTex('$', { color: '#2e7d32', edge: '#1b3d1b' }), ch(M, M4.T(0, -0.02, 0.47), M4.S(0.45, 0.45 * 0.83, 1)));
}

// ============================================================ environment pieces
const PAL = {
  grass: '#6cc24a', grass2: '#5aae3c', road: '#5d6670', walk: '#d9dde2', curb: '#b9bec4', dash: '#f4d03f',
  houses: ['#7fb3d5', '#f5b7b1', '#f9e79f', '#a9dfbf', '#d7bde2', '#fad7a0', '#aed6f1', '#f0f3f4', '#d5dbdb'],
  roofs: ['#8e3b2f', '#5d6d7e', '#784212', '#2e4053', '#a04000', '#6e2c00'],
};
function house(x, z, ry, r, o = {}) {
  const p = a => a[Math.floor(r() * a.length)];
  const wc = o.color || p(PAL.houses), rc = o.roof || p(PAL.roofs), w = o.w || 7 + r() * 2, d = o.d || 6, h = o.h || 4.2 + r() * 1.2;
  const B = ch(M4.T(x, 0, z), M4.RY(ry));
  const two = o.two !== undefined ? o.two : r() < 0.45;
  const hh = two ? h * 1.45 : h;
  box(ch(B, M4.T(0, hh / 2, 0), M4.S(w, hh, d)), wc);
  put('prism', ch(B, M4.T(0, hh + 1.2, 0), M4.S(w + 0.7, 2.4, d + 0.9)), rc);
  box(ch(B, M4.T(0, 0.15, 0), M4.S(w + 0.2, 0.3, d + 0.2)), shade(wc, 0.75));
  // door + windows on the +z face
  box(ch(B, M4.T(-w * 0.18, 1.1, d / 2 + 0.02), M4.S(1.1, 2.2, 0.1)), o.door || p(['#7b4a2a', '#c0392b', '#2e86c1', '#1e8449', '#f4f6f6']));
  box(ch(B, M4.T(-w * 0.18 + 0.35, 1.1, d / 2 + 0.08), M4.S(0.12, 0.12, 0.06)), '#f5c542');
  const win = (wx, wy) => {
    box(ch(B, M4.T(wx, wy, d / 2 + 0.03), M4.S(1.5, 1.3, 0.1)), '#ffffff');
    box(ch(B, M4.T(wx, wy, d / 2 + 0.07), M4.S(1.22, 1.02, 0.06)), NIGHT ? '#ffd889' : '#a9d4f5', { emit: NIGHT ? 1 : 0, spec: NIGHT ? 0 : 0.8 });
    box(ch(B, M4.T(wx, wy, d / 2 + 0.1), M4.S(0.07, 1.02, 0.04)), '#ffffff');
  };
  win(w * 0.22, 1.5);
  if (two) { win(-w * 0.2, h * 1.08); win(w * 0.22, h * 1.08); }
  if (r() < 0.4) box(ch(B, M4.T(w * 0.25, hh + 2.0, -0.8), M4.S(0.7, 1.6, 0.7)), '#8e8e8e');
  if (o.porch) { box(ch(B, M4.T(0, 2.6, d / 2 + 1.1), M4.S(w, 0.2, 2.2)), shade(wc, 0.85)); for (const px of [-w / 2 + 0.3, w / 2 - 0.3]) box(ch(B, M4.T(px, 1.3, d / 2 + 2.0), M4.S(0.25, 2.6, 0.25)), '#ffffff'); }
}
function tree(x, z, r, s = 1) {
  s *= 0.85 + r() * 0.4;
  box(at(x, 1.0 * s, z, 0.45 * s, 2.0 * s, 0.45 * s), '#7a5230');
  const g = r() < 0.5 ? PAL.grass : '#4f9d3a';
  put('sphere', ch(M4.T(x, 2.9 * s, z), M4.S(2.6 * s, 2.4 * s, 2.6 * s)), g);
  put('sphere', ch(M4.T(x + 0.6 * s, 3.6 * s, z - 0.3 * s), M4.S(1.7 * s)), shade(g, 1.08));
}
function pine(x, z, r, s = 1) {
  s *= 0.8 + r() * 0.5;
  box(at(x, 0.6 * s, z, 0.35 * s, 1.2 * s, 0.35 * s), '#6b4423');
  put('cone', ch(M4.T(x, 2.2 * s, z), M4.S(2.2 * s, 2.4 * s, 2.2 * s)), '#2e8b57');
  put('cone', ch(M4.T(x, 3.4 * s, z), M4.S(1.6 * s, 2.0 * s, 1.6 * s)), '#33a065');
}
function lamp(x, z, ry = 0) {
  box(at(x, 2.3, z, 0.16, 4.6, 0.16), '#3d4a52');
  const M = ch(M4.T(x, 4.6, z), M4.RY(ry));
  box(ch(M, M4.T(0.5, 0, 0), M4.S(1.0, 0.1, 0.1)), '#3d4a52');
  box(ch(M, M4.T(0.95, -0.15, 0), M4.S(0.5, 0.25, 0.4)), NIGHT ? '#fff1b8' : '#e8e8e8', { emit: NIGHT ? 1 : 0 });
  if (NIGHT) decal(glowTex(), ch(M4.T(x + Math.cos(ry) * 0.95, 4.3, z - Math.sin(ry) * 0.95), billboard(), M4.S(2.6, 2.6, 1)), { emit: 1, alpha: 0.55 });
}
let _glow = null;
function glowTex() {
  if (_glow) return _glow;
  const cv = document.createElement('canvas'); cv.width = cv.height = 128; const c = cv.getContext('2d');
  const g = c.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,236,170,0.9)'); g.addColorStop(1, 'rgba(255,236,170,0)');
  c.fillStyle = g; c.fillRect(0, 0, 128, 128); return (_glow = { t: makeTex(cv), asp: 1 });
}
function cloud(x, y, z, r, s = 1) {
  for (let i = 0; i < 5; i++) put('sphere', ch(M4.T(x + (i - 2) * 1.7 * s, y + (r() - 0.3) * 1.0 * s, z + (r() - 0.5) * 1.5 * s), M4.S((2.4 + r() * 1.8) * s, (1.8 + r() * 1.2) * s, (2.2 + r()) * s)), NIGHT ? '#6f6290' : '#ffffff', { emit: 0, shadow: false });
}
function mountains(z, r, n = 9, span = 260) {
  for (let i = 0; i < n; i++) {
    const x = -span / 2 + (i + r() * 0.6) * span / n, h = 20 + r() * 22;
    put('cone', ch(M4.T(x, h / 2 - 2, z - r() * 40), M4.RY(r() * 3), M4.S(55 + r() * 35, h, 45 + r() * 20)), r() < 0.5 ? '#7d9c6e' : '#8aa37a', { shadow: false });
  }
}
function ground(color = PAL.grass, size = 600, y = 0) { box(at(0, y - 0.25, -100, size, 0.5, size), color); }
function fence(x0, x1, z, color = '#ffffff') {
  for (let x = x0; x <= x1; x += 1.2) box(at(x, 0.6, z, 0.18, 1.2, 0.18), color);
  box(at((x0 + x1) / 2, 0.9, z, x1 - x0, 0.14, 0.1), color); box(at((x0 + x1) / 2, 0.45, z, x1 - x0, 0.14, 0.1), color);
}
function car(M, color = '#e74c3c', k = 0, spinning = false) {
  box(ch(M, M4.T(0, 0.85, 0), M4.S(4.2, 0.9, 1.9)), color, { spec: 0.6 });
  box(ch(M, M4.T(-0.2, 1.6, 0), M4.S(2.3, 0.75, 1.7)), color, { spec: 0.6 });
  box(ch(M, M4.T(-0.2, 1.6, 0), M4.S(2.1, 0.6, 1.74)), '#9fd0f0', { spec: 1 });
  for (const [wx, wz] of [[-1.3, 0.9], [1.3, 0.9], [-1.3, -0.9], [1.3, -0.9]]) put('cyl', ch(M, M4.T(wx, 0.42, wz), M4.RX(Math.PI / 2), M4.RY(spinning ? k * 10 : 0), M4.S(0.85, 0.35, 0.85)), '#1e1e1e');
  box(ch(M, M4.T(2.11, 0.95, 0.6), M4.S(0.04, 0.25, 0.35)), '#fff7c0', { emit: 1 }); box(ch(M, M4.T(2.11, 0.95, -0.6), M4.S(0.04, 0.25, 0.35)), '#fff7c0', { emit: 1 });
}
function signBoard(text, x, y, z, w, o = {}) {
  const tx = textTex(text, { board: 1, bg: o.bg || '#ffffff', color: o.color || '#1d1d1d', edge: o.edge || '#2b2b2b' });
  const h = w / tx.asp;
  const M = ch(M4.T(x, y, z), M4.RY(o.ry || 0));
  box(ch(M, M4.T(0, 0, -0.08), M4.S(w + 0.1, h + 0.1, 0.12)), o.edge || '#2b2b2b');
  decal(tx, ch(M, M4.S(w, h, 1)));
  if (o.posts) for (const px of [-w * 0.35, w * 0.35]) box(ch(M4.T(x, 0, z), M4.RY(o.ry || 0), M4.T(px, (y - h / 2) / 2, -0.15), M4.S(0.16, y - h / 2, 0.16)), '#6b4f2a');
}
let CAMM = null;
function billboard() { // rotation that faces the camera (no roll)
  if (!CAMM) return M4.id();
  const m = M4.id(); const v = CAMM;
  m[0] = v[0]; m[1] = v[4]; m[2] = v[8]; m[4] = v[1]; m[5] = v[5]; m[6] = v[9]; m[8] = v[2]; m[9] = v[6]; m[10] = v[10];
  return m;
}

// ============================================================ places
let NIGHT = false;
const PLACES = {
  street(r) {
    ground(PAL.grass);
    box(at(5.7, 0.02, -100, 7, 0.06, 600), PAL.road);
    for (let z = -300; z < 60; z += 6) box(at(5.7, 0.06, z, 0.22, 0.03, 2.6), PAL.dash);
    box(at(0.3, 0.1, -100, 3.6, 0.2, 600), PAL.walk);
    for (let z = -300; z < 60; z += 2.4) box(at(0.3, 0.205, z, 3.6, 0.01, 0.05), '#c4c9cf');
    box(at(2.2, 0.15, -100, 0.25, 0.3, 600), PAL.curb);
    box(at(14.5, 0.1, -100, 3.6, 0.2, 600), PAL.walk);
    for (let z = -96; z < 10; z += 12) { house(-9.5, z, Math.PI / 2, r, { two: r() < 0.5 }); tree(-3.6, z - 6, r); }
    for (let z = -90; z < 0; z += 12) { house(21, z, -Math.PI / 2, r); tree(17, z - 6, r); }
    for (let z = -120; z < 10; z += 16) lamp(1.8, z, 0);
    fence(-5.2, -3.6, 3);
    mountains(-230, r); for (let i = 0; i < 7; i++) cloud(-60 + i * 22 + r() * 8, 38 + r() * 12, -140 - r() * 40, r, 2.2);
    return { actorsAt: [0.2, 0.2, 0], walkDir: 0 };
  },
  home(r) {
    ground(PAL.grass);
    box(at(0, 0.03, 6, 300, 0.06, 7), PAL.road); for (let x = -60; x < 60; x += 6) box(at(x, 0.07, 6, 2.6, 0.03, 0.22), PAL.dash);
    box(at(0, 0.1, 1.8, 300, 0.2, 2.6), PAL.walk);
    box(at(-2.4, 0.06, -3.3, 1.6, 0.12, 6.5), '#cfd3d8');
    house(0, -9.5, 0, r, { w: 10, h: 4.8, two: true, porch: true, color: SPECENV.house_color, roof: SPECENV.roof_color });
    house(-14, -10, 0, r); house(14, -10, 0, r);
    tree(-6.5, -3, r); tree(6.8, -4, r, 1.1);
    box(at(4.2, 0.6, 0.8, 0.12, 1.2, 0.12), '#5d4037'); box(at(4.2, 1.35, 0.8, 0.5, 0.4, 0.7), '#2e86c1');
    fence(-12, -5, -2.5); fence(5.5, 12, -2.5);
    mountains(-200, r); for (let i = 0; i < 6; i++) cloud(-50 + i * 20 + r() * 8, 30 + r() * 10, -120 - r() * 30, r, 2);
    return { actorsAt: [0, 0.2, 0] };
  },
  bank(r) {
    ground(PAL.grass);
    box(at(0, 0.05, -2, 40, 0.1, 18), '#e9e4da');
    box(at(0, 0.03, 9, 300, 0.06, 7), PAL.road);
    const z0 = -12;
    box(at(0, 4, z0, 16, 8, 7), '#f4f1ea');
    for (let i = 0; i < 3; i++) box(at(0, 0.25 + i * 0.25, z0 + 4.2 - i * 0.5, 13 - i, 0.25, 1.6), '#e0dbd0');
    for (let i = 0; i < 6; i++) put('cyl', ch(M4.T(-6 + i * 2.4, 4.1, z0 + 4.2), M4.S(0.9, 6.6, 0.9)), '#ffffff');
    box(at(0, 7.7, z0 + 4.2, 15.5, 0.6, 1.6), '#f4f1ea');
    put('prism', ch(M4.T(0, 9.2, z0 + 1), M4.S(16.5, 2.4, 8.4)), '#ece6d8');
    put('sphere', ch(M4.T(0, 11.4, z0), M4.S(4, 3.4, 4)), '#f5c542', { spec: 1 });
    box(at(0, 13.6, z0, 0.2, 1.6, 0.2), '#f5c542', { spec: 1 });
    box(at(0, 2.0, z0 + 3.55, 2.8, 4, 0.2), '#5b3a1e');
    signBoard(SPECENV.sign || 'BANK', 0, 6.4, z0 + 5.05, 6.5, { bg: '#1f3a2e', color: '#f5c542', edge: '#c9a227' });
    for (const x of [-11, 11]) tree(x, -6, r, 1.2);
    for (const x of [-8.5, 8.5]) lamp(x, 2, x < 0 ? 0 : Math.PI);
    house(-24, -14, 0.2, r); house(24, -14, -0.2, r);
    mountains(-200, r); for (let i = 0; i < 6; i++) cloud(-50 + i * 20 + r() * 8, 32 + r() * 10, -120 - r() * 30, r, 2);
    return { actorsAt: [0, 0.1, 0] };
  },
  store(r) {
    ground(PAL.grass);
    box(at(0, 0.1, -1, 60, 0.2, 10), PAL.walk);
    box(at(0, 0.03, 7, 300, 0.06, 7), PAL.road);
    const z0 = -9, col = SPECENV.store_color || '#e8dff5';
    box(at(0, 3.2, z0, 13, 6.4, 6), col);
    box(at(-2.2, 2.0, z0 + 3.05, 6, 3.2, 0.1), '#9ed2f5', { emit: NIGHT ? 1 : 0, spec: 1 });
    box(at(3.4, 1.4, z0 + 3.05, 2, 2.8, 0.12), '#4e342e');
    for (let i = 0; i < 9; i++) box(ch(M4.T(-6 + i * 1.5, 4.25, z0 + 3.7), M4.RX(0.5), M4.S(1.5, 0.12, 1.6)), i % 2 ? '#ffffff' : (SPECENV.awning || '#e74c3c'));
    signBoard(SPECENV.sign || 'STORE', 0, 5.6, z0 + 3.15, 6, { bg: '#ffffff', color: '#c0392b' });
    house(-15, -10, 0, r); house(15, -10, 0, r);
    tree(-8.5, -2.8, r); lamp(7.5, 1, Math.PI);
    mountains(-200, r); for (let i = 0; i < 6; i++) cloud(-50 + i * 20 + r() * 8, 30 + r() * 10, -120 - r() * 30, r, 2);
    return { actorsAt: [0, 0.2, 0] };
  },
  park(r) {
    ground(PAL.grass);
    box(at(0, 0.04, -2, 5, 0.08, 40), '#e6d3a3');
    put('cyl', ch(M4.T(9, 0.05, -10), M4.S(14, 0.1, 9)), '#4aa3df', { spec: 1 });
    for (let i = 0; i < 14; i++) { const x = (r() < 0.5 ? -1 : 1) * (6 + r() * 20), z = -6 - r() * 40; (r() < 0.6 ? tree : pine)(x, z, r, 1.1); }
    box(at(-3.6, 0.9, -3, 3, 0.15, 0.9), '#8d6e63'); box(at(-3.6, 1.4, -3.4, 3, 0.8, 0.12), '#8d6e63'); for (const x of [-4.8, -2.4]) box(at(x, 0.45, -3, 0.15, 0.9, 0.8), '#455a64');
    lamp(3.2, -1, Math.PI);
    mountains(-180, r); for (let i = 0; i < 7; i++) cloud(-50 + i * 18 + r() * 8, 30 + r() * 10, -110 - r() * 30, r, 2);
    return { actorsAt: [0, 0.05, 0] };
  },
  bedroom(r) {
    const wall = SPECENV.wall || '#2d4a8a';
    box(at(0, -0.1, 0, 14, 0.2, 14), '#a0703f');
    for (let x = -7; x < 7; x += 1.0) box(at(x, 0.005, 0, 0.03, 0.01, 14), '#8a5d33');
    box(at(0, 4, -4.6, 14, 8, 0.3), wall); box(at(-5.2, 4, 0, 0.3, 8, 14), shade(wall, 0.85)); box(at(5.8, 4, 0, 0.3, 8, 14), shade(wall, 0.85));
    box(at(2.4, 4.0, -4.4, 2.8, 2.4, 0.1), '#ffffff');
    box(at(2.4, 4.0, -4.36, 2.5, 2.1, 0.06), NIGHT ? '#2a2f6a' : '#bfe3ff', { emit: 1 });
    box(at(2.4, 4.0, -4.3, 0.08, 2.1, 0.04), '#ffffff'); box(at(2.4, 4.0, -4.3, 2.5, 0.08, 0.04), '#ffffff');
    // bed
    const bx = -2.4, bz = -1.6;
    box(at(bx, 0.45, bz, 3.2, 0.5, 5.4), '#c9963b'); box(at(bx, 1.3, bz - 2.75, 3.4, 2.4, 0.3), '#d9a441');
    box(at(bx, 0.85, bz, 3.0, 0.35, 5.2), '#ffffff'); box(at(bx, 1.08, bz - 2.0, 2.2, 0.3, 0.9), '#f4f4f4');
    box(at(bx, 1.3, bz + 0.65, 3.1, 0.62, 3.75), SPECENV.blanket || '#c0392b');
    box(at(-4.9, 4.4, -1, 0.08, 1.8, 1.4), '#f39c12'); box(at(-4.86, 4.4, -1, 0.04, 1.5, 1.1), '#e74c3c');
    box(at(0.2, 0.5, -3.8, 1.2, 1.0, 1.0), '#8d6e63'); box(at(0.2, 1.3, -3.8, 0.25, 0.6, 0.25), '#555');
    box(at(0.2, 1.75, -3.8, 0.7, 0.4, 0.7), '#fff3c4', { emit: 1 });
    put('cyl', ch(M4.T(1.4, 0.02, 0.8), M4.S(4, 0.04, 3)), '#e67e22');
    return { actorsAt: [1.4, 0.0, 0.5], indoor: true, bed: [bx, bz] };
  },
  office(r) {
    const wall = SPECENV.wall || '#c9d6df';
    box(at(0, -0.1, 0, 16, 0.2, 16), '#7b8794');
    box(at(0, 4, -5, 16, 8, 0.3), wall); box(at(-6, 4, 0, 0.3, 8, 16), shade(wall, 0.9));
    box(at(2.5, 4.2, -4.8, 4.2, 2.6, 0.1), '#ffffff'); box(at(2.5, 4.2, -4.76, 3.9, 2.3, 0.06), NIGHT ? '#263063' : '#c4e6ff', { emit: 1 });
    box(at(-3, 4.8, -4.8, 2.0, 1.4, 0.08), '#2c3e50'); box(at(-3, 4.8, -4.75, 1.8, 1.2, 0.05), '#27ae60', { emit: 1 });
    for (let i = 0; i < 4; i++) box(at(-3.6 + i * 0.4, 4.4 + (i % 2) * 0.2 + i * 0.12, -4.72, 0.25, 0.4 + i * 0.25, 0.02), '#ffffff', { emit: 1 });
    put('cyl', ch(M4.T(-4.6, 0.5, -3.6), M4.S(0.9, 1.0, 0.9)), '#d35400'); put('sphere', ch(M4.T(-4.6, 1.7, -3.6), M4.S(1.6)), '#27ae60');
    return { actorsAt: [0, 0, -0.5], indoor: true, desk: true };
  },
  studio(r) {
    const c = SPECENV.floor || '#20262e';
    box(at(0, -0.1, 0, 120, 0.2, 120), c);
    box(at(0, 10, -12, 120, 24, 0.5), shade(c, 1.25));
    return { actorsAt: [0, 0, 0], indoor: true };
  },
  town(r) {
    ground(PAL.grass);
    const G = 26;
    for (let i = -4; i <= 4; i++) { box(at(i * G, 0.03, -60, 5, 0.06, 300), PAL.road); box(at(0, 0.03, i * G - 40, 300, 0.06, 5), PAL.road); }
    for (let i = -4; i < 4; i++) for (let j = -5; j < 2; j++) {
      const cx = i * G + G / 2, cz = j * G - 40 + G / 2;
      if (i === 0 && j === -1) { // center plaza with the bank
        box(at(cx, 0.05, cz, 20, 0.1, 20), '#e9e4da');
        box(at(cx, 3, cz, 9, 6, 6), '#f4f1ea'); put('prism', ch(M4.T(cx, 7.0, cz), M4.S(9.6, 2, 6.6)), '#ece6d8'); put('sphere', ch(M4.T(cx, 8.4, cz), M4.S(3)), '#f5c542', { spec: 1 });
        continue;
      }
      if (r() < 0.12) { for (let q = 0; q < 6; q++) tree(cx + (r() - 0.5) * 16, cz + (r() - 0.5) * 16, r, 1.1); continue; }
      for (const [dx, dz, ry] of [[-6, -6, Math.PI], [6, -6, Math.PI], [-6, 6, 0], [6, 6, 0]]) house(cx + dx, cz + dz, ry, r, { w: 7, d: 6 });
      tree(cx, cz, r, 1.0);
    }
    // water tower
    for (const [dx, dz] of [[-1.5, -1.5], [1.5, -1.5], [-1.5, 1.5], [1.5, 1.5]]) box(at(-70 + dx, 6, -110 + dz, 0.4, 12, 0.4), '#8e9aa6');
    put('sphere', ch(M4.T(-70, 14, -110), M4.S(7, 6, 7)), '#7fb3d5');
    mountains(-230, r, 11, 360); for (let i = 0; i < 10; i++) cloud(-120 + i * 26 + r() * 10, 45 + r() * 15, -120 - r() * 80, r, 3);
    return { actorsAt: [0, 0, 0], town: true };
  },
};
let SPECENV = {};

// ============================================================ lighting presets
const LIGHT = {
  day: { top: '#5ea6ee', bot: '#d4ebfb', sun: [-0.45, 0.85, 0.55], sunc: [0.78, 0.74, 0.66], sky: [0.56, 0.62, 0.72], gnd: [0.38, 0.36, 0.32], fog: '#cfe6fa', fn: 60, ff: 330 },
  sunset: { top: '#8c86d8', bot: '#f8cdbb', sun: [0.55, 0.55, 0.6], sunc: [0.85, 0.66, 0.55], sky: [0.6, 0.55, 0.72], gnd: [0.42, 0.33, 0.33], fog: '#f1c7c0', fn: 50, ff: 300 },
  night: { top: '#120d33', bot: '#4b2c6e', sun: [-0.35, 0.8, 0.5], sunc: [0.32, 0.36, 0.6], sky: [0.26, 0.24, 0.45], gnd: [0.1, 0.08, 0.14], fog: '#3b2558', fn: 40, ff: 260, stars: 1 },
  indoor: { top: '#2b2b2b', bot: '#2b2b2b', sun: [0.3, 0.8, 0.7], sunc: [0.62, 0.58, 0.5], sky: [0.62, 0.6, 0.6], gnd: [0.36, 0.32, 0.3], fog: '#222222', fn: 200, ff: 400 },
  indoor_night: { top: '#121218', bot: '#121218', sun: [0.4, 0.8, 0.5], sunc: [0.58, 0.54, 0.7], sky: [0.44, 0.43, 0.62], gnd: [0.26, 0.21, 0.26], fog: '#121218', fn: 200, ff: 400 },
};

// ============================================================ scene runtime
let SPEC = null, CUR = -1, WORLD = null, WHITE = null;
function buildScene(i) {
  const sc = SPEC.scenes[i];
  SPECENV = Object.assign({}, SPEC.env || {}, sc.env || {});
  NIGHT = (sc.time || SPEC.time) === 'night';
  L = []; LT = [];
  const r = rng((SPEC.seed || 1) * 1000 + hashStr(sc.place || 'street') + (sc.env_seed || 0));
  const place = sc.place || 'street';
  const info = (PLACES[place] || PLACES.street)(r);
  const actors = (sc.actors || []).map((a, j) => {
    const look = typeof a.who === 'object' ? a.who : lookOf(a.who || ('extra' + j));
    return Object.assign({ look, seed: j * 1.7 + i }, a);
  });
  // auto layout
  const n = actors.length, base = info.actorsAt;
  const gap = n <= 1 ? 0 : n === 2 ? 2.3 : 2.1;
  actors.forEach((a, j) => {
    if (a.x === undefined) a.x = base[0] + (j - (n - 1) / 2) * gap;
    if (a.z === undefined) a.z = base[2] + (n > 2 && j % 2 ? -0.6 : 0);
    if (a.y === undefined) a.y = base[1];
    if (a.ry === undefined) a.ry = n === 2 ? (j === 0 ? 0.35 : -0.35) : 0;
    if (place === 'bedroom' && (a.action === 'sleep')) { a.x = info.bed[0]; a.z = info.bed[1] - 1.5; a.y = 0.9; a.ry = 0; a.inbed = true; }
  });
  // crowd extras
  const crowd = [];
  if (sc.crowd) {
    const cr = rng(77 + i);
    for (let q = 0; q < sc.crowd; q++) crowd.push({ look: randLook(cr), x: (cr() - 0.5) * 16, z: -3 - cr() * 7, y: base[1], ry: (cr() - 0.5) * 0.8, action: sc.crowd_action || (cr() < 0.5 ? 'idle' : 'cheer'), face: sc.crowd_face || 'happy', seed: q * 3.1 });
  }
  const statics = L, staticT = LT;
  L = []; LT = [];
  WORLD = { i, sc, info, actors, crowd, statics, staticT, lt: LIGHT[sc.time || SPEC.time || 'day'] || LIGHT.day };
  if (info.indoor) WORLD.lt = LIGHT[(sc.time || SPEC.time) === 'night' ? 'indoor_night' : 'indoor'];
  if (place === 'studio') WORLD.lt = Object.assign({}, LIGHT.indoor, { top: SPECENV.floor || '#20262e', bot: SPECENV.floor || '#20262e' });
}

function stateAt(a, t) {
  const st = Object.assign({}, a);
  for (const ev of (a.then || [])) if (t >= ev.at) Object.assign(st, ev, { _since: ev.at });
  return st;
}

function cameraFor(w, t, dur) {
  const sc = w.sc, shot = sc.shot || (w.info.town ? 'town' : (w.actors.length ? 'medium' : 'wide'));
  const u = ease(t / dur);
  if (w.info.town || shot === 'town') {
    const e = V.lerp([10, 62, 95], [4, 34, 18], u), c = V.lerp([0, 0, -30], [0, 0, -70], u);
    return { eye: e, at: c, fov: 60 };
  }
  // focus
  let fx = 0, fz = 0, fy = 0, nA = w.actors.length;
  const lead = w.actors.find(a => a.lead) || w.actors[0];
  if (nA) {
    for (const a of w.actors) { const p = w.pos.get(a); fx += p[0]; fz += p[2]; fy += p[1]; }
    fx /= nA; fz /= nA; fy /= nA;
    if (lead && (stateAt(lead, t).action === 'walk' || stateAt(lead, t).action === 'run')) { const p = w.pos.get(lead); fx = p[0]; fz = p[2]; }
  }
  fx += sc.fx || 0;
  const spread = nA <= 1 ? 0 : (nA - 1) * 2.3;
  let dist = 7.0 + spread * 1.15, hgt = 2.3, look = 1.55, yaw = 0;
  if (shot === 'close') { dist = 4.6; look = 2.75; hgt = 2.85; if (lead) { const p = w.pos.get(lead); fx = p[0]; fz = p[2]; } }
  if (shot === 'wide') { dist = 15; hgt = 5; look = 2.6; }
  if (shot === 'low') { dist = 7.6; hgt = 0.6; look = 2.3; }
  if (shot === 'high') { dist = 8; hgt = 9; look = 0.8; }
  if (shot === 'bed') { dist = 5.5; hgt = 5.5; look = 0.5; }
  const mv = sc.cam || (shot === 'close' ? 'push' : nA === 2 ? 'orbit' : 'push');
  let dk = 1;
  if (mv === 'push') dk = 1.12 - 0.2 * u;
  if (mv === 'pull') dk = 0.9 + 0.22 * u;
  if (mv === 'orbit') yaw = -0.28 + 0.56 * u;
  if (mv === 'static') dk = 1.01 - 0.03 * u;
  let px = 0; if (mv === 'pan') px = -1.4 + 2.8 * u;
  if (sc.yaw) yaw += sc.yaw;
  const D = dist * dk;
  let eye = [fx + Math.sin(yaw) * D + px, fy + hgt, fz + Math.cos(yaw) * D];
  if (shot === 'bed') { const hz = fz - 0.3; eye = [fx + 1.8 - u * 0.4, 5.2 - u * 0.5, hz + 3.4]; return { eye, at: [fx, 1.3, hz], fov: 52 }; }
  // impact shake at a word
  if (sc.shake !== undefined && t > sc.shake && t < sc.shake + 0.4) { const q = (sc.shake + 0.4 - t) * 0.35; eye = V.add(eye, [Math.sin(t * 90) * q, Math.cos(t * 77) * q, 0]); }
  return { eye, at: [fx + px * 0.7, fy + look, fz], fov: shot === 'close' ? 50 : 56 };
}

function propItems(w, t, dur) {
  const sc = w.sc;
  for (const p of (sc.props || [])) {
    const a0 = p.at || 0, on = p.on ? w.actors.find(a => a.who === p.on) : w.actors[0];
    const op = on ? w.pos.get(on) : [w.info.actorsAt[0], w.info.actorsAt[1], w.info.actorsAt[2]];
    const top = on && w.tops.get(on) ? w.tops.get(on) : V.add(op, [0, 3.0, 0]);
    if (t < a0) continue;
    const k = t - a0;
    switch (p.type) {
      case 'float': case 'label': {
        const tx = textTex(p.text, { color: { green: '#3DDC84', gold: '#ffd84a', red: '#ff5a5a', white: '#ffffff' }[p.color || 'gold'] || p.color });
        const s = (p.size || 1) * eback(k / 0.35) * ((sc.shot === 'close') ? 0.62 : 1.0), h = 0.95 * s;
        const pos = p.type === 'label' && p.pos ? p.pos : V.add(top, [p.dx || 0, (p.dy || 0) + (sc.shot === 'close' ? 0.55 : 0.9) + Math.sin(k * 2.5) * 0.08 + (p.rise ? k * 0.6 : 0), 0]);
        decal(tx, ch(M4.T(...pos), billboard(), M4.S(h * tx.asp, h, 1)), { emit: 1, alpha: p.fade ? clamp(1 - (k - 1.2) / 0.6) : 1 });
        break;
      }
      case 'coins': {
        const cr = rng(99 + Math.floor(a0 * 10));
        for (let q = 0; q < (p.n || 10); q++) {
          const vx = (cr() - 0.5) * 3.5, vy = 5 + cr() * 3, vz = (cr() - 0.2) * 2.5, d = q * 0.04, kk = Math.max(0, k - d);
          let y = op[1] + 2.0 + vy * kk - 9 * kk * kk; if (y < op[1] + 0.1) y = op[1] + 0.1;
          put('cyl', ch(M4.T(op[0] + vx * kk, y, op[2] + vz * kk), M4.RX(Math.PI / 2 + kk * 6), M4.RZ(kk * 4 + q), M4.S(0.55, 0.1, 0.55)), '#f5c542', { spec: 1 });
        }
        break;
      }
      case 'money_rain': {
        const cr = rng(31 + Math.floor(a0 * 10));
        for (let q = 0; q < (p.n || 45); q++) {
          const x0 = op[0] + (cr() - 0.5) * 9, z0 = op[2] + (cr() - 0.5) * 5 - 1, st = cr() * 2.4, sp = 2.2 + cr() * 1.2;
          const kk = k - st; if (kk < 0) continue;
          const y = Math.max(op[1] + 0.05, 11 - sp * kk);
          const sw = Math.sin(kk * 3 + q) * 0.5;
          box(ch(M4.T(x0 + sw, y, z0), M4.RY(q + kk * 1.5), M4.RZ(y > op[1] + 0.1 ? Math.sin(kk * 4 + q) * 0.6 : 0), M4.S(0.75, 0.03, 0.36)), q % 5 ? '#55b85a' : '#7ccf7a');
        }
        break;
      }
      case 'cash_pile': {
        const g = eback(k / 0.4), b = ch(M4.T(op[0] + (p.dx || 1.9), op[1], op[2] + (p.dz || 0.4)), M4.S(g));
        for (let q = 0; q < (p.n || 6); q++) cashStack(ch(b, M4.T((q % 3) * 0.85 - 0.85, 0.1, Math.floor(q / 3) * 0.45)), 2 + (q * 7) % 5);
        break;
      }
      case 'bag': bag(ch(M4.T(op[0] + (p.dx || 1.6), op[1] + 0.55, op[2] + 0.4), M4.S(1.1 * eback(k / 0.4)))); break;
      case 'car': {
        let x = op[0] + (p.dx !== undefined ? p.dx : 3.8), z = op[2] + (p.dz !== undefined ? p.dz : -3.2), ry = p.ry || 0;
        if (p.drive) { x = op[0] - 26 + k * (p.speed || 12); z = op[2] + (p.dz !== undefined ? p.dz : -2.5); }
        car(ch(M4.T(x, op[1], z), M4.RY(ry), M4.S(p.size || 1)), p.color || '#e74c3c', k, !!p.drive);
        break;
      }
      case 'sign': signBoard(p.text, op[0] + (p.dx !== undefined ? p.dx : -2.6), p.y || 3.0, op[2] + (p.dz !== undefined ? p.dz : -2.2), p.w || 2.6, { posts: true, bg: p.bg, color: p.color }); break;
      case 'chart': {
        const vals = p.values || [1, 2, 3, 5, 8], mx = Math.max(...vals), n = vals.length, wdt = p.w || 0.9, gp = p.gap || 0.35;
        const bx = op[0] + (p.dx || 0), bz = op[2] + (p.dz !== undefined ? p.dz : -3.5);
        vals.forEach((v, q) => {
          const g = ease(clamp((k - q * 0.25) / 0.6)), hh = Math.max(0.02, (p.h || 5) * v / mx * g);
          box(at(bx + (q - (n - 1) / 2) * (wdt + gp), hh / 2, bz, wdt, hh, wdt), p.down ? (q === n - 1 ? '#e74c3c' : '#f39c12') : (q === n - 1 ? '#3DDC84' : '#58d68d'));
        });
        break;
      }
      case 'house_sign': signBoard(p.text || 'SOLD', op[0] + (p.dx || 2.6), 2.2, op[2] - 1.2, 1.8, { posts: true, bg: '#c0392b', color: '#ffffff', edge: '#7b241c' }); break;
      case 'piggy': {
        const g = eback(k / 0.4), M = ch(M4.T(op[0] + (p.dx || 1.8), op[1] + 0.8 * g, op[2] + 0.5), M4.RY(-0.5), M4.S(g));
        put('sphere', ch(M, M4.S(1.6, 1.3, 1.2)), '#ff9ecb'); put('cyl', ch(M, M4.T(0.82, 0, 0), M4.RZ(Math.PI / 2), M4.S(0.45, 0.2, 0.45)), '#ff7fb8');
        for (const [lx, lz] of [[-0.45, 0.35], [0.45, 0.35], [-0.45, -0.35], [0.45, -0.35]]) box(ch(M, M4.T(lx, -0.65, lz), M4.S(0.25, 0.4, 0.25)), '#ff7fb8');
        box(ch(M, M4.T(0, 0.66, 0), M4.S(0.5, 0.04, 0.1)), '#6b2a4a');
        if (p.broken) for (let q = 0; q < 6; q++) box(ch(M, M4.T((q - 2.5) * 0.3, -0.5 + Math.sin(q) * 0.3, 0.7), M4.RY(q), M4.S(0.3, 0.05, 0.3)), '#ff9ecb');
        break;
      }
      case 'box': box(at(op[0] + (p.dx || 0), (p.y || 0.5), op[2] + (p.dz || 0), p.sx || 1, p.sy || 1, p.sz || 1), p.color || '#999'); break;
    }
  }
}

function drawWorld(t, dur) {
  const w = WORLD;
  L = w.statics.slice(); LT = w.staticT.slice();
  w.pos = new Map(); w.tops = new Map();
  for (const a of w.actors) {
    // integrate movement over action segments so walking that stops keeps its place
    const segs = [{ at: 0, action: a.action, ry: a.ry }].concat((a.then || []).map(e => ({ at: e.at, action: e.action, ry: e.ry })));
    let x = a.x, z = a.z, act = a.action, ry = a.ry || 0;
    for (let q = 0; q < segs.length; q++) {
      const s0 = segs[q].at; if (s0 > t) break;
      if (segs[q].action !== undefined) act = segs[q].action;
      if (segs[q].ry !== undefined) ry = segs[q].ry;
      const s1 = Math.min(t, q + 1 < segs.length ? segs[q + 1].at : t);
      if (act === 'walk' || act === 'run') { const sp = act === 'run' ? 3.6 : 1.35; x += Math.sin(ry) * sp * (s1 - s0); z += Math.cos(ry) * sp * (s1 - s0); }
    }
    w.pos.set(a, [x, a.y, z]);
    a._x = x; a._z = z;
  }
  return w;
}

function frameAt(T) {
  let i = 0;
  for (let j = 0; j < SPEC.scenes.length; j++) if (SPEC.scenes[j].start <= T + 1e-6) i = j;
  if (i !== CUR) { buildScene(i); CUR = i; }
  const sc = SPEC.scenes[i], t = T - sc.start, dur = sc.dur, w = WORLD;
  drawWorld(t, dur);
  const cam = cameraFor(w, t, dur);
  const view = M4.lookAt(cam.eye, cam.at, [0, 1, 0]);
  CAMM = view;
  // actors
  for (const a of w.actors) {
    const st = stateAt(a, t), p = w.pos.get(a);
    const c = character(a.look, Object.assign({}, st, { x: p[0], y: p[1], z: p[2], action: st.action || (st.hold ? 'hold' : 'idle') }), t);
    w.tops.set(a, c.top);
  }
  for (const c of w.crowd) character(c.look, c, t);
  propItems(w, t, dur);
  const proj = M4.persp(cam.fov * Math.PI / 180, W / H, 0.3, 700);
  draw(M4.mul(proj, view), cam, w);
  // overlay
  octx.drawImage(glc, 0, 0);
  caption(sc, t);
  if (sc.note) note(sc.note);
  watermark();
  if (SPEC.fade_in && T < 0.25) { octx.fillStyle = `rgba(0,0,0,${1 - T / 0.25})`; octx.fillRect(0, 0, W, H); }
}

function draw(VP, cam, w) {
  const lt = w.lt;
  const sun = V.norm(lt.sun);
  const focus = w.info.town ? [0, 0, -45] : cam.at;
  const size = w.info.town ? 130 : 26;
  const le = V.add(focus, V.mul(sun, 120));
  const LVP = M4.mul(M4.ortho(-size, size, -size, size, 1, 260), M4.lookAt(le, focus, [0, 1, 0]));
  // shadow pass
  gl.bindFramebuffer(gl.FRAMEBUFFER, shadowFB); gl.viewport(0, 0, SM, SM);
  gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
  gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3);
  gl.useProgram(progDepth); gl.uniformMatrix4fv(progDepth.u.uLVP, false, LVP);
  for (const it of L) { if (!it.shadow) continue; gl.uniformMatrix4fv(progDepth.u.uM, false, it.M); gl.bindVertexArray(it.mesh.vao); gl.drawArrays(gl.TRIANGLES, 0, it.mesh.n); }
  gl.disable(gl.POLYGON_OFFSET_FILL);
  // main
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
  gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.depthMask(false); gl.disable(gl.DEPTH_TEST);
  gl.useProgram(progSky); gl.uniform3fv(progSky.u.uTop, hex(lt.top)); gl.uniform3fv(progSky.u.uBot, hex(lt.bot)); gl.uniform1f(progSky.u.uStars, lt.stars ? 1 : 0); gl.uniform1f(progSky.u.uAsp, W / H);
  gl.bindVertexArray(MESH.tri.vao); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.depthMask(true); gl.enable(gl.DEPTH_TEST);
  const P = progMain; gl.useProgram(P);
  gl.uniformMatrix4fv(P.u.uVP, false, VP); gl.uniformMatrix4fv(P.u.uLVP, false, LVP);
  gl.uniform3fv(P.u.uSunDir, sun); gl.uniform3fv(P.u.uSunCol, lt.sunc); gl.uniform3fv(P.u.uSky, lt.sky); gl.uniform3fv(P.u.uGround, lt.gnd);
  gl.uniform3fv(P.u.uFog, hex(lt.fog)); gl.uniform1f(P.u.uFogNear, lt.fn); gl.uniform1f(P.u.uFogFar, lt.ff); gl.uniform3fv(P.u.uCam, cam.eye);
  gl.uniform1f(P.u.uTexel, 1 / SM);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, shadowTex); gl.uniform1i(P.u.uShadow, 1);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, WHITE.t); gl.uniform1i(P.u.uTex, 0);
  gl.uniform1f(P.u.uUseTex, 0); gl.uniform1f(P.u.uAlpha, 1);
  for (const it of L) {
    gl.uniformMatrix4fv(P.u.uM, false, it.M); gl.uniform3fv(P.u.uColor, it.c); gl.uniform1f(P.u.uEmit, it.e); gl.uniform1f(P.u.uSpec, it.spec);
    gl.bindVertexArray(it.mesh.vao); gl.drawArrays(gl.TRIANGLES, 0, it.mesh.n);
  }
  // textured overlays (faces, signs, floating text)
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
  gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-2, -4);
  gl.uniform1f(P.u.uUseTex, 1); gl.uniform1f(P.u.uSpec, 0);
  const sorted = LT.map(it => ({ it, d: -V.dot(V.sub([it.M[12], it.M[13], it.M[14]], cam.eye), V.sub(cam.at, cam.eye)) })).sort((a, b) => a.d - b.d);
  for (const { it } of sorted) {
    gl.uniformMatrix4fv(P.u.uM, false, it.M); gl.uniform1f(P.u.uEmit, it.e); gl.uniform1f(P.u.uAlpha, it.a);
    gl.bindTexture(gl.TEXTURE_2D, it.tex); gl.bindVertexArray(it.mesh.vao); gl.drawArrays(gl.TRIANGLES, 0, it.mesh.n);
  }
  gl.disable(gl.POLYGON_OFFSET_FILL);
  gl.depthMask(true); gl.disable(gl.BLEND);
}

// ============================================================ captions (one word at a time, like the references)
function caption(sc, t) {
  const ws = sc.words || [];
  if (!ws.length) return;
  let j = -1;
  for (let q = 0; q < ws.length; q++) if (ws[q].t <= t) j = q;
  if (j < 0) return;
  const w = ws[j], k = t - w.t;
  const word = w.w;
  const fs0 = Math.round(H * 0.058);
  octx.save();
  octx.font = `900 ${fs0}px ${FONT}`;
  let fs = fs0; const mw = octx.measureText(word).width;
  if (mw > W * 0.84) fs = Math.floor(fs0 * W * 0.84 / mw);
  const pop = 1 + 0.18 * Math.max(0, 1 - k / 0.09);
  octx.translate(W / 2, H * (sc.caption_y || ((sc.shot === 'close') ? 0.74 : (SPEC.caption_y || 0.6)))); octx.scale(pop, pop);
  octx.font = `900 ${fs}px ${FONT}`; octx.textAlign = 'center'; octx.textBaseline = 'middle';
  octx.lineJoin = 'round'; octx.lineWidth = fs * 0.24; octx.strokeStyle = '#000000';
  octx.shadowColor = 'rgba(0,0,0,0.45)'; octx.shadowBlur = fs * 0.12; octx.shadowOffsetY = fs * 0.05;
  octx.strokeText(word, 0, 0);
  octx.shadowColor = 'transparent';
  octx.fillStyle = w.hi ? '#3DDC84' : (SPEC.caption_color || '#F2F25A');
  octx.fillText(word, 0, 0);
  octx.restore();
}
function note(txt) {
  octx.save(); let nf = Math.round(H * 0.02); octx.font = `700 ${nf}px ${FONT}`; const nw = octx.measureText(txt).width; if (nw > W * 0.92) { nf = Math.floor(nf * W * 0.92 / nw); octx.font = `700 ${nf}px ${FONT}`; } octx.textAlign = 'center';
  octx.lineJoin = 'round'; octx.lineWidth = 5; octx.strokeStyle = 'rgba(0,0,0,0.6)'; octx.fillStyle = 'rgba(255,255,255,0.92)';
  octx.strokeText(txt, W / 2, H * 0.115); octx.fillText(txt, W / 2, H * 0.115); octx.restore();
}
function watermark() {
  octx.save(); octx.font = `700 ${Math.round(H * 0.017)}px ${FONT}`; octx.textAlign = 'right';
  octx.fillStyle = 'rgba(255,255,255,0.42)'; octx.strokeStyle = 'rgba(0,0,0,0.25)'; octx.lineWidth = 3;
  const s = SPEC.watermark || '@wealthmath.daily';
  octx.strokeText(s, W - H * 0.025, H * 0.935); octx.fillText(s, W - H * 0.025, H * 0.935); octx.restore();
}

// ============================================================ API
async function init(spec) {
  SPEC = spec; W = spec.W || 720; H = spec.H || 1280;
  glc = document.createElement('canvas'); glc.width = W; glc.height = H;
  gl = glc.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true });
  out = document.createElement('canvas'); out.width = W; out.height = H; octx = out.getContext('2d');
  document.body.appendChild(out);
  await document.fonts.load(`900 40px Montserrat`);
  progMain = compile(VS, FS); progDepth = compile(VSD, FSD); progSky = compile(VSS, FSS);
  buildMeshes();
  { const cv = document.createElement('canvas'); cv.width = cv.height = 4; const c = cv.getContext('2d'); c.fillStyle = '#fff'; c.fillRect(0, 0, 4, 4); WHITE = { t: makeTex(cv) }; }
  shadowTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, shadowTex);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SM, SM);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  shadowFB = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, shadowFB);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadowTex, 0);
  gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  frameAt(0); frameAt(0.01); gl.finish(); CUR = -1;  // warm-up: the very first frame comes out empty
  return 'ok';
}
function frames(Ts, q = 0.9) { return Ts.map(T => { frameAt(T); return out.toDataURL('image/jpeg', q); }); }
window.init = init; window.frames = frames;
