// 角色：男孩 / 长发女孩。局部坐标以头心为原点，发宽约 200，脚底约 y=293
const U = require('./util'); const { flat, ell, wob, fill, ink, trace, PAT, mix, lerp, clamp, TAU, blink, grab, free, rgba } = U;
const BASE = { line: '#2a1a12', hair: '#2b1c14', hairHi: '#6b4632', skin: '#fde2d1', skinG: '#fdebda', blush: '#f29a90', scarf: '#86b2ec', scarfD: '#6493d6', scarfL: '#bcd8fa', coat: '#f8f3ea', coatD: '#dcd3c6', pants: '#dfd0b6', pantsD: '#c4b194', pantsL: '#f3e8d3', shoe: '#3a241b' };
function palette(o) {
  if (o.sil) { const p = {}; for (const k in BASE) p[k] = mix(BASE[k], o.sil[0], o.sil[1]); return p; }
  if (o.tint) { const p = {}; for (const k in BASE) p[k] = mix(BASE[k], o.tint[0], o.tint[1]); return p; }
  return BASE;
}
function tex(c, pts, pat, a = 1) { c.save(); c.globalAlpha *= a; trace(c, pts); c.fillStyle = pat; c.fill(); c.restore(); }
function strokeCurve(c, cmds, w, col, sd, amp = .5) { ink(c, flat(cmds), w, col, sd, false, amp); }

function person(c, o) {
  const P = palette(o), G = !!o.ghost, t = o.t || 0, girl = o.kind === 'girl';
  const boil = (o.seed || 1) * 7 + Math.floor(t * 6) % 3, LW = o.lw || 4.3;
  const L = (pts, w = LW, closed = true, sd = 0, col = P.line, amp = .8) => ink(c, pts, w, col, boil + sd, closed, amp);
  const F = (pts, col, pat, a = 1) => { fill(c, pts, col); if (pat && !G && !o.sil) tex(c, pts, pat, a); };
  const pose = o.pose || 'stand', view = o.view || 'front';
  const breath = Math.sin(t * 1.9 + (o.seed || 0)) * 1.6;
  const wk = o.walk; const wkS = wk === undefined ? 0 : Math.sin(wk), bob = wk === undefined ? 0 : -Math.abs(Math.cos(wk)) * 6 + 3;
  const wind = o.wind || 0, hs = (o.hairSway || 0) + Math.sin(t * 1.7 + (o.seed || 0)) * .9;
  c.save(); c.translate(o.x, o.y); c.scale(o.s * (o.flip ? -1 : 1), o.s);
  if (o.shadow !== 0 && pose !== 'sit' && !G) { c.save(); c.globalAlpha *= o.shadow ?? .22; c.fillStyle = o.shadowCol || '#3c4a1e'; const sy = pose === 'crouch' ? 252 : 290; c.beginPath(); c.ellipse(6, sy, 118, 17, 0, 0, TAU); c.fill(); c.globalAlpha *= .6; c.beginPath(); c.ellipse(6, sy, 84, 11, 0, 0, TAU); c.fill(); c.restore(); }
  if (o.sq) { c.translate(0, 290); c.scale(1 + o.sq, 1 - o.sq); c.translate(0, -290); }
  if (o.lean || wk !== undefined) { c.translate(0, 280); c.rotate((o.lean || 0) + wkS * .035); c.translate(0, -280); }
  c.translate(0, bob);
  const shoulderY = 152 + breath * .3;

  // ===== 手臂 =====
  const arm = (side, hx, hy, bend = 0, behind) => {
    const sx = side * 88, sy = shoulderY, mx = (sx + hx) / 2 + side * (12 + bend), my = (sy + hy) / 2 + (o.elbow || 0);
    const pts = wob(flat([['M', sx, sy], ['Q', mx, my, hx, hy]]), .6, boil + side);
    c.lineCap = 'round'; c.lineJoin = 'round';
    if (!G) { trace(c, pts, false); c.strokeStyle = P.line; c.lineWidth = 25; c.stroke(); trace(c, pts, false); c.strokeStyle = P.coat; c.lineWidth = 16.5; c.stroke(); c.save(); c.globalAlpha *= .6; trace(c, pts.map((p) => [p[0] - side * -3.6, p[1] + 1]), false); c.strokeStyle = P.coatD; c.lineWidth = 4; c.stroke(); c.restore(); } else { trace(c, pts, false); c.strokeStyle = P.line; c.lineWidth = 5; c.stroke(); }
    const a = Math.atan2(hy - my, hx - mx); const hp = ell(hx + Math.cos(a) * 6, hy + Math.sin(a) * 6, 14.5, 12.5, 22, a);
    F(hp, girl ? P.skinG : P.skin, PAT.skin); L(hp, LW * .85, true, 5);
    // 拇指小弧，增加手部细节
    if (!G) strokeCurve(c, [['M', hx + Math.cos(a) * 10 - Math.sin(a) * 4, hy + Math.sin(a) * 10 + Math.cos(a) * 4], ['Q', hx + Math.cos(a) * 14, hy + Math.sin(a) * 14, hx + Math.cos(a) * 15 + Math.sin(a) * 5, hy + Math.sin(a) * 15 - Math.cos(a) * 5]], 1.7, P.line, boil, .2);
    if (o.hold && side === (o.holdSide || 1)) { c.save(); c.translate(hx + 8, hy - 2); o.hold(c); c.restore(); }
  };
  const armSwing = wkS * 10;
  const rest = pose === 'sit' ? [[-116, 296], [104, 296]] : pose === 'crouch' ? [[-108, 236], [100, 236]] : [[-116 - Math.abs(armSwing) * .2, 208 - armSwing * .7], [114 + Math.abs(armSwing) * .2, 208 + armSwing * .7]];
  const hl = o.handL || rest[0], hr = o.handR || rest[1];
  const armsFront = o.armsFront;

  // ===== 腿 =====
  const drawStandLegs = () => {
    for (const sd of [-1, 1]) {
      const ph = wk === undefined ? 0 : Math.max(0, sd * Math.sin(wk)), lift = ph * 17, x = sd < 0 ? -38 : 24;
      const leg = flat([['M', x - 26, 208], ['L', x - 25, 280 - lift], ['L', x + 25, 280 - lift], ['L', x + 27, 208]]);
      const sh = flat([['M', x - 29, 283 - lift], ['Q', x - 29, 270 - lift, x, 270 - lift], ['Q', x + 29, 270 - lift, x + 29, 283 - lift], ['Q', x + 26, 294 - lift, x, 294 - lift], ['Q', x - 26, 294 - lift, x - 29, 283 - lift]]);
      F(sh, P.shoe, PAT.hair, .7); L(sh, LW * .8, true, 8);
      F(leg, P.pants, PAT.cloth); if (!G) { c.save(); c.globalAlpha *= .6; fill(c, flat([['M', x + 12, 210], ['L', x + 12, 278 - lift], ['L', x + 24, 278 - lift], ['L', x + 26, 210]]), P.pantsD); c.globalAlpha *= .7; strokeCurve(c, [['M', x - 18, 268 - lift], ['Q', x, 272 - lift, x + 18, 268 - lift]], 1.8, P.pantsD, boil); c.restore(); }
      L(leg, LW * .85, true, 9);
      if (!G) { c.save(); c.globalAlpha *= .5; strokeCurve(c, [['M', x - 18, 276 - lift + 2], ['Q', x - 8, 273 - lift, x + 4, 275 - lift]], 2.2, P.hairHi, boil); c.restore(); }
    }
  };
  const drawSitLegs = () => {
    const y0 = o.kneeY || 0, sw = o.legSwing || 0;
    for (const sd of [-1, 1]) {
      const x = sd < 0 ? -50 : 38, fx = x + sw * (sd < 0 ? 5 : 4), fy = 318 + y0 + Math.abs(sw) * -2;
      const sh = flat([['M', fx - 36, fy], ['Q', fx - 36, fy - 15, fx, fy - 15], ['Q', fx + 36, fy - 15, fx + 36, fy], ['Q', fx + 32, fy + 13, fx, fy + 13], ['Q', fx - 32, fy + 13, fx - 36, fy]]);
      F(sh, P.shoe, PAT.hair, .7); L(sh, LW * .85, true, 8);
      const shin = flat([['M', x - 40, 222 + y0], ['L', fx - 37, 308 + y0], ['Q', fx, 313 + y0, fx + 37, 308 + y0], ['L', x + 40, 222 + y0]]);
      F(shin, P.pants, PAT.cloth); if (!G) { c.save(); c.globalAlpha *= .55; fill(c, flat([['M', x - 34, 250 + y0], ['L', fx - 31, 305 + y0], ['L', fx - 19, 306 + y0], ['L', x - 20, 258 + y0]]), P.pantsD); c.restore(); }
      L(shin, LW * .9, true, 9);
      const kn = ell(x, 220 + y0, 44, 43, 34); F(kn, P.pants, PAT.cloth);
      if (!G) { c.save(); const g = c.createRadialGradient(x + 6, 206 + y0, 2, x + 2, 216 + y0, 34); g.addColorStop(0, P.pantsL); g.addColorStop(.55, rgba(P.pantsL, .7)); g.addColorStop(1, rgba(P.pantsL, 0)); c.fillStyle = g; c.beginPath(); c.arc(x + 2, 214 + y0, 36, 0, TAU); c.fill(); c.globalAlpha *= .5; strokeCurve(c, [['M', x - 30, 243 + y0], ['Q', x, 262 + y0, x + 30, 242 + y0]], 3, P.pantsD, boil); c.restore(); }
      L(kn, LW * .9, true, 10);
    }
  };

  // ===== 外套 =====
  const drawCoat = () => {
    let pts;
    if (pose === 'sit') pts = flat([['M', -96, 140], ['Q', -110, 225, -108, 300], ['L', 96, 300], ['Q', 100, 225, 100, 140]]);
    else if (pose === 'crouch') pts = flat([['M', -92, 140], ['Q', -118, 200, -116, 240], ['Q', 0, 254, 112, 240], ['Q', 114, 200, 96, 140]]);
    else { const w = wind * 8; pts = flat([['M', -92, 142], ['Q', -106, 185, -117 + w, 219], ['Q', -60 + w, 232, 0 + w, 230], ['Q', 60 + w, 232, 115 + w * 1.4, 219], ['Q', 106, 185, 96, 142]]); }
    F(pts, P.coat, PAT.cloth);
    if (!G) {
      const b = pose === 'sit' ? 296 : pose === 'crouch' ? 240 : 222;
      c.save(); c.globalAlpha *= .55; fill(c, flat([['M', -88, 160], ['L', -98, b - 4], ['L', -72, b], ['L', -70, 160]]), P.coatD); fill(c, flat([['M', 92, 160], ['L', 102, b - 4], ['L', 84, b], ['L', 78, 160]]), P.coatD); c.restore();
      if (pose === 'stand') { c.save(); c.globalAlpha *= .75; strokeCurve(c, [['M', -108, 211], ['Q', 0, 224, 107, 211]], 1.8, P.coatD, boil);
        if (view === 'front') { strokeCurve(c, [['M', 2, 170], ['L', 3, 226]], 2, P.coatD, boil); for (const y of [184, 205]) { c.fillStyle = '#b98d5e'; c.beginPath(); c.ellipse(-7, y, 4, 3, 0, 0, TAU); c.fill(); } strokeCurve(c, [['M', -72, 196], ['L', -44, 200]], 2.2, P.coatD, boil); strokeCurve(c, [['M', 46, 200], ['L', 74, 196]], 2.2, P.coatD, boil); } else strokeCurve(c, [['M', 0, 172], ['Q', 2, 200, 0, 228]], 2.2, P.coatD, boil); c.restore(); }
    }
    L(pts, LW, true, 2);
  };

  // ===== 围巾 =====
  const drawScarf = () => {
    const b = breath * .5;
    if (!G) { c.fillStyle = P.scarfD; c.beginPath(); c.ellipse(3, 84, 82, 20, 0, 0, TAU); c.fill(); }
    if (wind > .05 || view === 'back') { // 围巾尾：背影结 / 风中飘动
      const n = 9, tl = [], tr = [], sx = view === 'back' ? 30 : 88, sy = view === 'back' ? 140 : 128, len = view === 'back' ? 74 : 104;
      for (let i = 0; i <= n; i++) { const k = i / n, fl = Math.sin(t * 7 - k * 4.2) * 9 * k * wind, ang = lerp(Math.PI / 2, .12, clamp(wind)); const X = sx + Math.cos(ang) * len * k, Y = sy + Math.sin(ang) * len * k + fl + (view === 'back' ? Math.sin(t * 2 - k * 2) * 2 * k : 0); const nx = -Math.sin(ang), ny = Math.cos(ang), w = 13 + k * 4; tl.push([X + nx * w, Y + ny * w]); tr.unshift([X - nx * w, Y - ny * w]); }
      const pts = tl.concat(tr); F(pts, P.scarf, PAT.light, .6); L(pts, LW * .85, true, 4);
      if (!G) { const a = tl[n], z = tr[0], dx = tl[n][0] - tl[n - 1][0], dy = tl[n][1] - tl[n - 1][1]; for (let i = 0; i <= 5; i++) { const px = lerp(a[0], z[0], i / 5), py = lerp(a[1], z[1], i / 5); strokeCurve(c, [['M', px, py], ['L', px + dx * 1.1, py + dy * 1.1]], 2.6, P.scarfD, boil + i, .3); } }
    }
    const pts = flat([['M', -89, 69 - b], ['Q', -40, 92, 4, 92], ['Q', 55, 92, 96, 71 - b], ['Q', 105, 100, 102, 126], ['Q', 100, 146, 92, 153], ['Q', 50, 172, 6, 171], ['Q', -45, 170, -87, 151], ['Q', -99, 135, -97, 116], ['Q', -96, 90, -89, 69 - b]]);
    F(pts, P.scarf, PAT.light, .55);
    if (!G) {
      c.save(); trace(c, pts); c.clip();
      c.globalAlpha *= .75; strokeCurve(c, [['M', -72, 94], ['Q', 0, 114, 74, 95]], 7, P.scarfL, boil); strokeCurve(c, [['M', -82, 120], ['Q', 5, 142, 86, 121]], 6.5, P.scarfD, boil);
      c.globalAlpha *= .55; for (let i = -9; i <= 9; i++) { const x = i * 10; strokeCurve(c, [['M', x, 142 - x * x * .0016], ['q'], ['L', x + 1, 170 - x * x * .0022]].filter((k) => k[0] !== 'q'), 2, P.scarfD, boil + i, .3); }
      strokeCurve(c, [['M', -92, 141], ['Q', 5, 164, 95, 142]], 3, P.scarfL, boil); c.restore();
    }
    L(pts, LW, true, 3);
  };

  // ===== 头 =====
  const drawHead = () => {
    c.save(); c.translate(0, 92); c.rotate(o.tilt || 0); c.translate(o.headDx || 0, -92 + (o.headDy || 0) + breath * .55);
    const turn = o.turn || 0;
    if (view === 'back') {
      if (girl) {
        const sw = hs * 1.6 + wkS * 5;
        const pts = flat([['M', -94, -6], ['Q', -96, -96, 0, -96], ['Q', 96, -96, 94, -6], ['Q', 98, 100, 90 + sw, 200], ['Q', 62 + sw, 210, 44 + sw, 203], ['Q', 20 + sw, 213, 0 + sw, 205], ['Q', -24 + sw, 213, -46 + sw, 203], ['Q', -70 + sw, 209, -90 + sw, 199], ['Q', -98, 100, -94, -6]]);
        F(pts, P.hair, PAT.hair); if (!G) { c.save(); c.globalAlpha *= .8; for (let i = -4; i <= 4; i++) { const x = i * 19; strokeCurve(c, [['M', x * .55, -66 + Math.abs(i) * 7], ['Q', x * 1.05, 30, x + sw * .9, 188]], 2.1, P.hairHi, boil + i, .6); } c.globalAlpha *= .8; strokeCurve(c, [['M', -58, -52], ['Q', -24, -82, 22, -78]], 6, '#8a6147', boil); c.restore(); }
        L(pts, LW, true, 6);
      } else {
        const pts = wob(flat([['M', -96, -2], ['Q', -99, -99, 0, -101], ['Q', 99, -99, 96, -2], ['Q', 92, 60, 52, 82], ['L', 40, 76], ['L', 26, 90], ['L', 10, 80], ['L', -6, 92], ['L', -22, 80], ['L', -38, 88], ['L', -52, 78], ['Q', -92, 58, -96, -2]]), 0, 1);
        F(pts, P.hair, PAT.hair); if (!G) { c.save(); strokeCurve(c, [['M', -60, -50], ['Q', -30, -80, 12, -80]], 7, P.hairHi, boil); c.globalAlpha *= .5; for (const [a, b, d, e, f, g] of [[0, -58, -40, -20, -58, 38], [6, -56, 2, 0, -8, 62], [14, -58, 48, -20, 58, 36], [4, -54, 30, 10, 28, 60], [-2, -56, -22, 0, -32, 62]]) strokeCurve(c, [['M', a, b], ['Q', d, e, f, g]], 2, P.hairHi, boil + a, .5); c.restore(); }
        L(pts, LW, true, 6);
      }
      c.restore(); return;
    }
    // 女孩脑后长发
    if (girl) { const bk = flat([['M', -98, -12], ['Q', -100, -84, 0, -84], ['Q', 100, -84, 98, -12], ['L', 100, 92], ['Q', 0, 108, -100, 92]]); F(bk, P.hair, PAT.hair); }
    const face = ell(-2, 2, 85, 85, 46); const skin = girl ? P.skinG : P.skin;
    F(face, skin, PAT.skin);
    if (!G) { c.save(); trace(c, face); c.clip(); c.globalAlpha *= .22; c.fillStyle = '#e6a183'; c.beginPath(); c.ellipse(0, 100, 82, 26, 0, 0, TAU); c.fill(); c.globalAlpha *= 1.2; c.beginPath(); c.ellipse(4, -6, 92, 22, 0, 0, TAU); c.fill(); c.restore(); }
    L(face, LW, true, 1);
    // 腮红：蜡笔斜线
    const bl = o.blush ?? 1; if (!G && !o.sil) for (const sd of [-1, 1]) { const x = sd * 49 + turn * 8 + 1, y = 48; c.save(); c.globalAlpha *= .42 * bl; c.fillStyle = P.blush; c.beginPath(); c.ellipse(x, y, 13.5, 7.5, 0, 0, TAU); c.fill(); c.globalAlpha *= 1.15; for (let i = -1; i <= 1; i++) strokeCurve(c, [['M', x + i * 7 - 2, y + 4], ['L', x + i * 7 + 2.5, y - 4]], 1.8, '#e67f78', boil + i, .2); c.restore(); }
    // 眼睛
    const look = o.look || [0, 0], cl = clamp(o.closed ?? blink(t, (o.seed || 1) * 3.7)), exL = -27 + turn * 11 + look[0], exR = 26 + turn * 11 + look[0], ey = 24 + look[1];
    const sad = o.sad || 0, big = o.big || 0;
    for (const [i, x] of [[-1, exL], [1, exR]]) {
      if (o.sil) continue;
      if (cl > .72) { const d = o.happy ? -7 : 5; strokeCurve(c, [['M', x - 11, ey + 1 + (o.happy ? 3 : 0)], ['Q', x, ey + 1 + d, x + 11, ey + (o.happy ? 4 : 0)]], 4.2, P.line, boil + i, .3); if (!o.happy && !G) { strokeCurve(c, [['M', x + i * 8, ey + 3], ['L', x + i * 12, ey + 6.5]], 2, P.line, boil, .2); } continue; }
      const rx = 6.8 + big * .9, ry = (10.5 - big * 2.2) * (1 - cl * .85); c.save();
      const ep = ell(x, ey, rx, ry, 24); fill(c, ep, G ? P.line : '#17100c');
      if (!G) { c.fillStyle = 'rgba(110,72,48,.55)'; c.beginPath(); c.ellipse(x, ey + ry * .45, rx * .68, ry * .38, 0, 0, TAU); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.ellipse(x + 2.3, ey - ry * .42, 2.5, 2.9 * (1 - cl * .8), 0, 0, TAU); c.fill(); c.globalAlpha *= .85; c.beginPath(); c.arc(x - 2.4, ey + ry * .4, 1.2 + (o.wet || 0) * .8, 0, TAU); c.fill(); if (o.wet) { c.globalAlpha *= o.wet; c.strokeStyle = '#a9d2f5'; c.lineWidth = 3; c.lineCap = 'round'; c.beginPath(); c.arc(x, ey, rx + 1.5, .35, Math.PI - .35); c.stroke(); } } c.restore();
    }
    // 泪
    if (o.tears) for (const T of o.tears) { const x = (T.side < 0 ? exL : exR) + 3 + (T.dx || 0), y = ey + 12 + T.k * 46; c.save(); c.globalAlpha *= T.a ?? 1; if (T.k > .1) { c.globalAlpha *= .5; strokeCurve(c, [['M', x, ey + 12], ['L', x + 1, y]], 4, '#a6d3f7', boil, .2); c.globalAlpha /= .5; } const d = flat([['M', x, y - 11], ['Q', x + 8, y + 1, x + 5.5, y + 6], ['Q', x, y + 11, x - 5.5, y + 6], ['Q', x - 8, y + 1, x, y - 11]]); fill(c, d, '#8cc3f3'); L(d, 1.7, true, 0, '#4f88c4', .2); c.fillStyle = '#fff'; c.beginPath(); c.arc(x - 2, y + 2, 1.6, 0, TAU); c.fill(); c.restore(); }
    // 刘海 / 头发
    if (girl) {
      const sw = hs * .5;
      const pts = flat([['M', -96, -8], ['Q', -99, -83, 0, -83], ['Q', 99, -83, 97, -8], ['Q', 82, -17, 66 + sw, -8], ['Q', 50, -15, 36 + sw, -6], ['Q', 18, -15, 2 + sw, -6], ['Q', -16, -15, -32 + sw, -7], ['Q', -50, -16, -66 + sw, -7], ['Q', -82, -15, -96, -8]]);
      F(pts, P.hair, PAT.hair); if (!G) { strokeCurve(c, [['M', -62, -40], ['Q', -36, -66, 6, -69]], 6, P.hairHi, boil); c.save(); c.globalAlpha *= .3; for (const x of [-50, -18, 16, 48]) strokeCurve(c, [['M', x * .85, -40], ['Q', x * .97, -28, x + sw, -14]], 1.8, P.hairHi, boil + x, .4); c.restore(); } L(pts, LW * .9, true, 7);
    } else {
      const w = hs * 1.1;
      const pts = flat([['M', -97, 24], ['L', -65 + w * .4, 4], ['L', -49 + w, 17], ['L', -28 + w * .4, 1], ['L', -14 + w, 16], ['L', 8 + w * .4, -2], ['L', 27 + w, 14], ['L', 45 + w * .4, 0], ['L', 63 + w, 13], ['L', 74 + w * .4, 0], ['L', 92 + w * .6, 19], ['Q', 102, -5, 99, -22], ['Q', 95, -58, 56, -80], ['Q', 53 + w * .8, -102, 32 + w, -102], ['Q', 13 + w * .5, -102, 4, -91], ['Q', -38, -98, -62, -74], ['Q', -88, -52, -97, -22], ['Q', -101, 0, -97, 24]]);
      F(pts, P.hair, PAT.hair);
      if (!G) { strokeCurve(c, [['M', -58, -50], ['Q', -34, -74, 2, -75]], 6.5, P.hairHi, boil); strokeCurve(c, [['M', 14 + w * .5, -82], ['Q', 28 + w, -92, 46 + w * .7, -84]], 6, P.hairHi, boil + 2); c.save(); c.globalAlpha *= .3; for (const [a, b, e, f, g, h] of [[-46, -30, -56, -14, -56, 4], [-14, -34, -18, -14, -18, 4], [20, -34, 25, -14, 24, 4], [54, -32, 62, -14, 62, 2], [-72, -30, -82, -8, -84, 10], [78, -30, 86, -10, 86, 8]]) strokeCurve(c, [['M', a, b], ['Q', e, f, g + w * .6, h]], 1.9, P.hairHi, boil + a, .4); c.restore(); }
      L(pts, LW, true, 7);
    }
    // 眉（压在刘海之上，和原片一致，内高外低=委屈）
    const br = o.brow ?? 0; if (br > .02 && !G && !o.sil) { c.save(); c.globalAlpha *= clamp(br * 1.6); const u = br * 5, dy = o.browY || 0; for (const [i, x] of [[-1, exL], [1, exR]]) strokeCurve(c, [['M', x + i * 15, ey - 8 + dy], ['Q', x + i * 6, ey - 12 - u * .5 + dy, x - i * 7, ey - 13 - u + dy]], 4.4, P.line, boil, .3); c.restore(); }
    // 皱眉纹
    if (o.frown && !G) { c.save(); c.globalAlpha *= o.frown; for (const x of [-5, 2.5]) strokeCurve(c, [['M', x + turn * 8, 5], ['L', x + .6 + turn * 8, 17]], 3.4, '#c9826c', boil, .2); c.restore(); }
    c.restore();
  };
  // 女孩两侧垂发（在围巾前）
  const drawStrands = () => { if (!girl || view === 'back') return; const dx = (o.headDx || 0) + Math.sin(o.tilt || 0) * 60;
    for (const sd of [-1, 1]) { const sw = hs * 2.4 + dx * .5 + (o.strand || 0), x = sd * 101; const pts = flat([['M', x - 15 + dx * .6, -10], ['L', x + 15 + dx * .6, -10], ['Q', x + 17 + sw * .4, 80, x + 14 + sw, 181], ['L', x + 2 + sw, 176], ['L', x - 12 + sw, 183], ['Q', x - 15 + sw * .4, 80, x - 15 + dx * .6, -10]]); F(pts, P.hair, PAT.hair); if (!G) { c.save(); c.globalAlpha *= .6; strokeCurve(c, [['M', x - 5 + dx * .5, 30], ['Q', x - 4 + sw * .4, 90, x - 3 + sw, 150]], 3, P.hairHi, boil); c.restore(); } L(pts, LW * .9, true, 12); } };

  if (pose === 'stand') drawStandLegs();
  if (pose === 'crouch') { for (const x of [-46, 40]) { const sh = ell(x, 246, 34, 13, 24); F(sh, P.shoe, PAT.hair); L(sh, LW * .8); } }
  if (!armsFront) { if (hl) arm(-1, hl[0], hl[1], o.bendL || 0); if (hr) arm(1, hr[0], hr[1], o.bendR || 0); }
  drawCoat();
  if (pose === 'sit') drawSitLegs();
  if (pose === 'crouch') { for (const x of [-42, 38]) { const kn = ell(x, 214, 36, 32, 28); F(kn, P.pants, PAT.cloth); L(kn, LW * .9); } }
  if (girl && view !== 'back') { drawScarf(); drawHead(); drawStrands(); } else { drawScarf(); if (armsFront) { arm(-1, hl[0], hl[1], o.bendL || 0); arm(1, hr[0], hr[1], o.bendR || 0); } drawHead(); }
  c.restore();
}
// 幽灵/记忆体：离屏描边 → 辉光 → 叠加
const GHOST = { line: '#eef8ff', hair: 'rgba(172,184,194,.36)', skin: 'rgba(240,244,246,.46)', skinG: 'rgba(240,244,246,.46)', scarf: 'rgba(204,222,240,.46)', coat: 'rgba(226,238,248,.30)', pants: 'rgba(222,238,246,.30)', shoe: 'rgba(210,226,234,.4)' };
function ghost(c, o, a = 1) {
  if (a <= .003) return; const [cv, g] = grab(); const m = c.getTransform(); g.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
  const keep = {}; for (const k in GHOST) { keep[k] = BASE[k]; BASE[k] = GHOST[k]; }
  person(g, { ...o, ghost: true, tint: null, sil: null, lw: 6 }); for (const k in keep) BASE[k] = keep[k];
  c.save(); c.setTransform(1, 0, 0, 1, 0, 0);
  const fl = .9 + .1 * Math.sin((o.t || 0) * 5.1) * Math.sin((o.t || 0) * 2.3);
  // 辉光半径跟随角色在画面中的大小；人物内部先挖空，只让光向外溢，内部线条才不会过曝
  const z = Math.max(.35, m.a * (o.s || 1) / 2), [gv, q] = grab(); q.filter = `blur(${22 * z}px)`; q.drawImage(cv, 0, 0); q.globalAlpha = .9; q.filter = `blur(${8 * z}px)`; q.drawImage(cv, 0, 0); q.filter = 'none'; q.globalAlpha = .8; q.globalCompositeOperation = 'destination-out'; q.drawImage(cv, 0, 0); q.globalCompositeOperation = 'source-over';
  c.globalAlpha = a * .85 * fl; c.drawImage(gv, 0, 0); c.globalAlpha = a; c.drawImage(cv, 0, 0); c.globalAlpha = a * .55; c.filter = `blur(${2.5 * z}px)`; c.drawImage(cv, 0, 0); c.filter = 'none'; free(gv);
  c.restore(); free(cv);
}
// 手（特写）：grip 0=张开 1=握拢。原点=手腕，朝 +x 伸出
function hand(c, o) {
  const s = o.s || 1, k = o.grip || 0, sd = Math.floor((o.t || 0) * 6) % 3 + (o.seed || 1); c.save(); c.translate(o.x, o.y); c.rotate(o.rot || 0); c.scale(s, s * (o.flip ? -1 : 1));
  const sk = o.col || BASE.skin, ln = BASE.line; const LW = 4.6;
  const finger = (x, y, len, w, a) => { c.save(); c.translate(x, y); c.rotate(a); const p = flat([['M', 0, -w / 2], ['L', len - w / 2, -w / 2], ['Q', len, -w / 2, len, 0], ['Q', len, w / 2, len - w / 2, w / 2], ['L', 0, w / 2]]); fill(c, p, sk); tex(c, p, PAT.skin); ink(c, p, LW, ln, sd, false, .7); c.save(); c.globalAlpha *= .3; c.fillStyle = '#f0a08c'; c.beginPath(); c.ellipse(len - w * .5, 0, w * .32, w * .28, 0, 0, TAU); c.fill(); c.restore(); if (len > 40) { c.save(); c.globalAlpha *= .5; strokeCurve(c, [['M', len * .5, -w * .22], ['Q', len * .5 + 3, 0, len * .5, w * .22]], 2.2, '#c98b74', sd, .3); c.restore(); } c.restore(); };
  // 拇指
  if (!o.thumbFront || k < .5) finger(26, 38, lerp(62, 48, k), 25, lerp(.95, .35, k));
  const palm = flat([['M', 0, -34], ['Q', 36, -48, 78, -44], ['L', 84, 40], ['Q', 40, 50, 0, 34], ['Q', -10, 0, 0, -34]]);
  if (k < .55) for (let i = 0; i < 4; i++) finger(76, -33 + i * 21.5, lerp([58, 68, 66, 54][i], 30, k * 1.6), 23, (i - 1.5) * .07 * (1 - k));
  fill(c, palm, sk); tex(c, palm, PAT.skin); ink(c, palm, LW, ln, sd, true, .8);
  c.save(); c.globalAlpha *= .3; c.fillStyle = '#f0a08c'; c.beginPath(); c.ellipse(38, 4, 17, 14, 0, 0, TAU); c.fill(); c.restore();
  if (k >= .55) for (let i = 0; i < 4; i++) finger(lerp(74, 44, (k - .55) / .45), -31 + i * 20.5, 44, 22, .04 * (i - 1.5));
  if (o.thumbFront && k >= .5) finger(26, 38, lerp(62, 52, k), 25, lerp(.95, .25, k));
  c.restore();
}
// 袖子（特写）：从原点向 -x 延伸
function sleeve(c, o) {
  c.save(); c.translate(o.x, o.y); c.rotate(o.rot || 0); c.scale(o.s || 1, o.s || 1); const len = o.len || 720, h0 = 50, h1 = o.h1 || 92, sd = Math.floor((o.t || 0) * 6) % 3 + (o.seed || 1);
  const b = flat([['M', -14, -h0], ['Q', -len * .5, -h0 - 22, -len, -h1], ['L', -len, h1], ['Q', -len * .5, h0 + 16, -14, h0]]); fill(c, b, BASE.coat); tex(c, b, PAT.cloth);
  c.save(); trace(c, b); c.clip(); U.scribble(c, [-len, -h1, -20, h1], 46, { seed: 4, ang: .1, len: 46, w: 6, cols: ['#e9dfd0', '#ffffff', '#ddd0bd'], alpha: .5 }); c.globalAlpha = .35; fill(c, flat([['M', -14, h0], ['Q', -len * .5, h0 + 16, -len, h1], ['L', -len, h1 - 34], ['Q', -len * .5, h0 - 16, -14, h0 - 20]]), '#cdbfa9'); c.globalAlpha = .7; for (const [x, d] of [[-90, 14], [-170, 20], [-300, 24]]) strokeCurve(c, [['M', x, -h0 + 8], ['Q', x + d, -10, x + 6, 22]], 3, '#d3c6b3', sd); c.restore(); ink(c, b, 5, BASE.line, sd, true, 1);
  const cu = flat([['M', -26, -h0 - 7], ['L', 6, -h0 - 5], ['Q', 12, 0, 6, h0 + 5], ['L', -26, h0 + 7], ['Q', -19, 0, -26, -h0 - 7]]); fill(c, cu, '#fffaf0'); ink(c, cu, 5, BASE.line, sd + 1, true, .8); c.globalAlpha = .6; for (let y = -40; y <= 40; y += 13) strokeCurve(c, [['M', -17, y], ['L', 0, y]], 2, '#d8cbb8', sd, .3);
  c.restore();
}
module.exports = { person, ghost, hand, sleeve, BASE, strokeCurve, tex };
