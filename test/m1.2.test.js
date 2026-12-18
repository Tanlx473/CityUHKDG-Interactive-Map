import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { Script } from 'node:vm'
import { render } from '../milestones/m1.2/render.js'

const root = new URL('../milestones/m1.2/', import.meta.url)
const read = file => readFileSync(new URL(file, root), 'utf8')
const outlines = JSON.parse(read('data/building-outlines.json'))
const scene = JSON.parse(read('data/scene.json'))

test('M1.2 viewer is reproducible without the local planning inputs', () => {
  const html = read('CityUHKDG-M1.2.html')
  assert.equal(html, render())
  assert.doesNotMatch(html, /__MAP_DATA__|https?:\/\/|\.pdf\b|originEN_m|eastOffset|northOffset|certRead|sourcePmid/i)
  const scripts = [...html.matchAll(/<script>([\s\S]+?)<\/script>/g)]
  assert.ok(scripts.length)
  new Script(scripts.map(m => m[1]).join('\n'))
  assert.deepEqual(Object.keys(outlines).sort(), ['adminRoof', 'fills', 'halls'])
  assert.deepEqual(Object.keys(scene).sort(), ['markers', 'meta', 'region', 'road', 'unassigned'])
})

test('M1.2 retains the full 24 rings, building associations and displayed layers', () => {
  const { fills, halls, adminRoof } = outlines
  assert.equal(fills.length, 24)
  assert.equal(fills.flat().length, 664)
  assert.equal(fills[20].length, 512)
  assert.equal(halls.length, 4)
  assert.equal(scene.road.length, 94)
  const paths = scene.meta.flatMap(b => b.paths)
  assert.equal(paths.length, 17)
  assert.deepEqual([...paths, ...scene.unassigned].sort((a,b) => a-b), fills.map((_,i) => i))
  for (const ring of [...fills, ...halls, adminRoof, scene.region]) {
    assert.ok(ring.length >= 3)
    assert.ok(ring.every(p => p.length === 2 && p.every(n => Number.isFinite(n) && Math.abs(n) < 1000)))
  }
})

test('M1.2 separates plan numbers, names, unlocated entries and entrance markers', () => {
  const { meta, markers } = scene
  assert.equal(meta.length, 17)
  assert.equal(new Set(meta.map(row => row.id)).size, 17)
  assert.equal(meta.filter(row => row.state === 'single').length, 10)
  assert.equal(meta.find(row => row.id === 'dg-p1-03').nameZh, '学术楼五座')
  assert.equal(meta.find(row => row.id === 'dg-p1-05').nameZh, '学术楼三座')
  assert.deepEqual(meta.find(row => row.id === 'dg-p1-17').paths, [])
  assert.deepEqual(markers.map(m => m.key), ['E', 'S'])
  assert.ok(markers.every(m => !('entrance' in m)))
})
