#!/usr/bin/env python3
import asyncio, json, re, os, sys, urllib.request, ssl, traceback

VID = os.environ.get('VID', '')
OUT_DIR = os.environ.get('OUT_DIR', 'douyin-original')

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
    print(f'  downloaded {len(data)} bytes from {url[:120]}')
    if len(data) < 10000:
        print('  too small, skip')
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

    # sort bit_rate desc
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

async def try_playwright():
    from playwright.async_api import async_playwright
    vid = VID
    out_dir = OUT_DIR
    share_url = f'https://www.iesdouyin.com/share/video/{vid}/'
    captured = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
            locale='zh-CN',
            viewport={'width': 390, 'height': 844},
        )
        page = await context.new_page()

        async def handle_response(resp):
            u = resp.url
            if any(x in u for x in ['iteminfo', 'aweme/detail', 'aweme/v1/web/aweme']):
                try:
                    ct = (resp.headers.get('content-type') or '')
                    if 'json' in ct or 'text' in ct:
                        data = await resp.json()
                        captured.setdefault('api_responses', []).append({'url': u, 'data': data})
                        print('CAPTURED API:', u[:160])
                except Exception as e:
                    print('capture err:', e)
        page.on('response', handle_response)

        print('Navigating to share page:', share_url)
        try:
            await page.goto(share_url, wait_until='domcontentloaded', timeout=60000)
        except Exception as e:
            print('goto error:', e)
        await page.wait_for_timeout(5000)

        # Try to extract from page state
        try:
            # look for RENDER_DATA or __INITIAL_STATE__
            render = await page.evaluate("""() => {
                const el = document.getElementById('RENDER_DATA');
                if (el) return decodeURIComponent(el.textContent);
                if (window._ROUTER_DATA) return JSON.stringify(window._ROUTER_DATA);
                if (window.__INITIAL_STATE__) return JSON.stringify(window.__INITIAL_STATE__);
                return null;
            }""")
            if render:
                captured['render_data'] = render[:200000]
                print('Got RENDER_DATA / router data, len=', len(render))
        except Exception as e:
            print('render extract error:', e)

        # Try to get video element src
        try:
            video_src = await page.evaluate("""() => {
                const vids = Array.from(document.querySelectorAll('video'));
                for (const v of vids) {
                    const s = v.src || v.currentSrc;
                    if (s && s.startsWith('http')) return s;
                }
                const sources = Array.from(document.querySelectorAll('video source'));
                for (const s of sources) {
                    if (s.src && s.src.startsWith('http')) return s.src;
                }
                // look for xgplayer
                const xg = document.querySelector('xg-video-container video, .xgplayer video');
                if (xg) return xg.src || xg.currentSrc;
                return null;
            }""")
            if video_src:
                captured['video_src'] = video_src
                print('Got video src from DOM:', video_src[:200])
        except Exception as e:
            print('video src extract error:', e)

        # Try to get from performance entries
        try:
            urls = await page.evaluate("""() => {
                return performance.getEntriesByType('resource').map(e => e.name).filter(u => u.includes('douyinvod') || u.includes('ixigua') || (u.includes('mime_type=video') && u.includes('http')));
            }""")
            if urls:
                captured['media_urls'] = urls[:30]
                print('Media URLs from performance:', len(urls))
                for u in urls[:5]:
                    print('  ', u[:200])
        except Exception as e:
            print('perf extract error:', e)

        # Also try clicking play if there's a play button
        try:
            for sel in ['.xgplayer-start', '.xgplayer-play', 'video', '[class*="play"]']:
                el = await page.query_selector(sel)
                if el:
                    await el.click(timeout=2000)
                    await page.wait_for_timeout(2000)
                    break
        except Exception:
            pass

        # grab video src again after click
        try:
            video_src2 = await page.evaluate("""() => {
                const vids = Array.from(document.querySelectorAll('video'));
                for (const v of vids) {
                    const s = v.src || v.currentSrc;
                    if (s && s.startsWith('http')) return s;
                }
                return null;
            }""")
            if video_src2:
                captured['video_src_after_click'] = video_src2
                print('Got video src after click:', video_src2[:200])
        except Exception:
            pass

        # Try mobile page too if nothing captured
        if not captured.get('api_responses') and not captured.get('video_src'):
            print('Trying mobile page...')
            mobile_url = f'https://m.douyin.com/share/video/{vid}'
            try:
                await page.goto(mobile_url, wait_until='domcontentloaded', timeout=60000)
                await page.wait_for_timeout(5000)
                video_src = await page.evaluate("""() => {
                    const vids = Array.from(document.querySelectorAll('video'));
                    for (const v of vids) {
                        const s = v.src || v.currentSrc;
                        if (s && s.startsWith('http')) return s;
                    }
                    return null;
                }""")
                if video_src:
                    captured['mobile_video_src'] = video_src
                    print('Got mobile video src:', video_src[:200])
                render = await page.evaluate("""() => {
                    const el = document.getElementById('RENDER_DATA');
                    if (el) return decodeURIComponent(el.textContent);
                    return null;
                }""")
                if render:
                    captured['mobile_render_data'] = render[:200000]
                    print('Got mobile RENDER_DATA len=', len(render))
            except Exception as e:
                print('mobile page error:', e)

        # save captured debug
        debug = {k: (v if k != 'render_data' and k != 'mobile_render_data' else f'<{len(v)} chars>') for k,v in captured.items()}
        with open(os.path.join(out_dir, 'playwright_debug.json'), 'w') as f:
            json.dump(debug, f, ensure_ascii=False, indent=2)

        # Save full render data separately for parsing
        if captured.get('render_data'):
            with open(os.path.join(out_dir, 'render_data.txt'), 'w') as f:
                f.write(captured['render_data'])
        if captured.get('mobile_render_data'):
            with open(os.path.join(out_dir, 'mobile_render_data.txt'), 'w') as f:
                f.write(captured['mobile_render_data'])

        await context.close()
        await browser.close()

    return captured

def extract_item_from_render_data(render_text):
    """Try to extract aweme item from RENDER_DATA JSON."""
    try:
        data = json.loads(render_text)
    except Exception as e:
        print('render_data json parse error:', e)
        return None

    # Try common paths
    # RENDER_DATA structure varies; search recursively for an object that looks like an aweme
    def find_aweme(obj, depth=0):
        if depth > 10:
            return None
        if isinstance(obj, dict):
            # looks like an aweme item
            if 'aweme_id' in obj and ('video' in obj or 'desc' in obj):
                return obj
            # common nesting
            for k in ['aweme_detail', 'aweme', 'item']:
                if k in obj and isinstance(obj[k], dict):
                    r = find_aweme(obj[k], depth+1)
                    if r: return r
            for v in obj.values():
                r = find_aweme(v, depth+1)
                if r: return r
        elif isinstance(obj, list):
            for v in obj:
                r = find_aweme(v, depth+1)
                if r: return r
        return None

    return find_aweme(data)

async def main():
    vid = VID
    out_dir = OUT_DIR
    os.makedirs(out_dir, exist_ok=True)

    # Try to find an existing mp4
    existing = [f for f in os.listdir(out_dir) if f.endswith('.mp4')]
    if existing:
        print('Already have mp4:', existing)
        return 0

    captured = await try_playwright()

    # 1) Try API responses
    item = None
    for resp in captured.get('api_responses', []):
        data = resp['data']
        items = data.get('item_list') or []
        if not items:
            aweme = data.get('aweme_detail')
            if aweme:
                items = [aweme]
        if items:
            item = items[0]
            print('Found item from captured API')
            break

    # 2) Try RENDER_DATA
    if not item:
        for key in ['render_data', 'mobile_render_data']:
            rt = captured.get(key)
            if rt:
                print(f'Trying to parse {key}...')
                item = extract_item_from_render_data(rt)
                if item:
                    print(f'Found item from {key}')
                    break

    # 3) Try direct video src
    video_src = captured.get('video_src') or captured.get('video_src_after_click') or captured.get('mobile_video_src')
    if not item and video_src:
        print('Trying direct video_src download...')
        out_path = os.path.join(out_dir, f'{vid}.mp4')
        try:
            ok = download_url(video_src, out_path, headers={'Referer': 'https://www.douyin.com/'})
            if ok:
                # write minimal meta
                with open(os.path.join(out_dir, 'meta_playwright.json'), 'w') as f:
                    json.dump({'source': 'dom_video_src', 'url': video_src[:500]}, f, ensure_ascii=False, indent=2)
                print('Downloaded from video_src')
                return 0
        except Exception as e:
            print('video_src download failed:', e)

    # 4) Try media URLs from performance
    if not item:
        for u in (captured.get('media_urls') or []):
            if 'mime_type=video' in u or 'douyinvod' in u:
                print('Trying media URL:', u[:200])
                out_path = os.path.join(out_dir, f'{vid}.mp4')
                try:
                    ok = download_url(nowm(u), out_path, headers={'Referer': 'https://www.douyin.com/'})
                    if ok:
                        with open(os.path.join(out_dir, 'meta_playwright.json'), 'w') as f:
                            json.dump({'source': 'performance_media_url', 'url': u[:500]}, f, ensure_ascii=False, indent=2)
                        print('Downloaded from performance media url')
                        return 0
                except Exception as e:
                    print('media url download failed:', e)

    if not item:
        print('No item found from playwright capture')
        return 2

    # Save meta
    meta = {
        'desc': item.get('desc',''),
        'author': (item.get('author') or {}).get('nickname',''),
        'author_unique_id': (item.get('author') or {}).get('unique_id',''),
        'aweme_id': item.get('aweme_id',''),
        'create_time': item.get('create_time'),
        'duration': (item.get('video') or {}).get('duration', 0),
    }
    with open(os.path.join(out_dir, 'meta_api.json'), 'w') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print('META:', json.dumps(meta, ensure_ascii=False))

    ordered = pick_best_url(item)
    print(f'Found {len(ordered)} candidate URLs')
    out_path = os.path.join(out_dir, f'{vid}.mp4')
    for i,(src,u,br,w,h) in enumerate(ordered):
        try:
            print(f'Trying candidate {i} src={src} br={br} {w}x{h} url={u[:160]}')
            ok = download_url(u, out_path, headers={'Referer': 'https://www.douyin.com/'})
            if ok:
                print('DOWNLOADED OK')
                return 0
        except Exception as e:
            print(f'  failed: {e}')
            traceback.print_exc()

    print('ALL DOWNLOAD CANDIDATES FAILED')
    return 3

if __name__ == '__main__':
    try:
        rc = asyncio.run(main())
        sys.exit(rc)
    except Exception as e:
        traceback.print_exc()
        sys.exit(1)
