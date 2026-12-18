export function searchBuildings(buildings, query) {
  const term = query.trim().toLowerCase()
  return buildings.filter(b =>
    [b.code, b.nameZh, b.nameEn, ...b.aliases].some(name => name.toLowerCase().includes(term)))
}

export function mount({ buildings, views }) {
  const $ = selector => document.querySelector(selector)
  const search = $('input')
  const list = $('#list')
  const units = new Map(buildings.map(b => [b.id, b]))
  const rows = new Map()
  let selected = buildings[0]

  function select(building) {
    selected = building
    for (const [id, row] of rows) row.setAttribute('aria-pressed', id === selected?.id)
    for (const shape of document.querySelectorAll('[data-building]')) {
      shape.classList.toggle('active', shape.dataset.building === selected?.id)
    }
    $('#details').hidden = !selected
    if (!selected) return
    $('#title').textContent = selected.code + ' · ' + selected.nameZh
    $('#height').textContent = selected.heightM + ' m'
    $('#doors').textContent = selected.entrances.map(e => e.nameZh).join('、') || '待核实'
  }

  for (const b of buildings) {
    const row = document.createElement('button')
    const code = document.createElement('span')
    const label = document.createElement('strong')
    const english = document.createElement('small')
    code.textContent = b.code
    label.textContent = b.nameZh
    english.textContent = b.nameEn
    row.append(code, label, english)
    row.onclick = () => select(b)
    rows.set(b.id, row)
    list.append(row)
  }

  function filter() {
    const matches = searchBuildings(buildings, search.value)
    for (const b of buildings) rows.get(b.id).hidden = !matches.includes(b)
    $('#total').textContent = matches.length + ' 栋'
    $('#empty').hidden = matches.length > 0
    select(matches.includes(selected) ? selected : matches[0])
  }

  search.oninput = filter
  $('form').onsubmit = event => {
    event.preventDefault()
    list.querySelector('button:not([hidden])')?.click()
  }

  function svg(parent, tag, attrs) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag)
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value)
    parent.append(element)
    return element
  }

  function render(mode) {
    const { viewBox, grid, shapes } = views[mode]
    const layer = $('#blocks')
    layer.replaceChildren()
    $('#map').setAttribute('viewBox', viewBox.join(' '))
    $('#grid').setAttribute('patternTransform', 'matrix(' + grid.join(' ') + ')')
    $('.canvas').dataset.mode = mode
    for (const button of document.querySelectorAll('[data-view]')) {
      button.setAttribute('aria-pressed', button.dataset.view === mode)
    }

    for (const s of shapes) {
      svg(layer, 'polygon', { points: s.base, class: 'plot' })
      if (mode === 'model') svg(layer, 'polygon', { points: s.base, class: 'shadow' })
    }
    for (const s of shapes) {
      const b = units.get(s.id)
      const group = svg(layer, 'g', { 'data-building': s.id })
      svg(group, 'title', {}).textContent = b.nameZh
      for (const wall of s.walls) {
        svg(group, 'polygon', { points: wall.points, class: wall.dark ? 'wall dark' : 'wall' })
      }
      svg(group, 'polygon', { points: s.roof, class: 'roof' })
      const label = svg(group, 'g', { transform: 'translate(' + s.label + ')' })
      svg(label, 'text', { y: 1.55, 'text-anchor': 'middle' }).textContent = b.code
      for (const door of s.doors) {
        const [cx, cy] = door.xy
        const pin = svg(group, 'circle', { cx, cy, r: 1.95 })
        svg(pin, 'title', {}).textContent = b.nameZh + ' · ' + door.label
      }
      group.onclick = () => {
        if (rows.get(b.id).hidden) {
          search.value = ''
          filter()
        }
        select(b)
        rows.get(b.id).scrollIntoView({ block: 'nearest' })
      }
    }
    select(selected)
  }

  for (const button of document.querySelectorAll('[data-view]')) {
    button.onclick = () => render(button.dataset.view)
  }
  render('model')
  filter()
}
