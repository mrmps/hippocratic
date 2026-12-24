"""Exercise the local Next review against the staged model outputs and images."""
import csv
import hashlib
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:3417/'
out = Path('dist/table-check')
out.mkdir(parents=True, exist_ok=True)
public = Path('web/public')
report = {}
errors = []


def choose(page, label, item):
    page.locator('[data-slot=select-content]:visible').first.wait_for(state='hidden')
    page.get_by_role('combobox', name=label, exact=True).click()
    page.locator('[data-slot=select-content][data-open]:not([data-starting-style])').wait_for()
    page.locator("[data-slot=select-content][data-open]").get_by_role('option', name=item, exact=True).click()


def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in [1360, 390]:
        page = browser.new_page(viewport={'width': width, 'height': 1000})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_selector('tbody tr:first-child .scene i')
        assert '117 cases · 583 rows' in page.get_by_role('status').inner_text()
        assert '.10' in page.locator('.truth').first.inner_text()
        assert page.locator('tbody tr:first-child .reading code').all_text_contents() == ['.10']*8
        assert page.locator('tbody tr:first-child .fontName').all_text_contents() == [
            'Arial', 'Hippocratic Refined', 'Hippocratic Clinical', 'Verdana']
        check_width(page)
        page.screenshot(path=out/f'next-{width}.png')
        page.get_by_role('button', name='One-character splits').click()
        page.wait_for_selector('tbody tr:first-child .reading mark')
        assert page.locator('tbody tr:first-child td:nth-child(3) .reading [data-variant=destructive], tbody tr:first-child td:nth-child(3) .reading [data-variant=success]').count()
        page.screenshot(path=out/f'character-{width}.png')
        choose(page, 'Reference font', 'Tahoma')
        choose(page, 'Comparison 1', 'Inter')
        assert page.locator('.fontName').first.inner_text() == 'Tahoma'
        page.get_by_role('button', name='Regressions').click()
        page.wait_for_selector('tbody .reading [data-variant=destructive]')
        page.get_by_role('button', name='All rows').click()
        choose(page, 'Evaluation set', 'Held out')
        assert '142 rows' in page.get_by_role('status').inner_text()
        page.get_by_role('button', name='Clear filters').click()
        page.get_by_role('textbox', name='Search cases').fill('hydroxyzine')
        page.wait_for_selector('tbody tr:first-child .truth:has-text("hydroxyzine")')
        page.screenshot(path=out/f'pair-{width}.png')
        page.get_by_role('button', name='Clear filters').click()
        page.wait_for_selector('tbody tr:first-child .truth:has-text(".10")')
        page.locator('tbody tr').last.scroll_into_view_if_needed()
        page.wait_for_selector('tbody tr:nth-child(37)')
        page.goto(url+'?q=31.4')
        meter = page.locator('[id="maude-624911~meter~a"]')
        meter.wait_for()
        assert meter.locator('.reading code').all_text_contents()==['31.4']*8
        meter.screenshot(path=out/f'meter-crop-{width}.png')
        page.get_by_role('link',name='View original readings').click()
        page.get_by_text('Full scene · original run').wait_for()
        assert meter.locator('.reading code').all_text_contents()==['08:46 11/03','31.4']*4
        meter.screenshot(path=out/f'meter-scene-{width}.png')
        page.goto(url+'?q=metoprolol')
        clipped=page.locator('[id="maude-17564476~ehr~a"]')
        clipped.wait_for()
        assert clipped.get_by_text('Unscored',exact=True).count()==8
        page.goto(url+'id.html')
        page.wait_for_selector('tbody tr:first-child .scene i')
        check_width(page)
        assert '437 cases · 1748 rows' in page.get_by_role('status').inner_text()
        assert page.locator('tbody tr:first-child .fontName').nth(1).inner_text() == 'Hippocratic ID'
        page.screenshot(path=out/f'identifiers-{width}.png')
        page.goto(url+'?view=stats')
        check_width(page)
        report['clinical_fonts'] = page.get_by_role('table', name='All fonts').locator('tbody tr').count()
        assert report['clinical_fonts'] == 15
        page.screenshot(path=out/f'stats-{width}.png')
        assert page.get_by_role('table',name='Input comparison').locator('tbody tr').count()==2
        assert ' / 1164' in page.get_by_role('table',name='All fonts').inner_text()
        page.get_by_role('link',name='Original design search and aesthetic review').click()
        page.get_by_role('link',name='See the three held-out fixes vs Clinical').click()
        page.wait_for_selector('tbody tr:first-child .scene i')
        assert page.locator('tbody tr').count()==3
        assert set(page.locator('.truth div:first-child b').all_text_contents())=={'carbidopa','amlodipine','Risperdal'}
        page.screenshot(path=out/f'held-{width}.png')
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto(url+'clinical.html')
    report['server_rendered_rows'] = page.locator('tbody tr').count()
    assert report['server_rendered_rows'] > 0
    browser.close()
assert not errors, errors
with (public/'crops.csv').open(newline='') as file:
    crops=list(csv.DictReader(file))
assert len({(r['case'],r['setting'],r['font']) for r in crops})==len(crops)==583*15
meter=[r for r in crops if r['case']=='maude-624911' and r['setting']=='meter']
assert len(meter)==15 and all(r['Qwen3.5-0.8B']==r['Qwen3.5-2B']=='31.4' for r in meter)
report['meter_correct']=len(meter)*2
report['scored_crop_readings']=2*sum(r['scored']=='true' for r in crops)
assert report['scored_crop_readings']==582*15*2
seen = set()
for dataset in ['bench','peers','refined']:
    path = public/(dataset+'.json')
    if dataset=='refined' and not path.exists():
        continue
    manifest = json.loads(path.read_text())
    for key, _, _, _, patch, boxes in manifest['images']:
        assert boxes
        if key in seen:
            continue
        seen.add(key)
        image = Image.open(public/'scenes'/(key+('.png' if patch else '.webp'))).convert('RGB')
        assert hashlib.sha256(image.tobytes()).hexdigest() == key
    report[dataset] = len(manifest['rows'])
report['verified_images'] = len(seen)
(out/'next.json').write_text(json.dumps(report, indent=2))
print(report)
