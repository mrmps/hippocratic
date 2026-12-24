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
with (public/'crops.csv').open(newline='') as file:
    crops=list(csv.DictReader(file))
has_nova=Path('vision/table/nova.json.gz').exists()
font_count=16 if has_nova else 15
default_fonts=['Inter','Hippocratic Nova','Arial','Hippocratic Refined'] if has_nova else [
    'Arial','Hippocratic Refined','Hippocratic Clinical','Verdana']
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
        assert page.locator('tbody tr:first-child .fontName').all_text_contents() == default_fonts
        if has_nova:
            assert page.get_by_role('link',name='Font kit').get_attribute('href')=='/HippocraticNova.zip'
            assert page.evaluate('''async () => (await document.fonts.load('14px Nova')).length>0''')
            assert page.locator('tbody tr:first-child .reading code').all_text_contents()[:2]==['.10']*2
        else:
            assert page.locator('tbody tr:first-child .reading code').all_text_contents()==['.10']*8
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
        values=meter.locator('.reading code').all_text_contents()
        if has_nova:
            reading=next(r for r in crops if r['case']=='maude-624911' and r['setting']=='meter' and r['font']=='Nova')
            assert values==['31.4']*2+[reading['Qwen3.5-0.8B'],reading['Qwen3.5-2B']]+['31.4']*4
        else:
            assert values==['31.4']*8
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
        assert report['clinical_fonts'] == font_count
        if has_nova:
            held=set(json.loads((public/'bench.json').read_text())['held'])
            model_hits=[sum(r[m]==r['expected'] for r in crops if r['case'] in held and r['scored']=='true' and r['font']=='Nova')
                        for m in ('Qwen3.5-0.8B','Qwen3.5-2B')]
            table=page.get_by_role('table',name='Held-out readings')
            assert table.locator('tbody td:nth-child(4)').all_text_contents()==list(map(str,[*model_hits,sum(model_hits)]))
            report['nova_held']=model_hits
            assert page.get_by_role('table',name='Input comparison').locator('tbody td:nth-child(2)').all_text_contents()==['8730']*2
        page.screenshot(path=out/f'stats-{width}.png')
        assert page.get_by_role('table',name='Input comparison').locator('tbody tr').count()==2
        assert ' / 1164' in page.get_by_role('table',name='All fonts').inner_text()
        if has_nova:
            assert page.get_by_role('table',name='Robustness checks').locator('tbody tr').count()==3
            page.get_by_role('heading',name='Test quality').evaluate('el=>el.scrollIntoView()')
            page.screenshot(path=out/f'audit-{width}.png')
            page.get_by_role('link',name='Review flagged examples').click()
            page.wait_for_selector('tbody tr:first-child .scene i')
            assert page.locator('.evidence:has-text("Review note")').count()>0
            check_width(page)
            page.screenshot(path=out/f'flagged-{width}.png')
            page.goto(url+'?view=stats')
            search=json.loads((public/'nova-results.json').read_text())
            ranking=page.get_by_role('table',name='Nova design search')
            assert ranking.locator('tbody tr').count()==len(search['candidates'])
            assert ranking.locator('tbody th').first.inner_text()==search['winner']
            assert all((public/path.lstrip('/')).is_file() for path in ranking.locator('a').evaluate_all(
                "links=>links.map(link=>link.pathname)"))
            page.locator('.trial').evaluate('el=>el.scrollIntoView()')
            page.screenshot(path=out/f'nova-search-{width}.png')
            page.get_by_role('link',name='142 placements').click()
            page.wait_for_selector('tbody tr:first-child .scene i')
            assert '142 rows · Hippocratic Nova vs Inter' in page.get_by_role('status').inner_text()
            page.screenshot(path=out/f'nova-held-{width}.png')
            page.goto(url+'?view=stats')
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
assert len({(r['case'],r['setting'],r['font']) for r in crops})==len(crops)==583*font_count
meter=[r for r in crops if r['case']=='maude-624911' and r['setting']=='meter']
assert len(meter)==font_count and all(r['Qwen3.5-0.8B']==r['Qwen3.5-2B']=='31.4' for r in meter if r['font']!='Nova')
report['meter_correct']=sum(r[m]=='31.4' for r in meter for m in ('Qwen3.5-0.8B','Qwen3.5-2B'))
report['scored_crop_readings']=2*sum(r['scored']=='true' for r in crops)
assert report['scored_crop_readings']==582*font_count*2
seen = set()
for dataset in ['bench','peers','refined']+(['nova'] if has_nova else []):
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
