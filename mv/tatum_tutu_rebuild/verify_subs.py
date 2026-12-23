"""从成片和原片分别解码，逐句实测字幕出现/消失帧并对比。用法：python verify_subs.py <成片> <原片>"""
import cv2, sys, json, os, numpy as np
here = os.path.dirname(os.path.abspath(__file__)); subs = json.load(open(os.path.join(here, 'src/subs.json')))
def bands(p):
    cap = cv2.VideoCapture(p); L = []
    while True:
        ok, f = cap.read()
        if not ok: return L
        s = f[948:1020, 400:1520].astype(np.int16); hi = s.min(2) > 205; b, r = s[:, :, 0], s[:, :, 2]
        br = (r > 70) & (r < 165) & (r - b > 40); L.append(np.packbits(hi & (cv2.dilate(br.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)))
def spans(L):
    out = []
    for s in subs:  # 以该句中段的稳定字形为模板，看每帧与模板的重合度
        a, b = round(s['a'] * 30), round(s['b'] * 30); mid = range(a + 18, b - 10); T = np.unpackbits(np.array([L[i] for i in mid]), axis=1).mean(0) > .8; n = max(1, T.sum())
        ov = [(np.unpackbits(L[i]).astype(bool) & T).sum() / n for i in range(max(0, a - 20), min(len(L), b + 20))]; on = [i for i, v in enumerate(ov) if v > .5]; o = max(0, a - 20); out.append((o + on[0], o + on[-1] + 1, int(n)))
    return out
N, O = spans(bands(sys.argv[1])), spans(bands(sys.argv[2])); R = []
for s, n, o in zip(subs, N, O): R.append(dict(text=s['text'], new=[round(n[0] / 30, 2), round(n[1] / 30, 2)], orig=[round(o[0] / 30, 2), round(o[1] / 30, 2)], d_in=n[0] - o[0], d_out=n[1] - o[1])); print(R[-1]['d_in'], R[-1]['d_out'], R[-1]['new'], R[-1]['orig'], n[2], o[2], s['text'])
json.dump(R, open(os.path.join(here, 'out/verify_subs.json'), 'w'), ensure_ascii=False, indent=1)
