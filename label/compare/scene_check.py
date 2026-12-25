"""Exercise the actual case routes, font toggles, shared URL and no-op controls."""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

if len(sys.argv) > 1:
    url = sys.argv[1]
else:
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="dist/explorer")
    )
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"


def check(pw, engine, width):
    browser = getattr(pw, engine).launch()
    page = browser.new_page(viewport={"width": width, "height": 1080})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url + "cases.html?case=maude-648844")

    def ready():
        page.wait_for_selector('#preview[data-ready="yes"]')
        assert page.evaluate("document.body.scrollWidth<=innerWidth")

    def compare(text, marked):
        ready()
        assert page.locator("#preview .order").all_text_contents() == [text] * 2
        assert (
            page.locator("#preview canvas").evaluate_all(
                "els=>els[0].toDataURL()!==els[1].toDataURL()"
            )
            == marked
        ), (engine, text, "vial")
        order = page.locator("#preview .order").last
        enabled = order.screenshot()
        order.evaluate("el=>el.style.fontFeatureSettings='normal'")
        assert (enabled != order.screenshot()) == marked, (engine, text, "chart")
        order.evaluate("el=>el.style.fontFeatureSettings=''")

    compare(".10 MG/DAY", True)
    page.screenshot(path=f"dist/cases-{engine}.png", full_page=True)
    page.click("#other")
    compare("10 MG/DAY", True)
    page.select_option("#dpi", "300")
    page.select_option("#size", "10")
    page.reload()
    compare("10 MG/DAY", True)
    assert page.locator("#dpi").input_value() == "300"
    page.select_option("#collection", "reading")
    assert page.locator("#pick option").count() >= 22
    page.select_option("#pick", "maude-1544104")
    compare(".1", False)
    page.select_option("#collection", "archive")
    page.select_option("#pick", "clinical-41")
    compare("Plavix", False)
    page.select_option("#collection", "focus")
    assert not page.locator('#pick option[value="clinical-41"]').count()
    if engine == "chromium":
        report = page.evaluate("""async()=>{
              const {drawBottle}=await import('./vial.js')
              const rows=await (await fetch('scenes.json')).json()
              const cells=[document.createElement('canvas'),document.createElement('canvas')]
              const summary={comparisons:0,disagreements:[],clipped:[]}
              for(const row of rows.filter(r=>!r.synthetic)){
                for(const [index,text] of [row.a,row.b].entries()){
                  for(const dpi of [203,300]){
                    const results=await Promise.all(cells.map((c,i)=>drawBottle(c,text,!!i,dpi)))
                    const [a,b]=cells.map(c=>c.getContext('2d').getImageData(100,540,600,300).data)
                    const changed=a.some((v,i)=>v!==b[i])
                    if(changed!==row.marks[index]||results[0].pt!==results[1].pt)
                       summary.disagreements.push({id:row.id,text,dpi})
                    if(results.some(r=>r.clipped))summary.clipped.push({id:row.id,text,dpi})
                    summary.comparisons++
                  }
                }
              }
              return summary
            }""")
        Path("dist/cases-audit.json").write_text(json.dumps(report, indent=2))
        assert not report["disagreements"] and not report["clipped"], report

        page.goto(url + "cases.html?trial=1")
        page.wait_for_selector("dialog[open]")
        count = int(page.locator("[data-trial-count]").inner_text().split()[-1])
        assert count >= 8
        for i in range(count):
            page.click("[data-trial-show]")
            if i == 0:
                page.screenshot(path="dist/cases-trial.png")
            page.fill("[data-trial-answer]", "sample-response")
            page.click("[data-trial-submit]")
        page.wait_for_selector("[data-trial-results]")
        with page.expect_download() as download:
            page.click("[data-trial-download]")
        data = download.value.path().read_text()
        assert "sample-response" not in data
        results = json.loads(data)["results"]
        assert len({r["id"] for r in results}) == count
        assert len({(r["scene"], r["marked"]) for r in results}) == 4
        assert all(r["outcome"] == "other" for r in results), results
    assert not errors, errors
    print(engine, "passed", flush=True)
    browser.close()


with sync_playwright() as pw:
    for engine, width in [("chromium", 1380), ("webkit", 390), ("firefox", 1120)]:
        check(pw, engine, width)
