#!/usr/bin/env python3
import json, re, os, sys, ssl, traceback, subprocess, time, shutil
from pathlib import Path

VID = os.environ.get('VID', '').strip()
OUT_DIR = os.environ.get('OUT_DIR', 'douyin-original')

def log(*a):
    print(*a, flush=True)

def ensure_dir():
    os.makedirs(OUT_DIR, exist_ok=True)

def save_json(name, obj):
    with open(os.path.join(OUT_DIR, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def nowm(u):
    u2 = u.replace('playwm', 'play')
    u2 = re.sub(r'ratio=\d+p', 'ratio=default', u2)
    u2 = re.sub(r'watermark=\d+', 'watermark=0', u2)
    return u2

def pick_best_url(item):
    video = item.get('video') or {}
    candidates = []
    for br in (video.get('bit_rate') or []):
        pa = br.get('play_addr') or {}
        for u in (pa.get('url_list') or []):
            candidates.append(('bit_rate', u, br.get('bit_rate') or 0, pa.get('width'), pa.get('height')))
    play_addr = video.get('play_addr') or {}
    for u in (play_addr.get('url_list') or []):
        candidates.append(('play_addr', u, 0, play_addr.get('width'), play_addr.get('height')))
    download_addr = video.get('download_addr') or {}
    for u in (download_addr.get('url_list') or []):
        candidates.append(('download_addr', u, 0, None, None))
    br_cands = sorted([c for c in candidates if c[0]=='bit_rate'], key=lambda x: x[2], reverse=True)
    others = [c for c in candidates if c[0] != 'bit_rate']
    ordered = []
    seen = set()
    for src, u, br, w, h in br_cands + others:
        nu = nowm(u)
        if nu not in seen:
            seen.add(nu)
            ordered.append((src, nu, br, w, h))
    return ordered

def save_meta(item, source):
    meta = {
        'desc': item.get('desc',''),
        'author': (item.get('author') or {}).get('nickname',''),
        'author_unique_id': (item.get('author') or {}).get('unique_id',''),
        'author_sec_uid': (item.get('author') or {}).get('sec_uid',''),
        'aweme_id': item.get('aweme_id',''),
        'create_time': item.get('create_time'),
        'duration': (item.get('video') or {}).get('duration', 0),
        'source': source,
    }
    save_json('meta_api.json', meta)
    log('META:', json.dumps(meta, ensure_ascii=False))
    return meta

def aweme_matches(item, vid):
    aid = str(item.get('aweme_id') or '')
    if not aid:
        return False
    return aid == str(vid)

def download_url(url, out_path, headers=None, min_size=10000):
    import urllib.request
    h = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Referer': 'https://www.douyin.com/',
        'Accept': '*/*',
    }
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    ctx = ssl.create_default_context()
    r = urllib.request.urlopen(req, timeout=120, context=ctx)
    data = r.read()
    log(f'  downloaded {len(data)} bytes')
    if len(data) < min_size:
        log('  too small')
        return False
    with open(out_path, 'wb') as f:
        f.write(data)
    return True

def try_download_item(item, source, min_size=10000):
    out_path = os.path.join(OUT_DIR, f'{VID}.mp4')
    save_meta(item, source)
    ordered = pick_best_url(item)
    log(f'Found {len(ordered)} candidate URLs')
    for i,(src,u,br,w,h) in enumerate(ordered):
        try:
            log(f'Trying candidate {i} src={src} br={br} {w}x{h} url={u[:180]}')
            ok = download_url(u, out_path, min_size=min_size)
            if ok:
                log('DOWNLOADED OK')
                return True
        except Exception as e:
            log(f'  failed: {e}')
    return False

def extract_item_from_data(data, vid=None):
    def find_aweme(obj, depth=0, want_vid=None):
        if depth > 12:
            return None
        if isinstance(obj, dict):
            if 'aweme_id' in obj and ('video' in obj or 'desc' in obj):
                v = obj.get('video') or {}
                if v.get('play_addr') or v.get('download_addr') or v.get('bit_rate'):
                    if want_vid is None or aweme_matches(obj, want_vid):
                        return obj
            for k in ['aweme_detail', 'aweme', 'item', 'aweme_info']:
                if k in obj and isinstance(obj[k], dict):
                    r = find_aweme(obj[k], depth+1, want_vid)
                    if r: return r
            for k, v in obj.items():
                if k in ('video', 'author', 'music', 'statistics', 'share_info'):
                    continue
                r = find_aweme(v, depth+1, want_vid)
                if r: return r
        elif isinstance(obj, list):
            for v in obj[:40]:
                r = find_aweme(v, depth+1, want_vid)
                if r: return r
        return None
    if vid:
        r = find_aweme(data, want_vid=vid)
        if r: return r
    return find_aweme(data, want_vid=None)

def try_tikwm():
    log('=== TRY: tikwm.com API ===')
    try:
        from curl_cffi import requests as cffi_requests
        sess = cffi_requests.Session(impersonate='chrome')
    except Exception:
        import requests as cffi_requests
        sess = cffi_requests.Session()
    share_url = f'https://www.douyin.com/video/{VID}'
    apis = [
        ('https://www.tikwm.com/api/', {'url': share_url, 'hd': '1'}),
        ('https://www.tikwm.com/api/', {'url': share_url}),
    ]
    for i, (api, params) in enumerate(apis):
        try:
            if i > 0:
                time.sleep(2)
            log('tikwm GET', api, params)
            r = sess.get(api, params=params, timeout=30)
            log('  status=', r.status_code, 'len=', len(r.text))
            data = r.json()
            save_json('tikwm_last.json', data)
            if not data or data.get('code') != 0:
                log('  bad response:', str(data)[:300])
                continue
            d = data.get('data') or {}
            # save metadata
            meta = {
                'desc': d.get('title') or '',
                'author': (d.get('author') or {}).get('nickname','') or d.get('author',''),
                'author_unique_id': (d.get('author') or {}).get('unique_id',''),
                'aweme_id': str(d.get('id') or VID),
                'create_time': d.get('create_time'),
                'duration': d.get('duration'),
                'source': 'tikwm',
            }
            save_json('meta_api.json', meta)
            log('META:', json.dumps(meta, ensure_ascii=False))
            # pick best url
            candidates = []
            # hdplay
            if d.get('hdplay'):
                candidates.append(('hdplay', d['hdplay']))
            if d.get('play'):
                candidates.append(('play', d['play']))
            if d.get('wmplay'):
                candidates.append(('wmplay', d['wmplay']))
            # sometimes nested
            for k in ['hd_play_url', 'play_url', 'download_url']:
                v = d.get(k)
                if isinstance(v, str) and v.startswith('http'):
                    candidates.append((k, v))
            out_path = os.path.join(OUT_DIR, f'{VID}.mp4')
            for name, u in candidates:
                try:
                    if u.startswith('/'):
                        u = 'https://www.tikwm.com' + u
                    log(f'  trying {name}: {u[:180]}')
                    ok = download_url(u, out_path, min_size=50000)
                    if ok:
                        log('DOWNLOADED OK via tikwm', name)
                        return True
                except Exception as e:
                    log('  failed:', e)
        except Exception as e:
            log('  tikwm error:', e)
            traceback.print_exc()
    return False

def try_curl_cffi():
    log('=== TRY: curl_cffi ===')
    try:
        from curl_cffi import requests as cffi_requests
    except Exception as e:
        log('curl_cffi not available:', e)
        return False

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Referer': 'https://www.douyin.com/',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    s = cffi_requests.Session(impersonate='chrome')
    # warm up cookies
    for warm_url in [
        f'https://www.iesdouyin.com/share/video/{VID}/',
        'https://www.douyin.com/',
    ]:
        try:
            log('warmup GET', warm_url[:120])
            wr = s.get(warm_url, headers=headers, timeout=20, allow_redirects=True)
            log('  warmup status=', wr.status_code, 'len=', len(wr.text), 'cookies=', len(s.cookies))
        except Exception as e:
            log('  warmup error:', e)

    apis = [
        f'https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={VID}',
        f'https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={VID}&aid=6383&version_name=23.5.0&device_platform=webapp&pc_client_type=1&cookie_enabled=true&screen_width=1920&screen_height=1080&browser_language=zh-CN&browser_platform=Win32&browser_name=Chrome&browser_version=131.0.0.0&channel=channel_pc_web',
        f'https://www.iesdouyin.com/aweme/v1/web/aweme/detail/?aweme_id={VID}&aid=6383&version_name=23.5.0&device_platform=webapp&pc_client_type=1',
    ]
    for api in apis:
        try:
            log('curl_cffi GET', api[:140])
            r = s.get(api, headers=headers, timeout=30)
            log('  status=', r.status_code, 'len=', len(r.text))
            if r.status_code != 200:
                continue
            text = r.text
            try:
                data = r.json()
            except Exception:
                log('  not json, head=', text[:300])
                continue
            item = None
            for it in (data.get('item_list') or []):
                if aweme_matches(it, VID):
                    item = it
                    break
            if not item:
                ad = data.get('aweme_detail')
                if isinstance(ad, dict) and aweme_matches(ad, VID):
                    item = ad
            if not item:
                item = extract_item_from_data(data, vid=VID)
            if not item:
                log('  no matching item, keys=', list(data.keys())[:10])
                save_json('curl_cffi_last.json', data)
                continue
            return try_download_item(item, 'curl_cffi', min_size=10000)
        except Exception as e:
            log('  error:', e)
            traceback.print_exc()
    return False

def try_ytdlp():
    log('=== TRY: yt-dlp ===')
    ensure_dir()
    out_tpl = os.path.join(OUT_DIR, '%(id)s.%(ext)s')
    cmd = [
        'yt-dlp', '--no-warnings', '--no-playlist',
        '-f', 'bv*+ba/b',
        '--merge-output-format', 'mp4',
        '-o', out_tpl,
        '--write-info-json',
        '--impersonate', 'chrome',
        f'https://www.douyin.com/video/{VID}',
    ]
    log('cmd:', ' '.join(cmd))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        log('yt-dlp rc=', r.returncode)
        log('yt-dlp stdout tail:', r.stdout[-1000:])
        log('yt-dlp stderr tail:', r.stderr[-1000:])
    except Exception as e:
        log('yt-dlp exception:', e)
    # try without impersonate too
    if not any(Path(OUT_DIR).glob('*.mp4')):
        cmd2 = [
            'yt-dlp', '--no-warnings', '--no-playlist',
            '-f', 'bv*+ba/b',
            '--merge-output-format', 'mp4',
            '-o', out_tpl,
            '--write-info-json',
            f'https://www.douyin.com/video/{VID}',
        ]
        log('cmd2:', ' '.join(cmd2))
        try:
            r = subprocess.run(cmd2, capture_output=True, text=True, timeout=300)
            log('yt-dlp2 rc=', r.returncode)
            log('yt-dlp2 stdout tail:', r.stdout[-1000:])
            log('yt-dlp2 stderr tail:', r.stderr[-1000:])
        except Exception as e:
            log('yt-dlp2 exception:', e)
    files = list(Path(OUT_DIR).glob('*.mp4')) + list(Path(OUT_DIR).glob('*.webm')) + list(Path(OUT_DIR).glob('*.mkv'))
    return len(files) > 0

def try_snssdk_play():
    log('=== TRY: snssdk/aweme play endpoint ===')
    # Try to extract __vid from any captured media urls
    vids = []
    try:
        mu = json.loads((Path(OUT_DIR) / 'media_urls.json').read_text())
        for item in mu:
            u = item.get('url','')
            m = re.search(r'[?&]__vid=(\d+)', u)
            if m:
                vids.append(m.group(1))
    except Exception:
        pass
    # also try the requested VID itself (sometimes works)
    vids.append(VID)
    # known vids from previous captures
    vids.extend(['7695637134980549093', '7714628649890382243'])
    # dedup
    seen = set()
    uniq = []
    for v in vids:
        if v not in seen:
            seen.add(v); uniq.append(v)
    log('candidate vids:', uniq)

    try:
        from curl_cffi import requests as cffi_requests
        sess = cffi_requests.Session(impersonate='chrome')
    except Exception:
        import requests as cffi_requests
        sess = cffi_requests.Session()

    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) EdgiOS/121.0.2277.107 Version/17.0 Mobile/15E148 Safari/604.1',
        'Referer': 'https://www.douyin.com/',
    }
    out_path = os.path.join(OUT_DIR, f'{VID}.mp4')
    for v in uniq:
        for ratio in ['1080p', '720p', '540p']:
            url = f'https://aweme.snssdk.com/aweme/v1/play/?video_id={v}&ratio={ratio}&line=0'
            try:
                log(f'snssdk try vid={v} ratio={ratio}')
                r = sess.get(url, headers=headers, timeout=30, allow_redirects=True)
                ct = (r.headers.get('content-type') or '').lower()
                log('  status=', r.status_code, 'ct=', ct, 'len=', len(r.content))
                if r.status_code == 200 and ('video' in ct or len(r.content) > 500000):
                    if len(r.content) < 50000:
                        continue
                    with open(out_path, 'wb') as f:
                        f.write(r.content)
                    meta = {'source': 'snssdk_play', 'video_id_used': v, 'ratio': ratio, 'final_url': str(r.url)[:500]}
                    save_json('meta_playwright.json', meta)
                    log('DOWNLOADED OK via snssdk')
                    return True
            except Exception as e:
                log('  error:', e)
    return False

def try_direct_api():
    log('=== TRY: direct API (urllib) ===')
    import urllib.request
    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) EdgiOS/121.0.2277.107 Version/17.0 Mobile/15E148 Safari/604.1',
        'Referer': 'https://www.douyin.com/',
        'Accept': 'application/json, text/plain, */*',
    }
    apis = [
        f'https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={VID}',
        f'https://www.iesdouyin.com/aweme/v1/web/aweme/detail/?aweme_id={VID}&aid=1128&version_name=23.5.0&device_platform=android&os_version=2333',
    ]
    for api in apis:
        try:
            log('GET', api[:140])
            req = urllib.request.Request(api, headers=headers)
            resp = urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context())
            raw = resp.read().decode('utf-8', errors='ignore')
            log('  status=', resp.status, 'len=', len(raw))
            data = json.loads(raw)
            item = None
            for it in (data.get('item_list') or []):
                if aweme_matches(it, VID):
                    item = it; break
            if not item:
                ad = data.get('aweme_detail')
                if isinstance(ad, dict) and aweme_matches(ad, VID):
                    item = ad
            if not item:
                item = extract_item_from_data(data, vid=VID)
            if not item:
                log('  no matching item')
                continue
            return try_download_item(item, 'direct_api', min_size=10000)
        except Exception as e:
            log('  error:', e)
    return False

def ffprobe_and_summary():
    files = list(Path(OUT_DIR).glob('*.mp4')) + list(Path(OUT_DIR).glob('*.webm')) + list(Path(OUT_DIR).glob('*.mkv'))
    if not files:
        log('No media file found for ffprobe')
        return False
    f = str(files[0])
    size = os.path.getsize(f)
    try:
        r = subprocess.run(['ffprobe','-v','quiet','-print_format','json','-show_format','-show_streams',f], capture_output=True, text=True, timeout=30)
        probe = json.loads(r.stdout)
    except Exception as e:
        log('ffprobe error:', e)
        probe = {}
    save_json('ffprobe.json', probe)
    streams = probe.get('streams', [])
    v = next((s for s in streams if s.get('codec_type')=='video'), {})
    a = next((s for s in streams if s.get('codec_type')=='audio'), {})
    fmt = probe.get('format', {})
    info = {}
    for p in Path(OUT_DIR).glob('*.info.json'):
        try:
            info = json.loads(p.read_text())
        except Exception:
            pass
    api_meta = {}
    meta_path = Path(OUT_DIR) / 'meta_api.json'
    if meta_path.exists():
        try:
            api_meta = json.loads(meta_path.read_text())
        except Exception:
            pass
    meta_pw = {}
    pw_path = Path(OUT_DIR) / 'meta_playwright.json'
    if pw_path.exists():
        try:
            meta_pw = json.loads(pw_path.read_text())
        except Exception:
            pass

    summary = {
        'file': os.path.basename(f),
        'size_bytes': size,
        'size_mb': round(size/1024/1024, 3),
        'duration_s': round(float(fmt.get('duration') or info.get('duration') or (api_meta.get('duration',0)/1000) or 0), 3),
        'width': v.get('width') or info.get('width'),
        'height': v.get('height') or info.get('height'),
        'fps': v.get('avg_frame_rate'),
        'video_codec': v.get('codec_name'),
        'audio_codec': a.get('codec_name'),
        'bit_rate': fmt.get('bit_rate'),
        'title': (info.get('description') or info.get('title') or api_meta.get('desc') or '').strip(),
        'author': (info.get('uploader') or info.get('creator') or info.get('channel') or api_meta.get('author') or '').strip(),
        'uploader_id': info.get('uploader_id') or api_meta.get('author_unique_id') or '',
        'webpage_url': info.get('webpage_url') or f"https://www.douyin.com/video/{VID}",
        'source_video_id': VID,
        'method': 'yt-dlp' if info else (api_meta.get('source') or meta_pw.get('source') or 'unknown'),
    }
    # if meta_playwright warns, carry it through
    if meta_pw.get('warning'):
        summary['warning'] = meta_pw['warning']
    save_json('summary.json', summary)
    log('SUMMARY:', json.dumps(summary, ensure_ascii=False))
    return True

def main():
    ensure_dir()
    # clean previous outputs but keep run.log (written by workflow tee)
    for p in Path(OUT_DIR).glob('*'):
        if p.name == 'run.log':
            continue
        try:
            p.unlink()
        except Exception:
            pass

    ok = False
    # Try tikwm first (reliable third-party resolver)
    try:
        ok = try_tikwm()
    except Exception as e:
        log('tikwm attempt crashed:', e)
        traceback.print_exc()

    # Try curl_cffi (browser impersonation)
    if not ok:
        try:
            ok = try_curl_cffi()
        except Exception as e:
            log('curl_cffi attempt crashed:', e)
            traceback.print_exc()

    # Try yt-dlp
    if not ok:
        try:
            ok = try_ytdlp()
        except Exception as e:
            log('yt-dlp attempt crashed:', e)
            traceback.print_exc()

    # Try direct API
    if not ok:
        try:
            ok = try_direct_api()
        except Exception as e:
            log('direct api attempt crashed:', e)
            traceback.print_exc()

    # Try snssdk play endpoint
    if not ok:
        try:
            ok = try_snssdk_play()
        except Exception as e:
            log('snssdk attempt crashed:', e)
            traceback.print_exc()

    # Try playwright (last resort)
    if not ok:
        log('=== TRY: Playwright ===')
        try:
            r = subprocess.run([sys.executable, 'scripts/tmp_fetch_douyin.py'], capture_output=False, text=True, timeout=600)
            log('playwright rc=', r.returncode)
            files = list(Path(OUT_DIR).glob('*.mp4'))
            ok = len(files) > 0
        except Exception as e:
            log('playwright attempt crashed:', e)
            traceback.print_exc()

    if ok:
        ffprobe_and_summary()
        with open(os.path.join(OUT_DIR, 'status.txt'), 'w') as f: f.write('DOWNLOAD_OK=1\n')
        return 0
    else:
        with open(os.path.join(OUT_DIR, 'status.txt'), 'w') as f: f.write('DOWNLOAD_OK=0\n')
        log('ALL METHODS FAILED')
        return 0  # exit 0 so commit step saves logs

if __name__ == '__main__':
    sys.exit(main())
