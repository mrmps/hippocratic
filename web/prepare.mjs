import sharp from 'sharp'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { gunzipSync } from 'node:zlib'
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const web = fileURLToPath(new URL('.', import.meta.url))
const root = resolve(web, '..')
const room = join(root, 'dist/room')
const target = join(web, 'public')
const scenes = join(target, 'scenes')
const verify = process.argv.includes('--verify')

if (!['bench.json', 'writing.json', 'faces.css'].every(file => existsSync(join(room, file)))) {
  const python = join(root, '.venv/bin/python')
  execFileSync(existsSync(python) ? python : 'python3', ['scenes/render.py'], { cwd: root, stdio: 'inherit' })
}

mkdirSync(scenes, { recursive: true })
for (const name of readdirSync(room)) {
  if (name === 'bench.csv') continue
  if (/\.(woff2|zip|csv)$|LICENSE\.txt$/.test(name) || ['writing.json', 'bench.json'].includes(name)) {
    copyFileSync(join(room, name), join(target, name))
  }
}

const proof = join(root,'artifacts/misreads/proof.zip')
if (existsSync(proof)) {
  const folder = join(target,'misreads')
  mkdirSync(folder,{recursive:true})
  execFileSync('unzip',['-qo',proof,'-d',folder])
  copyFileSync(proof,join(folder,'proof.zip'))
}

for (const [trial, folder] of [['g01','shape'], ['g02','shape2']]) {
  const review = join(root, 'artifacts', folder, 'review.html')
  if (existsSync(review)) copyFileSync(review, join(target, trial + '.html'))
}

for (const [name, folder] of [['g03','transfer'], ['g04','transfer4']]) {
  copyFileSync(join(root, 'artifacts', folder, 'index.html'), join(target, name + '.html'))
}

const confusions = join(root, 'artifacts/confusions/index.html')
if (existsSync(confusions)) copyFileSync(confusions, join(target, 'confusions.html'))

const decisions = join(root,'artifacts/pair/fields.zip')
if (existsSync(decisions)) {
  const folder = join(target,'decisions')
  mkdirSync(folder,{recursive:true})
  execFileSync('unzip',['-qo',decisions,'-d',folder])
  for(const name of ['frame-0.png','frame-1.png','frame-2.png'])copyFileSync(join(root,'artifacts/pair',name),join(folder,name))
  copyFileSync(join(root,'artifacts/pair/D01.zip'),join(folder,'D01.zip'))
}

const roboto = join(root, 'compare/node_modules/@fontsource/roboto')
for (const subset of ['latin', 'greek']) {
  for (const weight of [400, 700]) {
    const name = `roboto-${subset}-${weight}-normal.woff2`
    copyFileSync(join(roboto, 'files', name), join(target, name))
  }
}
copyFileSync(join(roboto, 'LICENSE'), join(target, 'roboto-LICENSE.txt'))
for (const name of ['blind-1.png','blind-2.png','blind-3.png','search.csv.gz']) {
  copyFileSync(join(root,'artifacts/refine',name),join(target,name))
}
copyFileSync(join(root,'fonts/refined/HippocraticRefined.zip'),join(target,'HippocraticRefined.zip'))
const refined = join(root, 'fonts/refined/Refined-Regular.woff2')
if (existsSync(refined)) copyFileSync(refined, join(target, 'Refined-Regular.woff2'))

const { images, rows, prompts } = JSON.parse(readFileSync(join(room, 'bench.json'), 'utf8'))
const places = new Map(rows.map(([, place, , , index]) => [index, place]))
const base = new Map(rows.filter(r => r[2] === 'Base').map(r => [[r[0], r[1], r[3]].join('~'), r]))
const bundles = new Map()
const csv = []
const novaFiles = ['Nova-400.woff2', 'Nova-700.woff2', 'HippocraticNova.zip']
const novaReady = novaFiles.every(file => existsSync(join(root, 'fonts/nova', file))) &&
  ['table/nova.json.gz', 'table/nova.bin', 'nova-results.json'].every(file => existsSync(join(root, 'vision', file)))
if (novaReady) {
  copyFileSync(join(root,'fonts/nova/HippocraticNova-0.400-rc1.zip'),join(target,'HippocraticNova-0.400-rc1.zip'))
  for (const file of novaFiles) copyFileSync(join(root, 'fonts/nova', file), join(target, file))
  copyFileSync(join(root, 'vision/nova-results.json'), join(target, 'nova-results.json'))
  const lab = join(root, 'artifacts/interlab')
  mkdirSync(join(target, 'interlab'), { recursive: true })
  copyFileSync(join(lab, 'Hippocratic-reader-panel.zip'),join(target, 'Hippocratic-reader-panel.zip'))
  const python = join(root, '.venv/bin/python')
  execFileSync(existsSync(python) ? python : 'python3', ['-m', 'zipfile', '-e',
    join(lab, 'Hippocratic-100-strings.zip'), join(target, 'confirmation')])
  for (const name of readdirSync(lab)) {
    if (/^round\d+(-\d+\.png|\.json)$/.test(name) || ['audit.csv.gz','audit.json','geometry.json','search.csv.gz','medications.csv','padding.csv','padding.json'].includes(name)) {
      copyFileSync(join(lab, name), join(target, 'interlab', name))
    }
  }
}
let nova
for (const name of ['peers', 'refined', 'nova']) {
  if (name === 'nova' && !novaReady) continue
  const source = join(root, 'vision/table', name)
  if (!existsSync(source + '.json.gz')) continue
  const raw = gunzipSync(readFileSync(source + '.json.gz'))
  const extra = JSON.parse(raw)
  if (name === 'nova') nova = extra
  bundles.set(name + '.bin', readFileSync(source + '.bin'))
  for (const [id, place, font, side, idx, text, small, large, prompt] of extra.rows) {
    const ref = base.get([id, place, side].join('~'))
    if (!ref || ref[5] !== text) throw Error('Target mismatch ' + id)
    if (name === 'nova') continue
    const outcomes = [small, large].map((read, i) => {
      const matched = ref[6 + i] === text
      return read === text ? (matched ? 'both correct' : 'win') : (matched ? 'loss' : 'both wrong')
    })
    const instruction = typeof prompt === 'string' ? prompt : (extra.prompts || prompts)[prompt]
    if (instruction !== prompts[ref[8]]) throw Error('Prompt mismatch ' + id)
    csv.push([id, place, font, side, text, small, large, ...outcomes, extra.images[idx][0], instruction]
      .map(value => '"' + value.replaceAll('"', '""') + '"').join(',') + '\r\n')
  }
  images.push(...extra.images)
  writeFileSync(join(target, name + '.json'), raw)
}
writeFileSync(join(target, 'bench.csv'), readFileSync(join(room, 'bench.csv'), 'utf8') + csv.join(''))
const backgrounds = new Map(['film', 'pacs', 'inventory'].map(place =>
  [place, readFileSync(join(room, 'bench-' + place + '.png'))]
))

async function matches(image, key) {
  const pixels = await sharp(image).removeAlpha().raw().toBuffer().catch(() => null)
  return pixels && createHash('sha256').update(pixels).digest('hex') === key
}

async function extract(index) {
  const [key, file, start, length, patch] = images[index]
  if (!bundles.has(file) && !/^bench-(clinical|cut|id)-\d+\.bin$/.test(file)) throw Error('Unexpected bundle ' + file)
  if (!/^[a-f0-9]{64}$/.test(key)) throw Error('Invalid image key')
  const output = join(scenes, key + (patch ? '.png' : '.webp'))
  if (existsSync(output) && (!verify || await matches(output, key))) return
  if (!bundles.has(file)) bundles.set(file, readFileSync(join(room, file)))
  const bundle = bundles.get(file)
  if (start + length > bundle.length) throw Error('Invalid image index')
  let image = bundle.subarray(start, start + length)
  if (patch) {
    const [left, top] = patch
    image = await sharp(backgrounds.get(places.get(index))).composite([{ input: image, left, top }]).png().toBuffer()
  }
  if (!await matches(image, key)) throw Error('Image mismatch ' + key)
  writeFileSync(output, image)
}

for (let i = 0; i < images.length; i += 32) {
  await Promise.all(images.slice(i, i + 32).map((_, j) => extract(i + j)))
}
console.log((verify ? 'Verified ' : 'Prepared ') + images.length + ' clinical and identifier images')

const cropPath = join(root, 'vision/table/crops.json.gz')
if (existsSync(cropPath)) {
  const raw = gunzipSync(readFileSync(cropPath))
  const crops = JSON.parse(raw)
  if (nova) {
    crops.nova = { overlap: JSON.parse(readFileSync(join(target, 'nova-results.json'), 'utf8')).overlap || [] }
    const flags = {
      'maude-1752549~syringe': 'Tiny print with nearby marks. Both fonts missed on both models with tighter padding.',
      'maude-340956~syringe': 'The two volume labels are heavily blurred. Some model outputs include generation artifacts.',
      'maude-494732~syringe': 'Parts of a neighboring line are visible above the labels.',
      'maude-1079816~vial': 'The crop includes fragments above the strength.',
      'maude-17564476~ehr': 'Both names end in an ellipsis.'
    }
    for (const r of JSON.parse(readFileSync(join(target,'interlab/audit.json'),'utf8')).commonErrors) {
      const key = [r.case,r.setting].join('~')
      const model = r.model === '08b' ? '0.8B' : '2B'
      flags[key] = [flags[key], model + ' returned “' + r.output + '” in ' + r.fonts + ' of 16 fonts.'].filter(Boolean).join(' ')
    }
    crops.nova.flags = flags
    const pending = new Set(Object.keys(crops.rows).filter(key => key.endsWith('~Inter')))
    for (const [id, place, font, , index, , small, large] of nova.rows) {
      const peer = [id, place, 'Inter'].join('~')
      const key = [id, place, font].join('~')
      const [hash, , , , , boxes] = nova.images[index]
      if (font !== 'Nova' || !pending.delete(peer) || !boxes.length ||
          typeof small !== 'string' || typeof large !== 'string') throw Error('Invalid Nova crop ' + key)
      crops.rows[key] = [small, large]
      crops.hashes[key] = hash
      crops.boxes[key] = boxes
      if (crops.excluded.includes(peer)) crops.excluded.push(key)
    }
    if (pending.size) throw Error('Incomplete Nova benchmark')
  }
  const lines = ['case,setting,font,expected,Qwen3.5-0.8B,Qwen3.5-2B,scored,scene_rgb_sha256,boxes_xywh,prompt']
  for (const [key, outputs] of Object.entries(crops.rows)) {
    const [id, place, font] = key.split('~')
    const expected = base.get([id, place, 'a'].join('~'))[5]
    lines.push([id, place, font, expected, ...outputs, !crops.excluded.includes(key),
      crops.hashes[key], JSON.stringify(crops.boxes[key]), crops.prompt]
      .map(value => '"' + String(value).replaceAll('"', '""') + '"').join(','))
  }
  writeFileSync(join(target, 'crops.json'), JSON.stringify(crops))
  writeFileSync(join(target, 'crops.csv'), lines.join('\r\n') + '\r\n')
}
