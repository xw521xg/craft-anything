#!/usr/bin/env python3
import asyncio, json, re, os, sys, urllib.request, ssl, traceback, subprocess

VID = os.environ.get('VID', '')
OUT_DIR = os.environ.get('OUT_DIR', 'douyin-original')

def log(*a):
    print(*a, flush=True)

def download_url(url, out_path, headers=None):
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
    log(f'  downloaded {len(data)} bytes from {url[:140]}')
    if len(data) < 10000:
        log('  too small, skip')
        return False
    with open(out_path, 'wb') as f:
        f.write(data)
    return True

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
    with open(os.path.join(OUT_DIR, 'meta_api.json'), 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    log('META:', json.dumps(meta, ensure_ascii=False))
    return meta

def aweme_matches(item, vid):
    aid = str(item.get('aweme_id') or '')
    if not aid:
        return True  # can't tell
    return aid == str(vid)

def extract_item_from_any(data, vid=None):
    """Recursively find an aweme-like object."""
    def find_aweme(obj, depth=0):
        if depth > 12:
            return None
        if isinstance(obj, dict):
            if 'aweme_id' in obj and ('video' in obj or 'desc' in obj):
                v = obj.get('video') or {}
                if v.get('play_addr') or v.get('download_addr') or v.get('bit_rate'):
                    if vid is None or aweme_matches(obj, vid):
                        return obj
            for k in ['aweme_detail', 'aweme', 'item', 'aweme_info']:
                if k in obj and isinstance(obj[k], dict):
                    r = find_aweme(obj[k], depth+1)
                    if r: return r
            for k, v in obj.items():
                if k in ('video', 'author', 'music', 'statistics', 'share_info'):
                    continue
                r = find_aweme(v, depth+1)
                if r: return r
        elif isinstance(obj, list):
            for v in obj[:30]:
                r = find_aweme(v, depth+1)
                if r: return r
        return None
    # First pass: prefer exact match
    if vid:
        r = find_aweme(data)
        if r: return r
    # Second pass: any aweme
    def find_any(obj, depth=0):
        if depth > 12:
            return None
        if isinstance(obj, dict):
            if 'aweme_id' in obj and ('video' in obj or 'desc' in obj):
                v = obj.get('video') or {}
                if v.get('play_addr') or v.get('download_addr') or v.get('bit_rate'):
                    return obj
            for k in ['aweme_detail', 'aweme', 'item', 'aweme_info']:
                if k in obj and isinstance(obj[k], dict):
                    r = find_any(obj[k], depth+1)
                    if r: return r
            for k, v in obj.items():
                if k in ('video', 'author', 'music', 'statistics', 'share_info'):
                    continue
                r = find_any(v, depth+1)
                if r: return r
        elif isinstance(obj, list):
            for v in obj[:30]:
                r = find_any(v, depth+1)
                if r: return r
        return None
    return find_any(data)

async def try_download_item(item, vid, out_dir, source):
    out_path = os.path.join(out_dir, f'{vid}.mp4')
    save_meta(item, source)
    ordered = pick_best_url(item)
    log(f'Found {len(ordered)} candidate URLs')
    for i,(src,u,br,w,h) in enumerate(ordered):
        try:
            log(f'Trying candidate {i} src={src} br={br} {w}x{h} url={u[:160]}')
            ok = download_url(u, out_path, headers={'Referer': 'https://www.douyin.com/'})
            if ok:
                log('DOWNLOADED OK')
                return True
        except Exception as e:
            log(f'  failed: {e}')
    return False

async def main_async():
    vid = VID
    out_dir = OUT_DIR
    os.makedirs(out_dir, exist_ok=True)

    existing = [f for f in os.listdir(out_dir) if f.endswith('.mp4')]
    if existing:
        log('Already have mp4:', existing)
        return 0

    from playwright.async_api import async_playwright

    captured = {'api_responses': [], 'media_urls': [], 'all_video_urls': []}
    video_response_urls = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            locale='zh-CN',
            viewport={'width': 1366, 'height': 768},
        )
        page = await context.new_page()

        async def handle_response(resp):
            u = resp.url
            ct = (resp.headers.get('content-type') or '').lower()
            try:
                if any(x in u for x in ['iteminfo', 'aweme/detail', 'aweme/v1/web/aweme', '/aweme/v1/play', 'aweme/v1/web/tab/feed']):
                    try:
                        text = await resp.text()
                        if text and len(text) < 5_000_000:
                            try:
                                data = json.loads(text)
                                captured['api_responses'].append({'url': u, 'data': data})
                                log('CAPTURED API JSON:', u[:180], 'len=', len(text))
                            except Exception:
                                if '"aweme_id"' in text or '"play_addr"' in text:
                                    captured['api_responses'].append({'url': u, 'text': text[:500000]})
                                    log('CAPTURED API TEXT:', u[:180], 'len=', len(text))
                    except Exception as e:
                        log('  read err:', e)
                if ('video' in ct or 'douyinvod' in u or 'ixigua' in u or
                    ('mime_type=video' in u) or ('/aweme/v1/play/' in u)):
                    captured['media_urls'].append({'url': u, 'ct': ct, 'status': resp.status})
                    if resp.status in (200, 206):
                        video_response_urls.append(u)
                    log('MEDIA RESPONSE:', resp.status, ct[:40], u[:200])
            except Exception:
                pass

        page.on('response', handle_response)

        # Strategy A: share page (mobile) - most reliable for public videos
        share_url = f'https://www.iesdouyin.com/share/video/{vid}/'
        log('=== Strategy A: share page ===')
        log('Navigating to:', share_url)
        try:
            await page.goto(share_url, wait_until='domcontentloaded', timeout=60000)
        except Exception as e:
            log('goto error:', e)
        await page.wait_for_timeout(5000)

        # dismiss modals
        for sel in ['button:has-text("我知道了")', 'button:has-text("关闭")', '[class*="close"]', '.dy-account-close', '#verify-bar-close']:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    await el.click(timeout=1000)
                    await page.wait_for_timeout(500)
            except Exception:
                pass

        try:
            await page.mouse.wheel(0, 500)
            await page.wait_for_timeout(2000)
        except Exception:
            pass

        # try click play to trigger video load
        for sel in ['.xgplayer-start', '.xgplayer-play', 'xg-start', 'video', '.play-button', '[class*="play"]', 'button']:
            try:
                el = await page.query_selector(sel)
                if el:
                    box = await el.bounding_box()
                    if box and box['width'] > 10 and box['height'] > 10:
                        await page.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                        log('Clicked', sel)
                        await page.wait_for_timeout(3000)
                        break
            except Exception:
                pass

        # extract globals
        for expr, name in [
            ("() => { try { return JSON.stringify(window._ROUTER_DATA); } catch(e){ return null; } }", 'router_data'),
            ("() => { try { return JSON.stringify(window.__INITIAL_STATE__); } catch(e){ return null; } }", 'initial_state'),
            ("() => { try { const s = document.getElementById('RENDER_DATA'); return s ? decodeURIComponent(s.textContent) : null; } catch(e){ return null; } }", 'render_data'),
            ("() => { try { return JSON.stringify(window.SIGI_STATE); } catch(e){ return null; } }", 'sigi_state'),
        ]:
            try:
                val = await page.evaluate(expr)
                if val and len(val) > 50:
                    captured[name] = val
                    log(f'Got {name}, len={len(val)}')
            except Exception as e:
                log(f'{name} extract error:', e)

        # collect video src / perf
        try:
            video_src = await page.evaluate("""() => {
                const vids = Array.from(document.querySelectorAll('video'));
                for (const v of vids) {
                    const s = v.src || v.currentSrc;
                    if (s && s.startsWith('http') && !s.startsWith('blob:')) return s;
                }
                const sources = Array.from(document.querySelectorAll('video source'));
                for (const s of sources) { if (s.src && s.src.startsWith('http')) return s.src; }
                return null;
            }""")
            if video_src:
                captured['video_src'] = video_src
                log('Got video src:', video_src[:200])
        except Exception as e:
            log('video src error:', e)

        try:
            urls = await page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name).filter(u => /douyinvod|ixigua|mime_type=video|\/play\//.test(u))""")
            if urls:
                captured['perf_media_urls'] = urls[:30]
                log('Perf media URLs:', len(urls))
                for u in urls[:5]: log('  ', u[:220])
        except Exception as e:
            log('perf error:', e)

        # Try to get item from API responses captured so far (ONLY matching vid)
        def find_matching_item():
            for resp in captured.get('api_responses', []):
                data = resp.get('data')
                if not data and resp.get('text'):
                    try: data = json.loads(resp['text'])
                    except Exception: continue
                if not data: continue
                # direct item_list
                for it in (data.get('item_list') or []):
                    if aweme_matches(it, vid):
                        v = it.get('video') or {}
                        if v.get('play_addr') or v.get('download_addr') or v.get('bit_rate'):
                            return it
                # aweme_detail
                ad = data.get('aweme_detail')
                if isinstance(ad, dict) and aweme_matches(ad, vid):
                    v = ad.get('video') or {}
                    if v.get('play_addr') or v.get('download_addr') or v.get('bit_rate'):
                        return ad
                # recursive
                it = extract_item_from_any(data, vid=vid)
                if it and aweme_matches(it, vid):
                    return it
            # also try globals
            for k in ['router_data', 'initial_state', 'sigi_state', 'render_data']:
                v = captured.get(k)
                if not v: continue
                try: data = json.loads(v)
                except Exception: continue
                it = extract_item_from_any(data, vid=vid)
                if it and aweme_matches(it, vid):
                    return it
            return None

        item = find_matching_item()
        if item:
            log('Found matching item from Strategy A')
            if await try_download_item(item, vid, out_dir, 'playwright_desktop'):
                await context.close(); await browser.close(); return 0

        # Strategy A2: use browser context to fetch iteminfo API directly
        log('=== Strategy A2: fetch iteminfo from browser context ===')
        for api_url in [
            f'https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={vid}',
            f'https://www.douyin.com/aweme/v1/web/aweme/detail/?aweme_id={vid}&aid=6383&version_name=23.5.0&device_platform=webapp&pc_client_type=1&cookie_enabled=true&screen_width=1366&screen_height=768&browser_language=zh-CN&browser_platform=Win32&browser_name=Chrome&browser_version=131.0.0.0',
        ]:
            try:
                result = await page.evaluate("""async (url) => {
                    try {
                        const r = await fetch(url, {credentials: 'include'});
                        const t = await r.text();
                        return {status: r.status, len: t.length, text: t.slice(0, 500000)};
                    } catch(e) {
                        return {error: String(e)};
                    }
                }""", api_url)
                log('fetch result for', api_url[:100], '-> status=', result.get('status'), 'len=', result.get('len'), 'err=', result.get('error'))
                if result.get('text'):
                    try:
                        data = json.loads(result['text'])
                        captured['api_responses'].append({'url': api_url, 'data': data})
                        # save for debug
                        with open(os.path.join(out_dir, 'api_fetch.json'), 'w') as f:
                            json.dump(data, f, ensure_ascii=False)[:0]
                        with open(os.path.join(out_dir, 'api_fetch.json'), 'w') as f:
                            json.dump(data, f, ensure_ascii=False)
                    except Exception as e:
                        log('  json parse error:', e)
                        with open(os.path.join(out_dir, 'api_fetch_raw.txt'), 'w') as f:
                            f.write(result['text'][:200000])
            except Exception as e:
                log('page.evaluate fetch error:', e)

        item = find_matching_item()
        if item:
            log('Found matching item from Strategy A2')
            if await try_download_item(item, vid, out_dir, 'playwright_fetch_api'):
                await context.close(); await browser.close(); return 0

        # Strategy B: desktop page as fallback
        log('=== Strategy B: desktop page fallback ===')
        desktop_url = f'https://www.douyin.com/video/{vid}'
        try:
            await page.goto(desktop_url, wait_until='domcontentloaded', timeout=60000)
        except Exception as e:
            log('desktop goto error:', e)
        await page.wait_for_timeout(4000)

        # try click play
        for sel in ['.xgplayer-start', '.xgplayer-play', 'xg-start', 'video', '.play-button', '[class*="play"]']:
            try:
                el = await page.query_selector(sel)
                if el:
                    box = await el.bounding_box()
                    if box:
                        await page.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                        log('Clicked', sel)
                        await page.wait_for_timeout(3000)
                        break
            except Exception:
                pass

        # extract globals
        for expr, name in [
            ("() => { try { const s = document.getElementById('RENDER_DATA'); return s ? decodeURIComponent(s.textContent) : null; } catch(e){ return null; } }", 'share_render_data'),
            ("() => { try { return JSON.stringify(window._ROUTER_DATA); } catch(e){ return null; } }", 'share_router_data'),
            ("() => { try { return JSON.stringify(window.__INITIAL_STATE__); } catch(e){ return null; } }", 'share_initial_state'),
        ]:
            try:
                val = await page.evaluate(expr)
                if val and len(val) > 50:
                    captured[name] = val
                    log(f'Got {name}, len={len(val)}')
            except Exception:
                pass

        # video src
        try:
            video_src = await page.evaluate("""() => {
                const vids = Array.from(document.querySelectorAll('video'));
                for (const v of vids) {
                    const s = v.src || v.currentSrc;
                    if (s && s.startsWith('http') && !s.startsWith('blob:')) return s;
                }
                return null;
            }""")
            if video_src:
                captured['share_video_src'] = video_src
                log('Got share video src:', video_src[:200])
        except Exception:
            pass

        try:
            urls = await page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name).filter(u => /douyinvod|ixigua|mime_type=video|\/play\//.test(u))""")
            if urls:
                captured['share_perf_media_urls'] = urls[:30]
                log('Share perf media URLs:', len(urls))
                for u in urls[:5]: log('  ', u[:220])
        except Exception:
            pass

        # Try A2-style fetch from share page context too
        log('=== Strategy B2: fetch iteminfo from share page context ===')
        for api_url in [
            f'https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={vid}',
        ]:
            try:
                result = await page.evaluate("""async (url) => {
                    try {
                        const r = await fetch(url, {credentials: 'include'});
                        const t = await r.text();
                        return {status: r.status, len: t.length, text: t.slice(0, 500000)};
                    } catch(e) {
                        return {error: String(e)};
                    }
                }""", api_url)
                log('fetch result for', api_url[:100], '-> status=', result.get('status'), 'len=', result.get('len'), 'err=', result.get('error'))
                if result.get('text'):
                    try:
                        data = json.loads(result['text'])
                        captured['api_responses'].append({'url': api_url, 'data': data})
                        with open(os.path.join(out_dir, 'api_fetch_share.json'), 'w') as f:
                            json.dump(data, f, ensure_ascii=False)
                    except Exception as e:
                        log('  json parse error:', e)
            except Exception as e:
                log('page.evaluate fetch error:', e)

        item = find_matching_item()
        if item:
            log('Found matching item from Strategy B')
            if await try_download_item(item, vid, out_dir, 'playwright_share'):
                await context.close(); await browser.close(); return 0

        # save debug early (before any early return)
        def save_debug():
            debug = {}
            for k, v in captured.items():
                if isinstance(v, str) and len(v) > 500:
                    debug[k] = f'<{len(v)} chars>'
                elif isinstance(v, list) and len(str(v)) > 2000:
                    debug[k] = f'<list len={len(v)}>'
                else:
                    debug[k] = v
            with open(os.path.join(out_dir, 'playwright_debug.json'), 'w') as f:
                json.dump(debug, f, ensure_ascii=False, indent=2)
            for k in ['render_data', 'share_render_data', 'router_data', 'share_router_data', 'initial_state', 'sigi_state', 'share_initial_state']:
                v = captured.get(k)
                if isinstance(v, str) and len(v) > 50:
                    with open(os.path.join(out_dir, f'{k}.txt'), 'w') as f:
                        f.write(v)
            full = {k: v for k, v in captured.items() if k not in ('render_data','share_render_data')}
            with open(os.path.join(out_dir, 'playwright_debug_full.json'), 'w') as f:
                json.dump(full, f, ensure_ascii=False, indent=2)

        save_debug()

        # Try direct video URLs (only if we have them)
        out_path = os.path.join(out_dir, f'{vid}.mp4')
        direct_candidates = []
        for k in ['video_src', 'share_video_src']:
            u = captured.get(k)
            if u and u.startswith('http'):
                direct_candidates.append(u)
        for u in video_response_urls:
            if u not in direct_candidates:
                direct_candidates.append(u)
        for k in ['perf_media_urls', 'share_perf_media_urls']:
            for u in (captured.get(k) or []):
                if u not in direct_candidates:
                    direct_candidates.append(u)
        seen = set()
        uniq = []
        for u in direct_candidates:
            if u not in seen:
                seen.add(u); uniq.append(u)

        def is_placeholder(u):
            ul = u.lower()
            bad = ['uuu_265.mp4', '/uuu.mp4', 'byteeffecttos.com', 'effectcdn', 'pull-flv', '.flv', 'douyinstatic.com/obj/douyin-pc-web/uuu']
            return any(b in ul for b in bad)

        def score_url(u):
            ul = u.lower()
            s = 0
            if 'douyinvod.com' in ul: s += 100
            if 'zjcdn.com' in ul: s += 80
            if 'mime_type=video' in ul: s += 20
            if 'aweme/v1/play' in ul: s += 30
            if 'playwm' not in ul: s += 10
            if 'watermark=0' in ul: s += 5
            if is_placeholder(u): s -= 1000
            return -s

        uniq = [u for u in uniq if not is_placeholder(u)]
        uniq.sort(key=score_url)

        if uniq:
            log('Trying direct video URLs as last resort...')
            log('Candidate count:', len(uniq))
            for u in uniq:
                try:
                    for try_url in [nowm(u), u]:
                        log('Trying direct URL:', try_url[:220])
                        cand_path = os.path.join(out_dir, 'candidates')
                        os.makedirs(cand_path, exist_ok=True)
                        cf = os.path.join(cand_path, f'cand_{len(os.listdir(cand_path))}.mp4')
                        ok = download_url(try_url, cf, headers={'Referer': 'https://www.douyin.com/'})
                        if ok:
                            size = os.path.getsize(cf)
                            if size < 500_000:
                                log(f'  downloaded file too small ({size} bytes), skipping')
                                os.remove(cf)
                                continue
                            probe = {}
                            try:
                                pr = subprocess.run(['ffprobe','-v','quiet','-print_format','json','-show_streams','-show_format',cf], capture_output=True, text=True, timeout=30)
                                probe = json.loads(pr.stdout)
                            except Exception as e:
                                log('  ffprobe err', e)
                            vstream = next((x for x in probe.get('streams',[]) if x.get('codec_type')=='video' and x.get('width')), None)
                            log('  PROBE video:', bool(vstream), 'dur=', probe.get('format',{}).get('duration'), 'w=', vstream.get('width') if vstream else None)
                            if not vstream:
                                log('  no video stream, skipping candidate')
                                continue
                            import shutil as _sh
                            _sh.copyfile(cf, out_path)
                            with open(os.path.join(out_dir, 'chosen_candidate.json'), 'w') as f:
                                json.dump({'url': try_url, 'probe': probe}, f, ensure_ascii=False, indent=2)
                            with open(os.path.join(out_dir, 'meta_playwright.json'), 'w') as f:
                                json.dump({'source': 'direct_video_url', 'url': try_url[:1000], 'original': u[:1000], 'warning': 'downloaded without matching aweme metadata; verify content'}, f, ensure_ascii=False, indent=2)
                            log('Downloaded from direct URL')
                            save_debug()
                            await context.close(); await browser.close(); return 0
                except Exception as e:
                    log('  direct URL failed:', e)
        else:
            log('No non-placeholder direct video URLs found')

        save_debug()
        try:
            log('Final page URL:', page.url)
            log('Final page title:', await page.title())
        except Exception:
            pass

        await context.close()
        await browser.close()

    log('No matching item found')
    return 2

if __name__ == '__main__':
    try:
        rc = asyncio.run(main_async())
        sys.exit(rc)
    except Exception as e:
        traceback.print_exc()
        sys.exit(1)
