// Rebuild the self-contained viewer using only the display data in Git.
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'

const file = path => new URL(path, import.meta.url)
const read = path => readFileSync(file(path), 'utf8')

export function render() {
  const { fills, halls, adminRoof } = JSON.parse(read('data/building-outlines.json'))
  const { meta, region, road, unassigned, markers } = JSON.parse(read('data/scene.json'))
  const data = { fills, halls, adminRoof, meta, region, road, unassigned, markers }
  const template = read('viewer.template.html')
  if (template.split('__MAP_DATA__').length !== 2) throw Error('Missing or duplicate data slot')
  const payload = JSON.stringify(data).replaceAll('<', '\\u003c')
  return template.replace('__MAP_DATA__', () => payload)
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const html = render()
  const target = 'CityUHKDG-M1.2.html'
  if (process.argv.includes('--check')) {
    if (read(target) !== html) throw Error('Run npm run build:m1.2 to refresh the standalone viewer')
  } else {
    writeFileSync(file(target), html)
    console.log('Built milestones/m1.2/' + target)
  }
}
