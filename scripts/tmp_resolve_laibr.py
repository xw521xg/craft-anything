#!/usr/bin/env python3
import json, os, re, subprocess, sys, time, traceback
from pathlib import Path
import requests

VID = "7719086406894669071"
SHORT = "https://v.douyin.com/ioyXFJT8oAI/"
FULL = f"https://www.douyin.com/video/{VID}"
OUT = Path("douyin-resolve")
OUT.mkdir(exist_ok=True)
LOG = OUT / "attempts.log"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(s + "\n")

def dump(name, obj):
    p = OUT / name
    if isinstance(obj, (dict, list)):
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        p.write_text(str(obj), encoding="utf-8")

def find_urls(obj, depth=0):
    out = []
    if depth > 12:
        return out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("url_list", "play_addr", "download_addr", "video_url", "source_video_url", "download_url", "play_url", "url", "src", "play_addr_h264", "main_url", "source_url") and isinstance(v, str) and v.startswith("http"):
                out.append(v)
            out.extend(find_urls(v, depth + 1))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(find_urls(v, depth + 1))
    return out

def probe(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", str(path)], capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout)
    except Exception as e:
        log("ffprobe err", e)
        return {}

def verify_and_save(url, tag):
    if not url or not url.startswith("http"):
        return False
    log(f"[{tag}] trying download: {url[:220]}")
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Referer": "https://www.douyin.com/"}, timeout=120, stream=True)
        log(f"[{tag}] status={r.status_code} ct={r.headers.get('content-type')} len={r.headers.get('content-length')}")
        if r.status_code not in (200, 206):
            return False
        tmp = OUT / f"cand_{tag}.mp4"
        n = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1024 * 256):
                if chunk:
                    f.write(chunk)
                    n += len(chunk)
        log(f"[{tag}] wrote {n} bytes")
        if n < 300000:
            return False
        p = probe(tmp)
        v = next((s for s in p.get("streams", []) if s.get("codec_type") == "video" and s.get("width")), None)
        a = next((s for s in p.get("streams", []) if s.get("codec_type") == "audio"), None)
        dur = float(p.get("format", {}).get("duration") or 0)
        log(f"[{tag}] PROBE video={bool(v)} {v.get('width') if v else None}x{v.get('height') if v else None} audio={bool(a)} dur={dur}")
        if not v:
            return False
        dump(f"probe_{tag}.json", p)
        # Copy to final if not already set; prefer matching duration ~429s and having audio
        final = OUT / "laibr_video.mp4"
        good = (410 < dur < 450) or "圣诞" in tag
        if good and (not final.exists() or final.stat().st_size < n):
            tmp.replace(final)
            dump("chosen.json", {"tag": tag, "url": url, "size": n, "probe": p})
            log(f"[{tag}] SAVED AS FINAL {final}")
            return True
        return False
    except Exception as e:
        log(f"[{tag}] download error: {e}")
        return False

def get(url, name, timeout=30, **kw):
    try:
        log(f"GET {name}: {url[:200]}")
        r = requests.get(url, headers={"User-Agent": UA, **kw.pop("headers", {})}, timeout=timeout, **kw)
        log(f"  -> {r.status_code} ct={r.headers.get('content-type')} len={len(r.content)}")
        dump(f"resp_{name}.txt", r.text[:2000000])
        try:
            return r.json()
        except Exception:
            return None
    except Exception as e:
        log(f"  ERR {e}")
        return None

def post(url, payload, name, timeout=60, **kw):
    try:
        log(f"POST {name}: {url} payload={json.dumps(payload, ensure_ascii=False)[:200]}")
        r = requests.post(url, json=payload, headers={"User-Agent": UA, **kw.pop("headers", {})}, timeout=timeout, **kw)
        log(f"  -> {r.status_code} ct={r.headers.get('content-type')} len={len(r.content)}")
        dump(f"resp_{name}.txt", r.text[:2000000])
        try:
            return r.json()
        except Exception:
            return None
    except Exception as e:
        log(f"  ERR {e}")
        return None

def process(name, obj):
    if obj is None:
        return False
    s = json.dumps(obj, ensure_ascii=False)
    log(f"[{name}] snippet: {s[:500]}")
    urls = find_urls(obj)
    log(f"[{name}] found {len(urls)} urls")
    ok = False
    for i, u in enumerate(urls[:12]):
        if any(b in u.lower() for b in [".flv", "effectcdn", "byteeffect", "uuu_265", "/uuu.mp4"]):
            continue
        u = u.replace("playwm", "play")
        if verify_and_save(u, f"{name}_{i}"):
            ok = True
            break
    return ok

def main():
    log("=== START", time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()), "VID=", VID)

    # 1. third-party public parsers (GET)
    gets = [
        ("api_douyin_wtf", f"https://api.douyin.wtf/api?url={FULL}&minimal=false"),
        ("tikwm", f"https://www.tikwm.com/api/?url={FULL}"),
        ("vvhan", f"https://api.vvhan.com/api/douyin?url={FULL}"),
        ("pearktrue", f"https://api.pearktrue.cn/api/douyin/?url={FULL}"),
        ("oioweb", f"https://api.oioweb.cn/api/common/DouyinVideo?url={FULL}"),
        ("tenapi", f"https://tenapi.cn/v2/douyin?url={FULL}"),
        ("zacao_get", f"https://video.zacao.top/api/parse?text={SHORT}"),
        ("dyxhs", f"https://dyxhsdownloader.com/api/download?source={SHORT}&kind=video", {"allow_redirects": False}),
    ]
    for item in gets:
        name, url = item[0], item[1]
        kw = item[2] if len(item) > 2 else {}
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=35, **kw)
            log(f"GET {name}: {url[:160]} -> {r.status_code} ct={r.headers.get('content-type')} len={len(r.content)} loc={r.headers.get('location','')[:160]}")
            dump(f"resp_{name}.txt", r.text[:2000000])
            try:
                data = r.json()
            except Exception:
                data = None
            if process(name, data):
                log("SUCCESS via", name)
                return
            if r.headers.get("location", "").startswith("http"):
                if verify_and_save(r.headers["location"], name + "_redir"):
                    log("SUCCESS via", name, "redirect")
                    return
        except Exception as e:
            log(f"GET {name} ERR: {e}")

    # 2. third-party POST parsers
    posts = [
        ("zacao_post_short", "https://video.zacao.top/api/parse", {"text": SHORT}),
        ("zacao_post_full", "https://video.zacao.top/api/parse", {"text": FULL}),
        ("zacao_post_v2", "https://video.zacao.top/api/parse/v2", {"text": SHORT}),
    ]
    for name, url, payload in posts:
        try:
            r = requests.post(url, json=payload, headers={"User-Agent": UA}, timeout=90)
            log(f"POST {name} -> {r.status_code} len={len(r.content)}")
            dump(f"resp_{name}.txt", r.text[:2000000])
            try:
                data = r.json()
            except Exception:
                data = None
            if process(name, data):
                log("SUCCESS via", name)
                return
        except Exception as e:
            log(f"POST {name} ERR: {e}")

    # 3. Douyin web detail API with a_bogus (douyin-dl-cli)
    try:
        from curl_cffi import requests as crequests
        from utils.abogus import ABogus, BrowserFingerprintGenerator
        from utils.xbogus import XBogus
        from urllib.parse import urlencode

        s = crequests.Session(impersonate="chrome131")
        s.get("https://www.douyin.com/", timeout=30)
        ms = s.cookies.get("msToken", "") or ""
        uifid = s.cookies.get("uifid", "") or ""
        fp = BrowserFingerprintGenerator.generate_fingerprint("Chrome")
        ab = ABogus(fp=fp, user_agent=UA)
        params = {
            "device_platform": "webapp", "aid": "6383", "channel": "channel_pc_web",
            "update_version_code": "170400", "pc_client_type": "1", "pc_libra_divert": "Windows",
            "version_code": "290100", "version_name": "29.1.0", "cookie_enabled": "true",
            "screen_width": "1920", "screen_height": "1080", "browser_language": "zh-CN",
            "browser_platform": "Win32", "browser_name": "Chrome", "browser_version": "131.0.0.0",
            "aweme_id": VID, "msToken": ms, "uifid": uifid,
        }
        q = urlencode(params)
        signed, _ab, sign_ua, _body = ab.generate_abogus(q, "")
        endpoint = "https://www.douyin.com/aweme/v1/web/aweme/detail/"
        url = f"{endpoint}?{signed}"
        r = s.get(url, headers={"User-Agent": sign_ua, "Referer": FULL}, timeout=30)
        log("a_bogus detail ->", r.status_code, "len=", len(r.content), "cookies=", list(s.cookies.keys()), "body=", r.text[:300])
        dump("resp_abogus.txt", r.text[:2000000])
        try:
            data = r.json()
            if process("abogus", data):
                log("SUCCESS via abogus")
                return
        except Exception as e:
            log("abogus json err", e)
    except Exception as e:
        log("a_bogus attempt error:", e)
        traceback.print_exc()

    # 4. Android snssdk detail API (no signature for older versions)
    try:
        android_ua = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
        u = f"https://aweme.snssdk.com/aweme/v1/aweme/detail/?aweme_id={VID}&aid=1128&version_name=23.5.0&device_platform=android&os_version=2333&device_type=Pixel+7"
        r = requests.get(u, headers={"User-Agent": android_ua}, timeout=30)
        log("snssdk detail ->", r.status_code, "len=", len(r.content), "body=", r.text[:300])
        dump("resp_snssdk.txt", r.text[:2000000])
        try:
            if process("snssdk", r.json()):
                log("SUCCESS via snssdk")
                return
        except Exception:
            pass
    except Exception as e:
        log("snssdk err", e)

    # 5. yt-dlp verbose dump
    try:
        r = subprocess.run(["yt-dlp", "--dump-single-json", "--no-warnings", FULL], capture_output=True, text=True, timeout=180)
        log("yt-dlp rc=", r.returncode, "stdout=", r.stdout[:500], "stderr=", r.stderr[:1500])
        dump("ytdlp_err.txt", r.stderr[:20000])
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            dump("ytdlp_info.json", data)
            u = data.get("url")
            if u and verify_and_save(u, "ytdlp"):
                log("SUCCESS via yt-dlp")
                return
    except Exception as e:
        log("yt-dlp err", e)

    log("ALL RESOLVERS FAILED")
    (OUT / "status.txt").write_text("RESOLVED=0\n")

if __name__ == "__main__":
    main()
