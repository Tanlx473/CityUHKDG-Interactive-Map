// A fixed, orthographic inspection view for small campus samples. Distances are in metres.
const RAD = Math.PI / 180
const M_PER_DEGREE = 6378137 * RAD

function bounds(points) {
  const xs = points.map(p => p[0]), ys = points.map(p => p[1])
  const x = Math.min(...xs), y = Math.min(...ys)
  const w = Math.max(...xs) - x, h = Math.max(...ys) - y
  return { x, y, w, h, centre: [x + w / 2, y + h / 2] }
}

// A bounding-box centre can land in the missing corner of an L-shaped roof.
// Scan between vertex latitudes and use the midpoint of the largest interior strip.
function labelPoint(ring) {
  const levels = [...new Set(ring.map(p => p[1]))].sort((a, b) => a - b)
  let bestArea = 0, best
  for (let i = 1; i < levels.length; i++) {
    const y = (levels[i] + levels[i - 1]) / 2
    const xs = []
    for (let j = 1; j < ring.length; j++) {
      const [x1, y1] = ring[j - 1], [x2, y2] = ring[j]
      if ((y1 > y) !== (y2 > y)) xs.push(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    }
    xs.sort((a, b) => a - b)
    for (let k = 1; k < xs.length; k += 2) {
      const area = (xs[k] - xs[k - 1]) * (levels[i] - levels[i - 1])
      if (area > bestArea) {
        bestArea = area
        best = [(xs[k] + xs[k - 1]) / 2, y]
      }
    }
  }
  return best
}

export function scene(buildings, tilted) {
  const [lon, lat] = bounds(buildings.flatMap(b => b.ring)).centre
  const cos = Math.cos(lat * RAD)
  const c = Math.SQRT1_2
  const project = ([lng, latitude], z = 0) => {
    const x = (lng - lon) * cos * M_PER_DEGREE
    const y = (latitude - lat) * M_PER_DEGREE
    return tilted ? [(x + y) * c, (x - y) * c / 2 - z * Math.sqrt(3) / 2] : [x, -y]
  }

  const shapes = buildings.map(b => {
    const base = b.ring.map(p => project(p))
    const roof = b.ring.map(p => project(p, b.heightM))
    const doors = b.entrances.map(e => ({ label: e.nameZh, xy: project(e.point) }))
    const walls = []
    if (tilted) {
      for (let i = 1; i < base.length; i++) {
        const a = base[i - 1], d = base[i]
        if (d[0] <= a[0]) continue // back-facing wall on a counterclockwise ring
        walls.push({ points: [a, d, roof[i], roof[i - 1]], dark: a[1] > d[1] })
      }
    }
    return { id: b.id, base, roof, walls, doors, label: project(labelPoint(b.ring), b.heightM) }
  })
  const { x, y, w, h } = bounds(shapes.flatMap(s => [...s.base, ...s.roof, ...s.doors.map(d => d.xy)]))
  const pad = Math.max(w, h) * 0.09
  return {
    viewBox: [x - pad, y - pad, w + pad * 2, h + pad * 2],
    grid: tilted ? [c, c / 2, -c, c / 2, 0, 0] : [1, 0, 0, 1, 0, 0],
    shapes: shapes.sort((a, b) => bounds(a.base).centre[1] - bounds(b.base).centre[1]),
  }
}
