"""Offline panel E2E with isolated, synthetic readers and an independent frame clock."""

import base64
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

PANEL = Path("dist/panel").resolve()
OUT = Path("dist/panel-check").resolve()
OUT.mkdir(parents=True, exist_ok=True)
manifest = json.loads((PANEL / "manifest.json").read_text())
forms = manifest["forms"]
with Path("web/public/crops.csv").open(newline="") as stream:
    references = {
        (r["case"], r["setting"], r["font"]): r
        for r in csv.DictReader(stream)
        if r["scored"] == "true"
    }
for name, trials in forms.items():
    html = (PANEL / f"Reader-{name}.html").read_text()
    embedded = json.loads(html.split("const forms=", 1)[1].splitlines()[0])
    assert list(embedded) == [name]
    for item, trial in zip(embedded[name], trials, strict=True):
        assert set(item) == {"src", "key", "place", "box"}
        assert all(item[k] == trial[k] for k in ("key", "place", "box"))
        assert (
            base64.b64decode(item["src"].split(",")[1])
            == (Path("web/public") / trial["src"]).read_bytes()
        )
for n in range(1, 5):
    a, b = forms[f"{n}A"], forms[f"{n}B"]
    assert (
        len(a)
        == len({t["key"] for t in a})
        == len({t["text"].casefold() for t in a})
        == 24
    )
    assert sum(t["font"] == "Nova" for t in a) == 12
    assert sum(x["src"] == y["src"] for x, y in zip(a, b)) == 1
    for x, y in zip(a, b, strict=True):
        assert x["key"] == y["key"] and x["text"] == y["text"]
        assert {x["font"], y["font"]} == {"Inter", "Nova"}
        assert x["box"] == y["box"]
        for t in [x, y]:
            case, setting, label = t["key"].split("~")
            ref = references[case, setting, t["font"]]
            expected = ref["expected"].split(" | ")[int(label)]
            if case == "maude-772389" and setting == "meter":
                expected = expected.split()[0]
            assert expected == t["text"]
            pixels = Image.open(Path("web/public") / t["src"]).convert("RGB").tobytes()
            assert hashlib.sha256(pixels).hexdigest() == ref["scene_rgb_sha256"]
assert len({tuple(t["font"] for t in forms[f"{n}A"]) for n in range(1, 5)}) > 1

PROBE = """
() => {
  const log = window.framesSeen = []
  function observe(t) {
    const el = document.querySelector('#scene')
    const visible = el && el.checkVisibility({opacityProperty:true, visibilityProperty:true})
    const prev = log.at(-1)
    if (visible) {
      if (!prev || prev.end) {
        const rect = el.getBoundingClientRect()
        log.push({start:t,src:el.src,width:rect.width,
            loaded:el.complete&&el.naturalWidth>0,text:document.body.innerText,alt:el.alt})
      }
    } else if (prev && !prev.end) {
      prev.end = t
    }
    requestAnimationFrame(observe)
  }
  requestAnimationFrame(observe)
}
"""


def button(page, label):
    return page.get_by_role("button", name=label, exact=True)


def capture(page, name):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.screenshot(
        path=OUT / f"{name}-{page.viewport_size['width']}.png", full_page=True
    )


def blind(text):
    assert not re.search(r"\b(Inter|Nova)\b", text, re.IGNORECASE), text


def simulate(browser, form, width):
    mobile = width == 390
    size = {"width": width, "height": 900}
    context = browser.new_context(offline=True, viewport=size, accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url) if r.url.startswith(("http:", "https:")) else None
        ),
    )
    page.goto((PANEL / ("Reader-" + form + ".html")).as_uri())
    capture(page, "setup")
    button(page, "Start test").click()
    page.evaluate(PROBE)
    exposure = []
    typed = []
    for i, trial in enumerate(forms[form]):
        show = button(page, "Show image")
        show.wait_for()
        assert not page.locator("#scene").is_visible()
        blind(page.locator("body").inner_text())
        show.click()
        page.wait_for_function("i=>window.framesSeen[i]?.loaded", arg=i, timeout=5000)
        interrupt = (mobile or form == "1A") and i == 0
        if interrupt:
            page.set_viewport_size({**size, "width": width - 10})
            button(page, "Continue").wait_for()
            page.set_viewport_size(size)
            capture(page, "interrupted")
        elif i == 1:
            capture(page, "flash")
        page.wait_for_function("i=>window.framesSeen[i]?.end", arg=i, timeout=5000)
        frame = page.evaluate("i=>window.framesSeen[i]", i)
        blind(frame["text"] + " " + frame["alt"])
        assert (
            base64.b64decode(frame["src"].split(",")[1])
            == (Path("web/public") / trial["src"]).read_bytes()
        )
        elapsed = round(frame["end"] - frame["start"], 1)
        if interrupt or abs(elapsed - manifest["ms"]) > 40:
            button(page, "Continue").click()
            exposure.append(None)
            typed.append("")
            continue
        exposure.append(elapsed)
        field = page.locator("#answer")
        field.wait_for(timeout=3000)
        assert not page.locator("#scene").is_visible() and field.input_value() == ""
        blind(page.locator("body").inner_text())
        if i == 1:
            capture(page, "response")
        value = trial["text"]
        if i == 1 and form == "1A":
            value = ""
        elif (i == 2 and form == "1A") or (i == 3 and form == "1B"):
            value = "<b>invalid</b>"
        typed.append(value)
        if value:
            field.fill(value)
            if i % 2:
                field.press("Enter")
            else:
                button(page, "Submit").click()
        else:
            button(page, "I missed it").click()
        if mobile:
            assert not errors, errors
            context.close()
            return exposure
    button(page, "Download responses").wait_for()
    blind(page.locator("body").inner_text())
    capture(page, "finish")
    with page.expect_download() as event:
        button(page, "Download responses").click()
    path = OUT / f"synthetic-{form}.json"
    event.value.save_as(path)
    result = json.loads(path.read_text())
    assert (
        result["form"] == form
        and result["version"] == manifest["version"]
        and result["ms"] == manifest["ms"]
    )
    for t, a, x, d in zip(forms[form], result["answers"], typed, exposure, strict=True):
        assert (
            t["key"] == a["key"] and a["typed"] == x and a["interrupted"] == (d is None)
        ), a
        if d is not None:
            assert abs(a["exposureMs"] - d) <= 25
    assert not errors, errors
    context.close()
    return exposure


def analyze(browser, timings):
    output = OUT / "synthetic-report.html"
    cli = [
        sys.executable,
        str(PANEL / "panel_results.py"),
        str(PANEL / "manifest.json"),
        "--out",
        str(output),
    ]
    first, second = [str(OUT / f"synthetic-1{side}.json") for side in "AB"]
    assert (
        subprocess.run(
            [*cli, first, first], check=False, capture_output=True
        ).returncode
        != 0
    )
    result = subprocess.run(
        [*cli, first, second], check=False, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    excluded = {
        i
        for i, (x, y) in enumerate(zip(timings["1A"], timings["1B"]))
        if (x is None or y is None) and forms["1A"][i]["src"] != forms["1B"][i]["src"]
    }
    assert 0 in excluded and len(excluded) <= 3
    assert (
        report["reader_pairs"] == 1
        and report["scored"] == 23 - len(excluded)
        and report["controls"] == 1
        and report["excluded"] == len(excluded)
    ), report
    misses = [
        forms[form][i]["font"]
        for form, i in [("1A", 1), ("1A", 2), ("1B", 3)]
        if i not in excluded
    ]
    assert (
        report["both_correct"] == report["scored"] - len(misses)
        and report["both_missed"] == 0
    )
    assert report["wins"] == misses.count("Inter") and report["losses"] == misses.count(
        "Nova"
    )
    page = browser.new_page(offline=True)
    page.goto(output.as_uri())
    assert page.locator("#readers tbody tr").count() == 1
    assert page.locator("#targets tbody tr").count() == 23
    assert page.locator("#controls tbody tr").count() == 1
    assert page.get_by_text("invalid", exact=True).count() == 0
    capture(page, "report")
    return report


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    timings = {key: simulate(browser, key, 1360) for key in ["1A", "1B"]}
    timings["mobile"] = simulate(browser, "2A", 390)
    summary = analyze(browser, timings)
    browser.close()
result = {"synthetic": True, "observedMs": timings, "report": summary}
(OUT / "check.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)
