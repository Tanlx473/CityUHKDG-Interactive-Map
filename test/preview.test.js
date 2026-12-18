import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { validateCampus } from '../src/campus.js'
import { scene } from '../preview/scene.js'
import { searchBuildings } from '../preview/viewer.js'

const sample = readFileSync(new URL('../data/demo/campus.geojson', import.meta.url), 'utf8')
const buildings = validateCampus(JSON.parse(sample))

test('search handles Chinese, English, aliases, codes and empty results', () => {
  for (const [term, code] of [
    ['体育', 'P01'], ['lIBrary', 'A01'], ['学活', 'S01'], ['  a02 ', 'A02'], ['gym', 'P01'],
  ]) {
    assert.deepEqual(searchBuildings(buildings, term).map(b => b.code), [code])
  }
  assert.deepEqual(searchBuildings(buildings, 'missing'), [])
  assert.deepEqual(searchBuildings(buildings, ' '), buildings)
})

test('only the tilted view extrudes the footprint using the building height', () => {
  for (const tilted of [false, true]) {
    const { shapes } = scene(buildings, tilted)
    for (const b of buildings) {
      const shape = shapes.find(s => s.id === b.id)
      assert.equal(shape.doors.length, b.entrances.length)
      assert.equal(shape.walls.length > 0, tilted)
      const elevation = shape.base[0][1] - shape.roof[0][1]
      assert.ok(Math.abs(elevation - (tilted ? b.heightM * Math.sqrt(3) / 2 : 0)) < 1e-8)
    }
  }
})

test('labels lie inside the roofs, including the concave teaching building', () => {
  for (const tilted of [false, true]) {
    for (const { roof, label: [x, y], id } of scene(buildings, tilted).shapes) {
      let winding = 0
      for (let i = 1; i < roof.length; i++) {
        const [a, b] = roof[i - 1], [c, d] = roof[i]
        const side = (c - a) * (y - b) - (d - b) * (x - a)
        if (b <= y && d > y && side > 0) winding++
        if (b > y && d <= y && side < 0) winding--
      }
      assert.notEqual(winding, 0, id + ' label outside the footprint')
    }
  }
})
