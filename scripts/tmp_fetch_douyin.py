#!/usr/bin/env python3
import asyncio, json, re, os, sys, urllib.request, ssl, traceback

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

def extract_item_from_any(data):
    """Recursively find an aweme-like object."""
    def find_aweme(obj, depth=0):
        if depth > 12:
            return None
        if isinstance(obj, dict):
            if 'aweme_id' in obj and ('video' in obj or 'desc' in obj):
                vid = obj.get('video') or {}
                # make sure it looks real
                if vid.get('play_addr') or vid.get('download_addr') or vid.get('bit_rate'):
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
            for v in obj[:20]:
                r = find_aweme(v, depth+1)
                if r: return r
        return None
    return find_aweme(data)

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
                if any(x in u for x in ['iteminfo', 'aweme/detail', 'aweme/v1/web/aweme', '/aweme/v1/play']):
                    if 'json' in ct or 'text' in ct or 'javascript' in ct or resp.status == 200:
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
                # catch video/media responses
                if ('video' in ct or 'douyinvod' in u or 'ixigua' in u or 
                    ('mime_type=video' in u) or ('/aweme/v1/play/' in u)):
                    captured['media_urls'].append({'url': u, 'ct': ct, 'status': resp.status})
                    if resp.status in (200, 206):
                        video_response_urls.append(u)
                    log('MEDIA RESPONSE:', resp.status, ct[:40], u[:200])
            except Exception as e:
                pass

        page.on('response', handle_response)

        # Strategy A: desktop page
        desktop_url = f'https://www.douyin.com/video/{vid}'
        log('=== Strategy A: desktop page ===')
        log('Navigating to:', desktop_url)
        try:
            await page.goto(desktop_url, wait_until='domcontentloaded', timeout=60000)
        except Exception as e:
            log('goto error:', e)
        await page.wait_for_timeout(4000)

        # try to dismiss modals
        for sel in ['button:has-text("我知道了")', 'button:has-text("关闭")', '[class*="close"]', '.dy-account-close']:
            try:
                el = await page.query_selector(sel)
                if el and await el.is_visible():
                    await el.click(timeout=1000)
                    await page.wait_for_timeout(500)
            except Exception:
                pass

        # scroll a bit and wait
        try:
            await page.mouse.wheel(0, 500)
            await page.wait_for_timeout(2000)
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

        # get video src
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
                return null;
            }""")
            if video_src:
                captured['video_src'] = video_src
                log('Got video src:', video_src[:200])
        except Exception as e:
            log('video src error:', e)

        # perf entries
        try:
            urls = await page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name).filter(u => /douyinvod|ixigua|mime_type=video|\/play\//.test(u))""")
            if urls:
                captured['perf_media_urls'] = urls[:30]
                log('Perf media URLs:', len(urls))
                for u in urls[:5]:
                    log('  ', u[:220])
        except Exception as e:
            log('perf error:', e)

        # If no luck, try clicking play
        if not captured.get('api_responses') and not captured.get('video_src') and not video_response_urls:
            log('Trying to click play...')
            for sel in ['.xgplayer-start', '.xgplayer-play', 'xg-start', '.xgplayer', 'video']:
                try:
                    el = await page.query_selector(sel)
                    if el:
                        box = await el.bounding_box()
                        if box:
                            await page.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2)
                            await page.wait_for_timeout(3000)
                            log('Clicked', sel)
                            break
                except Exception:
                    pass
            # re-check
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
                    captured['video_src_after_click'] = video_src
                    log('Got video src after click:', video_src[:200])
            except Exception:
                pass
            try:
                urls = await page.evaluate("""() => performance.getEntriesByType('resource').map(e => e.name).filter(u => /douyinvod|ixigua|mime_type=video|\/play\//.test(u))""")
                if urls:
                    captured['perf_media_urls_after'] = urls[:30]
                    log('Perf media URLs after click:', len(urls))
            except Exception:
                pass

        # Strategy B: mobile share page
        if not captured.get('api_responses') and not captured.get('video_src') and not captured.get('video_src_after_click') and not video_response_urls:
            log('=== Strategy B: mobile share page ===')
            share_url = f'https://www.iesdouyin.com/share/video/{vid}/'
            try:
                await page.goto(share_url, wait_until='domcontentloaded', timeout=60000)
                await page.wait_for_timeout(5000)
            except Exception as e:
                log('share goto error:', e)

            for expr, name in [
                ("() => { try { const s = document.getElementById('RENDER_DATA'); return s ? decodeURIComponent(s.textContent) : null; } catch(e){ return null; } }", 'share_render_data'),
                ("() => { try { return JSON.stringify(window._ROUTER_DATA); } catch(e){ return null; } }", 'share_router_data'),
            ]:
                try:
                    val = await page.evaluate(expr)
                    if val and len(val) > 50:
                        captured[name] = val
                        log(f'Got {name}, len={len(val)}')
                except Exception:
                    pass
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
            except Exception:
                pass

        # save debug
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

        # save large blobs
        for k in ['render_data', 'share_render_data', 'router_data', 'share_router_data', 'initial_state', 'sigi_state']:
            v = captured.get(k)
            if isinstance(v, str) and len(v) > 50:
                with open(os.path.join(out_dir, f'{k}.txt'), 'w') as f:
                    f.write(v)

        # Try to extract item from captured API responses
        item = None
        for resp in captured.get('api_responses', []):
            data = resp.get('data')
            if not data and resp.get('text'):
                try:
                    data = json.loads(resp['text'])
                except Exception:
                    continue
            if not data:
                continue
            items = (data.get('item_list') or [])
            if not items:
                aweme = data.get('aweme_detail')
                if aweme:
                    items = [aweme]
            if items:
                item = items[0]
                log('Found item from captured API')
                break
            # recursive search
            item = extract_item_from_any(data)
            if item:
                log('Found item via recursive search in API response')
                break

        # Try to extract from globals
        if not item:
            for k in ['router_data', 'initial_state', 'sigi_state', 'share_router_data', 'render_data', 'share_render_data']:
                v = captured.get(k)
                if not v:
                    continue
                try:
                    data = json.loads(v)
                except Exception:
                    continue
                item = extract_item_from_any(data)
                if item:
                    log(f'Found item from {k}')
                    break

        # Try direct video URLs
        out_path = os.path.join(out_dir, f'{vid}.mp4')
        direct_candidates = []
        for k in ['video_src', 'video_src_after_click', 'share_video_src']:
            u = captured.get(k)
            if u and u.startswith('http'):
                direct_candidates.append(u)
        for u in video_response_urls:
            if u not in direct_candidates:
                direct_candidates.append(u)
        for k in ['perf_media_urls', 'perf_media_urls_after', 'share_perf_media_urls']:
            for u in (captured.get(k) or []):
                if u not in direct_candidates:
                    direct_candidates.append(u)

        # Dedup
        seen = set()
        uniq = []
        for u in direct_candidates:
            if u not in seen:
                seen.add(u)
                uniq.append(u)

        if not item and uniq:
            log('No item but have direct video URLs, trying them...')
            for u in uniq:
                try:
                    # try nowm version first
                    for try_url in [nowm(u), u]:
                        log('Trying direct URL:', try_url[:200])
                        ok = download_url(try_url, out_path, headers={'Referer': 'https://www.douyin.com/'})
                        if ok:
                            with open(os.path.join(out_dir, 'meta_playwright.json'), 'w') as f:
                                json.dump({'source': 'direct_video_url', 'url': try_url[:1000], 'original': u[:1000]}, f, ensure_ascii=False, indent=2)
                            log('Downloaded from direct URL')
                            await context.close()
                            await browser.close()
                            return 0
                except Exception as e:
                    log('  direct URL failed:', e)

        if not item:
            log('No item found from playwright capture')
            # dump page title and url for debug
            try:
                log('Final page URL:', page.url)
                log('Final page title:', await page.title())
            except Exception:
                pass
            await context.close()
            await browser.close()
            return 2

        save_meta(item, 'playwright_capture')
        ordered = pick_best_url(item)
        log(f'Found {len(ordered)} candidate URLs')
        for i,(src,u,br,w,h) in enumerate(ordered):
            try:
                log(f'Trying candidate {i} src={src} br={br} {w}x{h} url={u[:160]}')
                ok = download_url(u, out_path, headers={'Referer': 'https://www.douyin.com/'})
                if ok:
                    log('DOWNLOADED OK')
                    await context.close()
                    await browser.close()
                    return 0
            except Exception as e:
                log(f'  failed: {e}')
                traceback.print_exc()

        await context.close()
        await browser.close()

    log('ALL DOWNLOAD CANDIDATES FAILED')
    return 3

if __name__ == '__main__':
    try:
        rc = asyncio.run(main_async())
        sys.exit(rc)
    except Exception as e:
        traceback.print_exc()
        sys.exit(1)
