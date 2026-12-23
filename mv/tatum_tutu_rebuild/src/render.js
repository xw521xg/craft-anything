// 逐帧合成：node src/render.js frame <n..> | range <from> <to>（range 输出 RGBA 裸流到 stdout）
const fs = require('fs'), path = require('path'); const U = require('./util'); const { mk, W, H, FPS, E, prog, hash, rng, grab, free } = U; const { softIn } = require('./stage');
const SHOTS = [...require('./shots_a'), ...require('./shots_b')], SUBS = require('./subs.json');
const paper = (() => { const cv = mk(512, 512), c = cv.getContext('2d'), d = c.createImageData(512, 512), r = rng(99), base = new Float32Array(512 * 512); for (let i = 0; i < base.length; i++) base[i] = r() - .5; for (let y = 0; y < 512; y++) for (let x = 0; x < 512; x++) { const g = (a, b) => base[((y + b) & 511) * 512 + ((x + a) & 511)], v = 128 + (g(0, 0) * .5 + (g(1, 0) + g(0, 1) + g(1, 1)) * .33 + (g(2, 1) + g(3, 2) + g(-1, 2)) * .2) * 74, i = (y * 512 + x) * 4; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } c.putImageData(d, 0, 0); return cv; })();
const vig = (() => { const cv = mk(W, H), c = cv.getContext('2d'), g = c.createRadialGradient(960, 520, 640, 960, 540, 1180); g.addColorStop(0, 'rgba(90,45,20,0)'); g.addColorStop(1, 'rgba(90,45,20,.26)'); c.fillStyle = g; c.fillRect(0, 0, W, H); return cv; })();
// 字幕逐字排版：中英混排按真实字宽，空格收窄
const SZ = 60, m0 = mk(8, 8).getContext('2d'); m0.font = `${SZ}px KuaiLe`;
const lay = SUBS.map((s) => { let x = 0; const ch = [...s.text].map((k) => { const w = k === ' ' ? 22 : m0.measureText(k).width + 2.2, o = { k, x: x + w / 2 }; x += w; return o; }); return { ...s, ch, w: x }; });
function subtitle(c, t) {
  for (const s of lay) {
    if (t < s.a || t >= s.b) continue; const st = Math.min(.02, .22 / s.ch.length), out = 1 - E.io(prog(t, s.b - .2, s.b)), x0 = 960 - s.w / 2, y = 984;
    c.save(); c.font = `${SZ}px KuaiLe`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
    const it = s.ch.map((q, i) => ({ q, e: prog(t, s.a + i * st, s.a + i * st + .17) })).filter((v) => v.e > 0 && v.q.k !== ' ');
    for (const pass of [0, 1, 2]) for (const { q, e } of it) { const z = .82 + .18 * E.back(e); c.setTransform(z, 0, 0, z, x0 + q.x, y + (1 - E.out(e)) * 14); c.globalAlpha = E.io(e) * out * (pass ? 1 : .34); if (pass < 2) { c.strokeStyle = pass ? '#73401f' : '#2a1208'; c.lineWidth = pass ? 11 : 15; c.strokeText(q.k, 0, pass ? 0 : 5); } else { c.fillStyle = '#fffdf6'; c.fillText(q.k, 0, 0); } }
    c.restore();
  }
}
const reset = (c) => { c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; };
function frame(c, n) {
  const t = n / FPS; reset(c); c.fillStyle = '#f8efdc'; c.fillRect(0, 0, W, H); let i = 0; while (i + 1 < SHOTS.length && t + 1e-6 >= SHOTS[i + 1].a) i++;
  const s = SHOTS[i], k = s.d ? (t - s.a + 1 / FPS) / s.d : 1;
  if (k < 1 && i > 0) { SHOTS[i - 1].draw(c, t); reset(c); if (s.iris) softIn(c, k, (g) => s.draw(g, t)); else { const [cv, g] = grab(); s.draw(g, t); reset(c); c.globalAlpha = E.io(k); c.drawImage(cv, 0, 0); free(cv); } } else s.draw(c, t);
  reset(c); c.drawImage(vig, 0, 0); // 纸纹颗粒：每 5 帧换相位，像手绘定格
  const p = Math.floor(n / 5), ox = Math.floor(hash(p) * 512), oy = Math.floor(hash(p + 9) * 512); c.globalCompositeOperation = 'soft-light'; c.globalAlpha = .34; for (let y = -oy; y < H; y += 512) for (let x = -ox; x < W; x += 512) c.drawImage(paper, x, y); reset(c); subtitle(c, t); reset(c);
}
async function main() {
  const cv = mk(W, H), c = cv.getContext('2d'), a = process.argv;
  if (a[2] === 'frame') for (const n of a.slice(3)) { frame(c, +n); fs.writeFileSync(path.join(__dirname, `../out/f${String(n).padStart(4, '0')}.jpg`), cv.toBuffer('image/jpeg', 92)); }
  else for (let n = +a[3]; n < +a[4]; n++) {
    await new Promise((r) => setImmediate(r)); // 让出事件循环，否则 canvas.data() 的原生内存不会回收，会吃满内存
    frame(c, n); const b = cv.data(); if (!process.stdout.write(Buffer.from(b))) await new Promise((r) => process.stdout.once('drain', r));
    if (n % 60 === 0) process.stderr.write(`[${a[3]}-${a[4]}] ${n} ${(process.memoryUsage().rss / 1e6) | 0}MB\n`);
  }
}
if (require.main === module) main();
module.exports = { frame, SHOTS };
