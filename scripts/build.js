import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { validateCampus } from '../src/campus.js'
import { scene } from '../preview/scene.js'

const read = path => readFile(new URL('../' + path, import.meta.url), 'utf8')
const data = JSON.parse(await read('data/demo/campus.geojson'))
const buildings = validateCampus(data)
if (!data.metadata.synthetic) throw new Error('The demo build only accepts synthetic data')

// Embed data and assets so the preview also works over file:// without a server.
const assets = {
  css: await read('preview/style.css'),
  js: await read('preview/viewer.js'),
  json: JSON.stringify({
    buildings,
    views: { model: scene(buildings, true), plan: scene(buildings, false) },
  }).replaceAll('<', '\\u003c'),
}
const html = (await read('preview/index.html')).replace(/{{(css|js|json)}}/g, (_, key) => assets[key])
const dir = new URL('../dist/', import.meta.url)
await mkdir(dir, { recursive: true })
await writeFile(new URL('index.html', dir), html)
console.log('Built dist/index.html')
