import { readFile } from 'node:fs/promises'
import { validateCampus } from '../src/campus.js'

const path = process.argv[2] ?? 'data/demo/campus.geojson'
try {
  const buildings = validateCampus(JSON.parse(await readFile(path, 'utf8')))
  const count = buildings.reduce((sum, item) => sum + item.entrances.length, 0)
  console.log(path + ' • ' + buildings.length + ' buildings, ' + count + ' entrances')
} catch (error) {
  console.error(path + ' • ' + error.message)
  process.exitCode = 1
}
