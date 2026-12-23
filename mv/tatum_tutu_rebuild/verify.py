"""从成片解码自检：规格、总帧数、音轨一致性、硬切点、字幕起止、黑帧/冻结帧、关键帧拼图。
用法：python verify.py <成片.mp4> <原片.mp4> <ffmpeg 路径>"""
import sys, json, subprocess, hashlib, re, numpy as np, cv2, os
new, org, ff = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, 'out'); R = {}
def info(p):
    e = subprocess.run([ff, '-i', p], capture_output=True, text=True).stderr
    return dict(duration=re.search(r'Duration: ([\d:.]+)', e)[1], video=re.search(r'Video: (.+)', e)[1], audio=re.search(r'Audio: (.+)', e)[1], bytes=os.path.getsize(p))
R['new'], R['orig'] = info(new), info(org)
amd5 = lambda p: hashlib.md5(subprocess.run([ff, '-v', 'error', '-i', p, '-map', '0:a', '-c', 'copy', '-f', 'adts', '-'], capture_output=True).stdout).hexdigest()
R['audio_identical'] = amd5(new) == amd5(org)
def scan(p, keys=False):
    cap = cv2.VideoCapture(p); fps = cap.get(5); size = (int(cap.get(3)), int(cap.get(4))); th = []; sb = []; K = {}; n = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        th.append(cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.int16)); s = cv2.resize(f[940:1030, 300:1620], (660, 45), interpolation=cv2.INTER_AREA).astype(np.int16)
        hi = s.min(2) > 218; br = (s[:, :, 2] > 75) & (s[:, :, 2] < 155) & (s[:, :, 2] - s[:, :, 0] > 45); near = cv2.dilate(br.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; sb.append(int((hi & near).sum()))
        if keys and (n % 60 == 0 or n == 3449): K[n] = cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA)
        n += 1
    return fps, size, n, np.array(th), np.array(sb), K
fps, size, n, T, S, K = scan(new, True); fo, so, no, To, So, _ = scan(org)
R.update(fps=fps, size=size, frames=n, orig_frames=no, orig_fps=fo, orig_size=so)
d = np.abs(np.diff(T, axis=0)).mean((1, 2, 3)); do = np.abs(np.diff(To, axis=0)).mean((1, 2, 3))
CUT = [268, 612, 694, 904, 1095, 1155, 1215, 1808, 2068, 2376, 2522, 2850]
def is_cut(d, c): w = np.r_[d[c - 6:c - 1], d[c:c + 5]]; return float(d[c - 1]), float(d[c - 1] / max(np.median(w), .05))
R['cuts'] = {c: dict(new=[round(x, 1) for x in is_cut(d, c)], orig=[round(x, 1) for x in is_cut(do, c)]) for c in CUT}
R['cuts_ok'] = all(v['new'][1] > 4 and v['new'][0] > 5 for v in R['cuts'].values())
med = np.array([np.median(np.r_[d[max(0, i - 6):i], d[i + 1:i + 7]]) for i in range(len(d))]); R['unexpected_jumps'] = [int(i + 1) for i in range(len(d)) if d[i] > 6 and d[i] > 5 * max(med[i], .3) and i + 1 not in CUT]
iris = [(192, 215), (354, 368), (993, 1008), (1353, 1368)]  # 圆形扩散转场，快速但不是硬切
R['jumps_inside_iris'] = [i for i in R['unexpected_jumps'] if any(a <= i <= b for a, b in iris)]; R['unexpected_jumps'] = [i for i in R['unexpected_jumps'] if i not in R['jumps_inside_iris']]
R['frozen_pairs'] = int((d < 1e-6).sum()); R['darkest_mean'] = float(T.mean((1, 2, 3)).min())
subs = json.load(open(os.path.join(here, 'src/subs.json'))); bad = []
for s in subs:
    a, b = round(s['a'] * 30), round(s['b'] * 30); mid = S[a + 14:b - 8]
    if np.median(mid) < 60: bad.append((s['text'], int(np.median(mid))))
R['subs'] = len(subs); R['subs_missing'] = bad; gap = S[int(50 * 30):int(56.8 * 30)]; R['gap_no_subtitle_max'] = int(gap.max())
json.dump(R, open(os.path.join(out, 'verify.json'), 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False, indent=1))
ks = sorted(K); cols = 6; rows = -(-len(ks) // cols); H = np.full((rows * 296, cols * 480, 3), 245, np.uint8)
for i, k in enumerate(ks):
    y, x = i // cols * 296, i % cols * 480; H[y:y + 270, x:x + 480] = K[k]; cv2.putText(H, f'{k / 30:06.2f}s  f{k}', (x + 8, y + 289), 0, .55, (60, 40, 30), 1, cv2.LINE_AA)
cv2.imwrite(os.path.join(out, 'keyframes_every_2s.jpg'), H, [1, 90])
