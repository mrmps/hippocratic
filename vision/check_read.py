"""Run timed synthetic browser trials against the live /read UI in fresh contexts."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path('dist/read-check')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'http://127.0.0.1:3417/read'
SCENE = 'img[alt="Clinical scene"]'
FONTS = {'Inter', 'Nova'}
reference = {}
targets = {}
with Path('web/public/crops.csv').open(newline='') as file:
    for row in csv.DictReader(file):
        if row['font'] not in FONTS or row['scored'] != 'true':
            continue
        source = '/scenes/' + row['scene_rgb_sha256'] + '.webp'
        reference[row['case'], row['setting'], row['font']] = source, json.loads(row['boxes_xywh'])
        assert targets.setdefault(source, row['expected']) == row['expected']

# Observe rendered frames independently of the app's own timer.
PROBE = """
selector => {
  const log = window.framesSeen = []
  function observe(t) {
    const el = document.querySelector(selector)
    const visible = el && el.checkVisibility({opacityProperty:true, visibilityProperty:true})
    const prev = log.at(-1)
    if (visible) {
      if (!prev || prev.end) {
        const rect = el.getBoundingClientRect()
        log.push({start:t, src:el.getAttribute('src'), width:rect.width, height:rect.height,
          loaded:el.complete && el.naturalWidth>0, text:document.body.innerText})
      }
    } else if (prev && !prev.end) {
      prev.end = t
    }
    requestAnimationFrame(observe)
  }
  requestAnimationFrame(observe)
}
"""


def button(page, name):
    return page.get_by_role('button', name=name, exact=True)


def check_blind(text):
    assert not re.search(r'\b(Inter|Nova|Hippocratic Nova)\b', text, re.I), text


def capture(page, name):
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.screenshot(path=OUT/f'{name}-{page.viewport_size["width"]}.png', full_page=True)


def trial(page, index, duration):
    show = button(page, 'Show image')
    show.wait_for()
    image = page.locator(SCENE)
    assert not image.is_visible()
    cue = image.locator('..').locator('span')
    marker = cue.bounding_box()
    check_blind(page.locator('body').inner_text())
    if index == 1:
        page.keyboard.press('Space')
    else:
        show.click()
    page.wait_for_function('(i)=>window.framesSeen[i]?.loaded', arg=index, timeout=5000)
    if not index:
        capture(page, 'flash')
    prompt = page.get_by_role('textbox', name='What did you see?')
    prompt.wait_for()
    assert not image.is_visible()
    page.wait_for_function('(i)=>window.framesSeen[i]?.end', arg=index)
    frame = page.evaluate('i=>window.framesSeen[i]', index)
    assert frame['loaded'] and frame['width'] > 0 and abs(frame['width']/frame['height'] - 2) < .02, frame
    check_blind(frame.pop('text'))
    check_blind(page.locator('body').inner_text())
    assert abs(frame['end'] - frame['start'] - duration) <= 40, frame
    page.wait_for_function("document.activeElement.matches('input,textarea')")
    assert prompt.input_value() == ''
    if index == 0:
        capture(page, 'response')
    fields = targets[frame['src']].split(' | ')
    slot = 0
    if len(fields) == 2:
        box = image.locator('..').bounding_box()
        x = (marker['x'] + marker['width']/2 - box['x']) * 320 / box['width']
        y = (marker['y'] + marker['height']/2 - box['y']) * 160 / box['height']
        boxes = next(b for src,b in reference.values() if src == frame['src'])
        slot = min(range(2), key=lambda i: abs(boxes[i][0]+boxes[i][2]/2-x)+abs(boxes[i][1]+boxes[i][3]/2-y))
    expected = fields[slot]
    if len(next(b for src,b in reference.values() if src == frame['src'])) == 2:
        expected = expected.removesuffix(' mmol/L')
    typed = ['', 'wrong'][index] if index < 2 else expected
    if typed:
        prompt.fill(typed)
        if index % 2:
            prompt.press('Enter')
        else:
            button(page, 'Submit').click()
    else:
        button(page, 'I missed it').click()
    return frame, typed


def run(browser, width, duration):
    context = browser.new_context(viewport={'width':width,'height':950}, accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    button(page, '6 pairs').click()
    button(page, f'{duration} ms').click()
    assert button(page, '6 pairs').get_attribute('aria-pressed') == 'true'
    assert button(page, f'{duration} ms').get_attribute('aria-pressed') == 'true'
    page.evaluate('Promise.all(document.getAnimations().map(a => a.finished.catch(() => {})))')
    capture(page, 'setup')
    button(page, 'Start test').click()
    page.evaluate(PROBE, SCENE)
    observations = [trial(page, i, duration) for i in range(12)]
    page.get_by_role('heading', name='Your reading results').wait_for()
    assert page.evaluate('framesSeen.length') == 12
    capture(page, 'results')
    with page.expect_download() as download:
        button(page, 'Download JSON').click()
    dest = OUT/f'synthetic-{width}.json'
    download.value.save_as(dest)
    data = json.loads(dest.read_text())
    answers = data['answers']
    pairs = defaultdict(list)
    for answer, (frame, typed) in zip(answers, observations, strict=True):
        src, font = answer['src'], answer['font']
        case, setting, label = answer['key'].split('~')
        ref_src, boxes = reference[case, setting, font]
        expected = targets[src].split(' | ')[int(label)]
        if case == 'maude-772389' and setting == 'meter':
            expected = expected.split()[0]
        assert answer['typed'] == typed and answer['text'] == expected
        assert frame['src'] == src == ref_src and answer['box'] == boxes[int(label)]
        assert not answer['interrupted'] and answer['responseMs'] >= 0
        assert abs(answer['exposureMs'] - duration) <= 40
        assert abs(answer['exposureMs'] - (frame['end'] - frame['start'])) < 25
        pairs[answer['key']].append(font)
    assert len(pairs) == 6 and all(set(pair) == FONTS for pair in pairs.values())
    assert len(set(a['text'].lower() for a in answers)) == 6
    assert len(set(a['id'] for a in answers)) == 6
    for a in answers[:6]:
        other = next(b for b in answers[6:] if b['key']==a['key'])
        assert a['cue']==other['cue'] and answers.index(other)-answers.index(a)>=3
    assert sum(fonts[0]=='Nova' for fonts in pairs.values()) == 3
    assert page.locator('article').count() == 6
    assert page.get_by_text('Skipped', exact=True).count() == 1
    assert page.get_by_text('wrong', exact=True).count() == 1
    correct = sum(a['typed'] == a['text'] for a in answers)
    assert page.locator('article').get_by_text('Correct', exact=True).count() == correct
    page.get_by_role('button', name=re.compile('^Both correct ')).click()
    assert page.locator('article').count() == sum(
        all(a['typed'] == a['text'] for a in answers if a['key'] == key) for key in pairs
    )
    button(page, 'New test').click()
    button(page, 'Start test').wait_for()
    page.reload()
    page.get_by_role('button', name=re.compile('Review$')).click()
    page.get_by_role('heading', name='Your reading results').wait_for()
    button(page, 'New test').click()
    # Seed independent, repeated, interrupted and incompatible sessions in this isolated profile.
    page.evaluate('''run => {
      const make = (id, offset, options={}) => ({
        ...run, id, finishedAt:run.finishedAt-offset, ...options
      })
      const earlier = run.answers.slice(0,3).map(a=>a.key)
      const older = run.answers.filter(a=>earlier.includes(a.key))
      const sessions = [run,
        make('repeat',1,{answers:older.filter(a=>a.key===earlier[0])}),
        make('otherFlash',2,{ms:800,answers:older.filter(a=>a.key===earlier[1])}),
        make('otherWidth',3,{answers:older.filter(a=>a.key===earlier[2]).map(a=>({...a,width:320}))}),
        make('interrupted',4,{answers:run.answers.filter(a=>a.key===run.answers[3].key).map(a=>({...a,interrupted:true}))})
      ]
      localStorage.setItem('hippocratic.read.nova.1',JSON.stringify(sessions))
    }''',data)
    page.reload()
    page.get_by_role('button', name=re.compile('Review$')).first.click()
    button(page, 'Combine matching tests').click()
    page.get_by_text('3 of 4 pairs scored', exact=False).wait_for()
    assert page.locator('article').count() == 4
    assert page.get_by_text('Interrupted', exact=True).count() == 2
    capture(page, 'combined')
    with page.expect_download() as combined:
        button(page, 'Download JSON').click()
    export = json.loads(combined.value.path().read_text())
    assert {p['sessionId'] for p in export['pairs']} == {'repeat','interrupted',data['id']}
    assert len(export['pairs']) == 4
    button(page, 'This test only').click()
    assert page.locator('article').count() == 6
    button(page, 'New test').click()
    button(page, 'Start test').click()
    button(page, 'Show image').click()
    page.get_by_text('Keep looking at the box.').wait_for()
    page.set_viewport_size({'width':width-5,'height':950})
    button(page, 'Continue').wait_for()
    capture(page, 'interrupted')
    button(page, 'Continue').click()
    button(page, 'Exit test').click()
    button(page, 'Discard test').click()
    button(page, 'Clear history').click()
    button(page, 'Delete saved results').click()
    assert not page.get_by_text('Previous tests').is_visible()
    assert not errors, errors
    context.close()
    return {'width':width, 'durationMs':duration, 'sequence':[a['key'] for a in answers],
            'observedMs':[round(f['end']-f['start'],1) for f,_ in observations]}


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    report = [run(browser, 1360, 500), run(browser, 390, 200)]
    browser.close()
assert report[0]['sequence'] != report[1]['sequence']
(OUT/'report.json').write_text(json.dumps(report, indent=2)+'\n')
print(report)
