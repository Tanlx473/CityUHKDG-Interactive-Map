// Only the subset of GeoJSON needed for a building and its outdoor entrances.
const nonblank = value => typeof value === 'string' && value.trim().length > 0
const same = (a, b) => a[0] === b[0] && a[1] === b[1]
const cross = (a, b, c) =>
  (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

function check(condition, message) {
  if (!condition) throw new Error(message)
}

function position(point, id) {
  check(Array.isArray(point) && point.length === 2 && point.every(Number.isFinite)
    && Math.abs(point[0]) <= 180 && Math.abs(point[1]) <= 90,
    id + ': expected [longitude, latitude] in degrees')
}

function intersects(a, b, c, d) {
  // Bounding boxes distinguish disjoint collinear edges.
  for (const i of [0, 1]) {
    if (Math.max(a[i], b[i]) < Math.min(c[i], d[i])
      || Math.max(c[i], d[i]) < Math.min(a[i], b[i])) return false
  }
  return cross(a, b, c) * cross(a, b, d) <= 0 && cross(c, d, a) * cross(c, d, b) <= 0
}

function footprint(geometry, id) {
  const rings = geometry?.coordinates
  check(geometry?.type === 'Polygon' && Array.isArray(rings) && rings.length === 1,
    id + ': expected a Polygon with one exterior ring')
  const [ring] = rings
  check(Array.isArray(ring) && ring.length >= 4, id + ': ring too short')
  for (const point of ring) position(point, id)
  const n = ring.length - 1
  check(same(ring[0], ring[n]), id + ': ring must be closed')

  let area2 = 0
  for (let i = 0; i < n; i++) {
    const a = ring[i], b = ring[i + 1]
    check(!same(a, b), id + ': zero-length edge')
    area2 += cross(ring[0], a, b)
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue // first and last edges share a vertex
      check(!intersects(a, b, ring[j], ring[j + 1]), id + ': self-intersecting ring')
    }
  }
  check(area2 > 0, id + ': footprint must have positive area and counterclockwise winding')
}

export function validateCampus(data) {
  check(data?.type === 'FeatureCollection' && Array.isArray(data.features), 'Expected a FeatureCollection')
  const meta = data.metadata
  check(meta?.version === 1 && nonblank(meta.source) && typeof meta.synthetic === 'boolean',
    'Expected metadata.version=1, source and synthetic')
  const ids = new Set(), buildings = new Map(), codes = new Set(), entrances = []

  for (const [i, feature] of data.features.entries()) {
    const id = feature?.id
    check(feature?.type === 'Feature' && nonblank(id) && /^[a-z][a-z0-9-]*$/.test(id),
      'features[' + i + ']: invalid feature or id')
    check(!ids.has(id), id + ': duplicate id')
    ids.add(id)
    const { properties: p, geometry } = feature
    check(nonblank(p?.nameZh), id + ': missing nameZh')

    if (p.kind === 'building') {
      check(nonblank(p.code) && nonblank(p.nameEn), id + ': missing building code or nameEn')
      const code = p.code.trim().toUpperCase()
      check(!codes.has(code), id + ': duplicate building code ' + code)
      codes.add(code)
      check(Array.isArray(p.aliases) && p.aliases.every(nonblank), id + ': invalid aliases')
      check(Number.isFinite(p.heightM) && p.heightM > 0, id + ': heightM must be positive')
      footprint(geometry, id)
      buildings.set(id, { ...p, id, ring: geometry.coordinates[0], entrances: [] })
    } else if (p.kind === 'entrance') {
      check(geometry?.type === 'Point', id + ': entrance must be a Point')
      position(geometry.coordinates, id)
      entrances.push({ ...p, id, point: geometry.coordinates })
    } else {
      throw new Error(id + ': unknown feature kind')
    }
  }

  check(buildings.size > 0, 'Missing buildings')
  // Resolve references only after all features have been read.
  for (const entrance of entrances) {
    const building = buildings.get(entrance.buildingId)
    check(building, entrance.id + ': unknown buildingId ' + entrance.buildingId)
    building.entrances.push(entrance)
  }
  return [...buildings.values()]
}
