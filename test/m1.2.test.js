import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { Script } from 'node:vm'

const stage = new URL('../milestones/m1.2/', import.meta.url)
const read = file => readFileSync(new URL(file, stage), 'utf8').replace(/^\uFEFF/, '')

test('M1.2 template has an empty data slot and valid browser scripts', () => {
  const template = read('viewer.template.html')
  assert.equal(template.split('__MAP_DATA__').length, 2)
  assert.match(template, /<script id="dataset" type="application\/json">__MAP_DATA__<\/script>/)
  const scripts = [...template.matchAll(/<script>([\s\S]+?)<\/script>/g)]
  assert.ok(scripts.length)
  new Script(scripts.map(m => m[1]).join('\n'))
})

test('M1.2 keeps building labels distinct and records no verified entrances', () => {
  // The columns up to verified_entrances are unquoted, with no embedded commas.
  const [header, ...rows] = read('data/catalog.csv').trim().split(/\r?\n/)
  const names = header.split(',')
  const objects = rows.map(row => {
    const fields = row.split(',')
    return Object.fromEntries(names.map((name, i) => [name, fields[i]]))
  })
  assert.equal(objects.length, 17)
  assert.equal(new Set(objects.map(row => row.id)).size, 17)
  assert.equal(objects.filter(row => row.status === 'single').length, 10)
  assert.ok(objects.every(row => row.verified_entrances === '0'))
  assert.equal(objects.find(row => row.id === 'dg-p1-03').display_zh, '学术楼五座')
  assert.equal(objects.find(row => row.id === 'dg-p1-05').display_zh, '学术楼三座')
  assert.equal(objects.find(row => row.id === 'dg-p1-17').path_indices, '')
  const [, ...doors] = read('data/entrance-template.csv').trim().split(/\r?\n/)
  assert.equal(doors.length, 2)
  assert.ok(doors.every(row => /^[ES],dg-p1-02,.*?,需现场核查,+(?:\r)?$/.test(row)))
})
