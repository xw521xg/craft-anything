// 基础工具：随机、噪声、缓动、手绘线条、蜡笔纹理
const { createCanvas, GlobalFonts, Path2D } = require('@napi-rs/canvas');
const path = require('path');
GlobalFonts.registerFromPath(path.join(__dirname, '../assets/ZCOOLKuaiLe.ttf'), 'KuaiLe');
const W = 1920, H = 1080, FPS = 30, TOTAL = 3450;
const TAU = Math.PI * 2;
function rng(seed) { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const noise1 = (x, seed = 0) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return (hash(i + seed * 57.3) * (1 - u) + hash(i + 1 + seed * 57.3) * u) * 2 - 1; };
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, k) => a + (b - a) * k;
const prog = (t, a, b) => clamp((t - a) / (b - a));
const E = {
  io: (k) => { k = clamp(k); return k * k * (3 - 2 * k); },
  io5: (k) => { k = clamp(k); return k * k * k * (k * (k * 6 - 15) + 10); },
  out: (k) => 1 - Math.pow(1 - clamp(k), 3),
  in: (k) => Math.pow(clamp(k), 3),
  back: (k) => { k = clamp(k); const c = 1.9; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); },
  spring: (k) => { k = clamp(k); return k >= 1 ? 1 : 1 - Math.exp(-6 * k) * Math.cos(k * 11); },
};
const tw = (t, a, b, v0, v1, e = E.io) => lerp(v0, v1, e(prog(t, a, b)));
// 单调三次插值关键帧，保证速度连续
function keys(t, ks) {
  const n = ks.length; if (t <= ks[0][0]) return ks[0][1]; if (t >= ks[n - 1][0]) return ks[n - 1][1];
  let i = 0; while (t > ks[i + 1][0]) i++;
  const d = (j) => (ks[j + 1][1] - ks[j][1]) / (ks[j + 1][0] - ks[j][0]);
  const m = (j) => { if (j === 0 || j === n - 1) return 0; const a = d(j - 1), b = d(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  const h = ks[i + 1][0] - ks[i][0], s = (t - ks[i][0]) / h, s2 = s * s, s3 = s2 * s;
  return (2 * s3 - 3 * s2 + 1) * ks[i][1] + (s3 - 2 * s2 + s) * h * m(i) + (-2 * s3 + 3 * s2) * ks[i + 1][1] + (s3 - s2) * h * m(i + 1);
}
const hex = (h) => { h = h.replace('#', ''); return [0, 2, 4].map((i) => parseInt(h.substr(i, 2), 16)); };
const mix = (a, b, k) => { const p = hex(a), q = hex(b); return '#' + p.map((v, i) => Math.round(lerp(v, q[i], k)).toString(16).padStart(2, '0')).join(''); };
const rgba = (h, a) => { const p = hex(h); return `rgba(${p[0]},${p[1]},${p[2]},${a})`; };

// 路径：['M',x,y] ['L',x,y] ['Q',cx,cy,x,y] ['C',...] → 折线点
function flat(cmds) {
  const out = []; let x = 0, y = 0;
  for (const c of cmds) {
    if (c[0] === 'M' || c[0] === 'L') {
      if (c[0] === 'L') { const n = Math.max(1, Math.round(Math.hypot(c[1] - x, c[2] - y) / 9)); for (let i = 1; i < n; i++) out.push([lerp(x, c[1], i / n), lerp(y, c[2], i / n)]); }
      x = c[1]; y = c[2]; out.push([x, y]);
    } else if (c[0] === 'Q') { const n = 9; for (let i = 1; i <= n; i++) { const k = i / n, a = (1 - k) ** 2, b = 2 * k * (1 - k), d = k * k; out.push([a * x + b * c[1] + d * c[3], a * y + b * c[2] + d * c[4]]); } x = c[3]; y = c[4]; } else if (c[0] === 'C') { const n = 14; for (let i = 1; i <= n; i++) { const k = i / n, q = 1 - k; out.push([q * q * q * x + 3 * q * q * k * c[1] + 3 * q * k * k * c[3] + k * k * k * c[5], q * q * q * y + 3 * q * q * k * c[2] + 3 * q * k * k * c[4] + k * k * k * c[6]]); } x = c[5]; y = c[6]; }
  }
  return out;
}
const ell = (cx, cy, rx, ry, n = 40, rot = 0) => Array.from({ length: n }, (_, i) => { const a = i / n * TAU, X = Math.cos(a) * rx, Y = Math.sin(a) * ry; return [cx + X * Math.cos(rot) - Y * Math.sin(rot), cy + X * Math.sin(rot) + Y * Math.cos(rot)]; });
const wob = (pts, amp, seed) => amp ? pts.map((p, i) => [p[0] + noise1(i * 0.55, seed) * amp, p[1] + noise1(i * 0.55 + 90, seed + 3) * amp]) : pts;
function trace(c, pts, closed = true) { c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1]); if (closed) c.closePath(); }
function fill(c, pts, col) { trace(c, pts); c.fillStyle = col; c.fill(); }
// 手绘墨线：主线 + 一道更细、略偏移的复描线
function ink(c, pts, w, col, seed = 1, closed = true, amp = 0.8) {
  c.strokeStyle = col; c.lineJoin = 'round'; c.lineCap = 'round';
  trace(c, wob(pts, amp, seed), closed); c.lineWidth = w; c.stroke();
  trace(c, wob(pts, amp * 1.7, seed + 11), closed); c.lineWidth = w * 0.45; c.stroke();
}
// 一笔蜡笔：数根平行细线，带断续
function crayonStroke(c, x, y, ang, len, w, col, alpha, r) {
  const ca = Math.cos(ang), sa = Math.sin(ang); c.strokeStyle = col; c.lineCap = 'round';
  const n = Math.max(2, Math.round(w / 2));
  for (let i = 0; i < n; i++) {
    const o = (i / (n - 1) - 0.5) * w, a = (r() - 0.5) * len * 0.35, b = len + (r() - 0.5) * len * 0.35, bow = (r() - .5) * w * .5;
    c.globalAlpha = alpha * (0.45 + r() * 0.55); c.lineWidth = w / n * (0.9 + r() * 0.9);
    c.beginPath(); c.moveTo(x + ca * a - sa * o, y + sa * a + ca * o); c.quadraticCurveTo(x + ca * (a + b) / 2 - sa * (o + bow), y + sa * (a + b) / 2 + ca * (o + bow), x + ca * b - sa * o, y + sa * b + ca * o); c.stroke();
  }
  c.globalAlpha = 1;
}
function scribble(c, box, n, o) { // box=[x0,y0,x1,y1]
  const r = rng(o.seed || 1);
  for (let i = 0; i < n; i++) crayonStroke(c, lerp(box[0], box[2], r()), lerp(box[1], box[3], r()), o.ang + (r() - 0.5) * (o.spread ?? 0.3), (o.len || 40) * (0.5 + r()), (o.w || 7) * (0.6 + r() * 0.7), o.cols[Math.floor(r() * o.cols.length)], (o.alpha ?? 0.5) * (0.5 + r() * 0.5), r);
}
// 纹理图案
const mk = (w, h) => createCanvas(w, h);
function grainPat(size, n, col, aMin, aMax, seed, rad = 0.6) { const cv = mk(size, size), c = cv.getContext('2d'), r = rng(seed); for (let i = 0; i < n; i++) { c.globalAlpha = lerp(aMin, aMax, r()); c.fillStyle = col; c.beginPath(); c.arc(r() * size, r() * size, rad * (0.5 + r()), 0, TAU); c.fill(); } return c.createPattern(cv, 'repeat'); }
const PAT = {
  hair: grainPat(160, 2600, '#9a7a60', 0.10, 0.45, 5, 0.55),
  cloth: grainPat(160, 1800, '#8b7355', 0.04, 0.16, 6, 0.8),
  skin: grainPat(160, 500, '#e08f78', 0.02, 0.06, 7, 2.6),
  light: grainPat(160, 1500, '#ffffff', 0.08, 0.35, 8, 0.6),
};
const beats = [0.09, 0.81, 1.67, 2.46, 3.13, 3.83, 4.5, 5.32, 5.99, 6.8, 7.45, 8.13, 9.01, 9.78, 10.45, 11.12, 11.77, 12.47, 13.14, 13.82, 14.44, 15.14, 15.79, 16.49, 17.14, 17.81, 18.46, 19.13, 19.83, 20.48, 21.15, 21.8, 22.48, 23.13, 23.8, 24.5, 25.15, 25.82, 26.49, 27.26, 27.98, 28.65, 29.37, 30.14, 30.81, 31.49, 32.18, 32.86, 33.51, 34.13, 34.83, 35.48, 36.18, 36.8, 37.48, 38.15, 38.8, 39.47, 40.12, 40.8, 41.47, 42.14, 42.84, 43.49, 44.14, 44.84, 45.49, 46.14, 46.83, 47.48, 48.13, 48.79, 49.48, 50.13, 50.81, 51.48, 52.15, 52.83, 53.5, 54.15, 54.8, 55.45, 56.12, 56.82, 57.49, 58.1, 58.68, 59.3, 60.12, 60.81, 61.51, 62.16, 62.81, 63.51, 64.2, 64.83, 65.5, 66.15, 66.8, 67.48, 68.15, 68.82, 69.45, 70.12, 70.8, 71.49, 72.14, 72.82, 73.49, 74.12, 74.81, 75.49, 76.14, 76.77, 77.48, 78.16, 78.83, 79.51, 80.18, 80.85, 81.48, 82.15, 82.83, 83.5, 84.17, 84.82, 85.5, 86.17, 86.82, 87.47, 88.12, 88.82, 89.49, 90.16, 90.81, 91.49, 92.14, 92.81, 93.48, 94.16, 94.81, 95.48, 96.15, 96.83];
// 97s 后检测不到节拍，按 0.672s 周期外推
while (beats[beats.length - 1] < 116) beats.push(beats[beats.length - 1] + 0.672);
const pulse = (t, k = 5) => { let b = -9; for (const x of beats) { if (x > t) break; b = x; } return Math.exp(-(t - b) * k); };
const beatPhase = (t) => { for (let i = 0; i < beats.length - 1; i++) if (t < beats[i + 1]) return i + clamp((t - beats[i]) / (beats[i + 1] - beats[i])); return beats.length; };
// 自然眨眼：不等间隔，闭合快、张开慢
function blink(t, seed = 1) { let a = hash(seed) * 1.5 + 0.6, i = 0; while (a < t) { const d = t - a; if (d < 0.2) return d < 0.07 ? d / 0.07 : 1 - (d - 0.07) / 0.13; a += 1.7 + hash(seed + ++i) * 2.1; } return 0; }
// 离屏画布池
const pool = []; const grab = (w = W, h = H) => { const i = pool.findIndex((p) => p.width === w && p.height === h); const cv = i >= 0 ? pool.splice(i, 1)[0] : mk(w, h); const c = cv.getContext('2d'); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.filter = 'none'; c.clearRect(0, 0, w, h); return [cv, c]; }; const free = (cv) => pool.push(cv);
function heart(c, x, y, s, col, line, rot = 0, a = 1) { c.save(); c.globalAlpha *= a; c.translate(x, y); c.rotate(rot); c.scale(s, s); const p = flat([['M', 0, 9], ['C', -16, -2, -11, -14, -5, -13], ['Q', -1, -12, 0, -7], ['Q', 1, -12, 5, -13], ['C', 11, -14, 16, -2, 0, 9]]); fill(c, p, col); c.fillStyle = 'rgba(255,255,255,.45)'; c.beginPath(); c.ellipse(-5, -7.5, 2.4, 1.6, -.6, 0, TAU); c.fill(); if (line) ink(c, p, 1.5, line, 3, true, .25); c.restore(); }
module.exports = { createCanvas, mk, W, H, FPS, TOTAL, TAU, rng, hash, noise1, clamp, lerp, prog, E, tw, keys, hex, mix, rgba, flat, ell, wob, trace, fill, ink, crayonStroke, scribble, PAT, beats, pulse, beatPhase, blink, grab, free, heart, Path2D };
