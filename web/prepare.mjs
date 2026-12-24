import { gunzipSync } from 'node:zlib'
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const web = fileURLToPath(new URL('.', import.meta.url))
const root = resolve(web, '..')
const room = join(root, 'dist/room')
const target = join(web, 'public')
const theme = join(web, 'arene.css')

if (!['index.html', 'bench.json', 'writing.json', 'faces.css', 'sheet.jpg'].every(file => existsSync(join(room, file)))) {
  const python = join(root, '.venv/bin/python')
  execFileSync(existsSync(python) ? python : 'python3', ['scenes/render.py'], { cwd: root, stdio: 'inherit' })
}

mkdirSync(target, { recursive: true })
if (existsSync(theme)) copyFileSync(theme, join(target, 'arene.css'))

for (const entry of readdirSync(room, { withFileTypes: true })) {
  const name = entry.name
  if (!entry.isFile() || name.startsWith('.') || ['signals.html', 'indicators.bin', 'indicators.json'].includes(name)) continue
  const input = join(room, name)
  const output = join(target, name === 'index.html' ? 'clinical.html' : name)
  if (!name.endsWith('.html')) {
    copyFileSync(input, output)
    continue
  }

  let html = readFileSync(input, 'utf8')
    .replaceAll('href="./"', 'href="/clinical.html"')
    .replaceAll('href="?scope=', 'href="/clinical.html?scope=')
    .replaceAll('href="signals.html"', 'href="/"')
  if (existsSync(theme) && (name === 'index.html' || name === 'id.html')) {
    html = html.replace('<body', '<link rel="stylesheet" href="/arene.css">\n<body')
  }
  writeFileSync(output, html)
}

const manifest = gunzipSync(readFileSync(join(root, 'vision/table/indicators.json.gz')))
const { images } = JSON.parse(manifest)
const bundle = readFileSync(join(root, 'vision/table/indicators.bin'))
writeFileSync(join(target, 'indicators.json'), manifest)
mkdirSync(join(target, 'scenes'), { recursive: true })
for (const [key, , start, length] of images) {
  if (!/^[a-f0-9]{64}$/.test(key) || start + length > bundle.length) throw Error('Invalid image index')
  writeFileSync(join(target, 'scenes', key + '.webp'), bundle.subarray(start, start + length))
}
