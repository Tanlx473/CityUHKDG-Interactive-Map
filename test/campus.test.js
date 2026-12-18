import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { validateCampus } from '../src/campus.js'

const sample = readFileSync(new URL('../data/demo/campus.geojson', import.meta.url), 'utf8')
const fixture = () => JSON.parse(sample)

test('demo identifies itself and every building has a usable entrance', () => {
  const campus = fixture()
  assert.equal(campus.metadata.synthetic, true)
  const buildings = validateCampus(campus)
  assert.equal(buildings.length, 4)
  assert.ok(buildings.every(b => b.entrances.length > 0))
  assert.equal(buildings.flatMap(b => b.entrances).length, 5)
})

test('entrances stay attached when features are reordered and a building is renamed', () => {
  const campus = fixture()
  campus.features.find(f => f.id === 'demo-library').properties.nameZh = '新馆'
  campus.features.reverse()
  const library = validateCampus(campus).find(b => b.nameZh === '新馆')
  assert.deepEqual(library.entrances.map(e => e.nameZh).sort(), ['东门', '南门'])
})

for (const [name, change, expected] of [
  ['missing source', data => { delete data.metadata.source }, /source/],
  ['duplicate ID', (_, b) => { b.id = 'demo-teaching' }, /duplicate id/],
  ['ambiguous code', (_, b) => { b.properties.code = 'a02' }, /duplicate building code/],
  ['zero height', (_, b) => { b.properties.heightM = 0 }, /heightM/],
  ['invalid latitude', (_, b, e) => { e.geometry.coordinates = [22, 113] }, /latitude/],
  ['unclosed outline', (_, b) => b.geometry.coordinates[0].pop(), /closed/],
  ['wrong winding', (_, b) => b.geometry.coordinates[0].reverse(), /winding/],
  ['intersecting outline', (_, b) => {
    b.geometry.coordinates = [[[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]]]
  }, /self-intersecting/],
  ['dangling entrance', (_, b, e) => { e.properties.buildingId = e.id }, /unknown buildingId/],
]) {
  test('rejects ' + name, () => {
    const data = fixture()
    change(data, data.features.find(f => f.id === 'demo-library'),
      data.features.find(f => f.id === 'demo-library-south'))
    assert.throws(() => validateCampus(data), expected)
  })
}
