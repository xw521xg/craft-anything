#!/usr/bin/env python3
import json, os, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path.cwd()
HTML = (ROOT / "christmas-trees-laibr-20261224" / "index.html").resolve()
OUT = ROOT / "shots"
OUT.mkdir(exist_ok=True)
report = {"url": HTML.as_uri(), "desktop": [], "mobile": [], "errors": []}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page.on("console", lambda m: report["errors"].append("console:" + m.type + ":" + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: report["errors"].append("pageerror:" + str(e)))
    page.goto(HTML.as_uri(), wait_until="load")
    tabs = page.locator(".tab")
    for i in range(8):
        tabs.nth(i).click()
        page.wait_for_timeout(3800)
        m = page.evaluate("""() => {
          const d=document.documentElement, c=document.getElementById('cv');
          const g=c.getContext('2d'), img=g.getImageData(0,0,c.width,c.height).data;
          let bright=0, sum=0, n=0; for(let k=0;k<img.length;k+=64){ sum+=img[k]+img[k+1]+img[k+2]; n++; if(img[k]+img[k+1]+img[k+2]>90) bright++; }
          return {meanRGB:Math.round(sum/n), scrollW:d.scrollWidth, clientW:d.clientWidth, scrollH:d.scrollHeight, clientH:d.clientHeight,
                  canvasW:c.width, canvasH:c.height, brightSamples:bright, title:document.getElementById('capTitle').innerText};
        }""")
        m["style"] = i + 1
        report["desktop"].append(m)
        page.screenshot(path=str(OUT / f"desktop_{i+1}.png"), full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    for i in [0, 3, 7]:
        tabs.nth(i).click()
        page.wait_for_timeout(3500)
        m = page.evaluate("""() => {
          const d=document.documentElement, c=document.getElementById('cv');
          const g=c.getContext('2d'), img=g.getImageData(0,0,c.width,c.height).data;
          let bright=0, sum=0, n=0; for(let k=0;k<img.length;k+=64){ sum+=img[k]+img[k+1]+img[k+2]; n++; if(img[k]+img[k+1]+img[k+2]>90) bright++; }
          return {meanRGB:Math.round(sum/n), scrollW:d.scrollWidth, clientW:d.clientWidth, scrollH:d.scrollHeight, clientH:d.clientHeight,
                  canvasW:c.width, canvasH:c.height, brightSamples:bright, title:document.getElementById('capTitle').innerText};
        }""")
        m["style"] = i + 1
        report["mobile"].append(m)
        page.screenshot(path=str(OUT / f"mobile_{i+1}.png"), full_page=True)
    browser.close()

(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
