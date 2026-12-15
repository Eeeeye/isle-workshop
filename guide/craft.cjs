// Read-only port of atelier.pattern. No input, image, or feature vector leaves this tab.
const library = require('../work/studio-model.json')
function clean(s) {
  const t = s.normalize('NFKC').trim().replace(/\s+/gu, ' ')
  if (
    [...t].length > 130 ||
    /[<>@]|[\u0000-\u001f\u007f]|www\.|https?:\/\/|(?:\p{Nd}[\s.-]*){7}/iu.test(t)
  )
    throw Error('仅供试样，请移除联系方式、链接或特殊符号。')
  return t
}
function score(records, s) {
  const tokens = new Set()
  for (const part of s.toLowerCase().match(/[a-z]{2,}|[\u4e00-\u9fff]+/g) || []) {
    if (/^[a-z]/.test(part)) {
      tokens.add(part)
      continue
    }
    for (let n = 1; n <= 3; n++)
      for (let i = 0; i <= part.length - n; i++) tokens.add(part.slice(i, i + n))
  }
  const rows = Object.values(records)
  const terms = [...tokens].filter((t) => Object.hasOwn(rows[0].words, t)).sort()
  const logs = rows.map((r) => terms.reduce((s, k) => s + r.words[k], 0))
  const peak = Math.max(...logs)
  const v = logs.map((x) => Math.exp((x - peak) / Math.max(1, Math.sqrt(terms.length))))
  const sum = v.reduce((a, b) => a + b, 0)
  return { count: terms.length, weights: rows.map((r, i) => [r, terms.length ? v[i] / sum : 0]) }
}
function hsv(values) {
  const [r, g, b] = values.map((x) => x / 255)
  const v = Math.max(r, g, b),
    lo = Math.min(r, g, b),
    d = v - lo
  if (d === 0) return [0, 0, v]
  const hue = v === r ? (g - b) / d : v === g ? 2 + (b - r) / d : 4 + (r - g) / d
  return [(((hue / 6) % 1) + 1) % 1, d / v, v]
}
function similarity(a, b) {
  const [h, s, v] = hsv(a),
    [i, t, w] = hsv(b)
  const dh = Math.min(Math.abs(h - i), 1 - Math.abs(h - i))
  return 1 - Math.min(1, 1.4 * dh + 0.48 * Math.abs(s - t) + 0.32 * Math.abs(v - w))
}
function nearest(group) {
  return group.weights.reduce((best, p) => (p[1] > best[1] ? p : best))[0]
}
function even(x) {
  const l = Math.floor(x)
  return x - l === 0.5 ? (l % 2 === 0 ? l : l + 1) : Math.round(x)
}
async function infer(request) {
  const { kind, variant = 0, reference: ref } = request
  const text = clean(request.prompt)
  if (!text && !ref) throw Error('写一句图样描述，或选用有权使用的参考图。')
  if (ref && !ref.permission) throw Error('使用前请先确认参考图的授权范围。')
  const core = text.replace(
    /几何(?:切面|折线)?|折线|圆弧|柔和|细金丝|angular|geometric|soft/gi,
    ' ',
  )
  let shapes = score(library.shapes, core)
  if (!shapes.count) shapes = score(library.shapes, text)
  const colors = score(library.colors, text)
  if (ref) {
    for (const p of shapes.weights) {
      const d = Math.hypot(...p[0].profile.map((x, i) => x - ref.profile[i]))
      p[1] = p[1] * 0.58 + (1 - d / Math.sqrt(3)) * 0.42
    }
    for (const p of colors.weights) {
      const rgb = p[0].tone
        .slice(1)
        .match(/../g)
        .map((x) => parseInt(x, 16))
      p[1] = p[1] * 0.54 + similarity(ref.rgb, rgb) * 0.46
    }
  }
  const motif = library.shapes[request.motif] || nearest(shapes)
  const palette = library.colors[request.palette] || nearest(colors)
  const finish = Object.hasOwn(library.finish, request.finish)
    ? request.finish
    : /棱角|锋利|切面|折线|几何|尖锐|方正|geo|angular/i.test(text)
      ? 'facet'
      : /圆|柔|简洁|温和|简约|朴素|smooth|minimal|soft/i.test(text)
        ? 'soft'
        : ref?.profile[2] > 0.68
          ? 'facet'
          : ref?.profile[2] < 0.33
            ? 'soft'
            : 'lace'
  let count = motif.petals
  const explicit =
    /(?:^|[^0-9一二三四五六七八九十])([四五六七八九]|十[一二三四]?|1[0-4]|[4-9])(?:片|瓣|角|枚|重|道|条)/.exec(
      text,
    )
  if (explicit)
    count =
      Number(explicit[1]) ||
      ['四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四'].indexOf(
        explicit[1],
      ) + 4
  else {
    if (ref) count += even((ref.profile[1] - 0.5) * 5)
    if (/极简|留白|疏朗|少些|simple/i.test(text)) count -= 2
    if (/细密|繁复|密集|复杂|detailed/i.test(text)) count += 2
  }
  const petals = Math.min(14, Math.max(4, count + [0, 2, -1, 1, -2, 0][variant % 6]))
  const bytes = await crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(text + '|' + variant),
  )
  const phase = +(new DataView(bytes).getUint32(0) / 2 ** 32).toFixed(5)
  return {
    motif: motif.id,
    palette: palette.id,
    finish,
    variant,
    petals,
    phase,
    kind,
    name: motif.name + ' · ' + palette.name,
    matched: shapes.count,
    tones: colors.count,
  }
}
const polar = (a, r) => [r * Math.sin(a), -r * Math.cos(a)]
function geometry({ motif, petals: n, finish, phase, variant }) {
  const base = Math.PI / n,
    bend = (phase - 0.5) * 0.24
  let pts = library.controls[motif].map(([a, r]) => polar((a + bend * ((r - 25) / 65)) * base, r))
  const levels = finish === 'facet' ? 0 : motif === 'star' ? 1 : finish === 'soft' ? 3 : 2
  for (let j = 0; j < levels; j++) {
    pts = pts.flatMap((a, k) =>
      [0.22, 0.78].map((t) => a.map((v, i) => (1 - t) * v + t * pts[(k + 1) % pts.length][i])),
    )
  }
  return Array.from({ length: n }, (_, i) => {
    const a = (i * (2 * Math.PI)) / n + variant * 0.057,
      c = Math.cos(a),
      s = Math.sin(a)
    const rot = ([x, y]) => [+(x * c - y * s).toFixed(3) || 0, +(x * s + y * c).toFixed(3) || 0]
    return {
      vertices: pts.map(rot),
      pearl: rot(polar(base, 76 + phase * 3)),
      accent: rot(polar(base, 48 + phase * 7)),
      needle: [
        [0.02, 29],
        [-0.12, 46],
        [0.08, 65],
        [0, 76],
      ].map(([k, r]) => rot(polar(base * k, r))),
    }
  })
}
function pointSegment([x, y], a, b) {
  const u = b[0] - a[0],
    v = b[1] - a[1],
    dx = x - a[0],
    dy = y - a[1]
  const t = u || v ? Math.max(0, Math.min(1, (dx * u + dy * v) / (u * u + v * v))) : 0
  return Math.hypot(dx - t * u, dy - t * v)
}
const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
function gap(one, two) {
  let best = 200
  for (let i = 0; i < one.length; i++) {
    const a = one[i],
      b = one[(i + one.length - 1) % one.length]
    for (let j = 0; j < two.length; j++) {
      const c = two[j],
        d = two[(j + two.length - 1) % two.length]
      if (cross(a, b, c) * cross(a, b, d) < 0 && cross(c, d, a) * cross(c, d, b) < 0) return 0
      best = Math.min(
        best,
        pointSegment(a, c, d),
        pointSegment(b, c, d),
        pointSegment(c, a, b),
        pointSegment(d, a, b),
      )
    }
  }
  return Math.max(0, best - 0.0004)
}
function draw({ path, colors, finish, motif }) {
  const { metal, tone, light, base } = colors
  for (const color of [metal, tone, light, base])
    if (!/^#[0-9a-f]{6}$/i.test(color)) throw Error('请核对色样。')
  const line = (p) => 'M' + p.map(([x, y]) => x + ' ' + y).join('L')
  const out = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 -100 200 200" width="800" height="800" role="img" aria-label="纹样试稿">',
    '<circle r="96" fill="' + base + '" stroke="' + metal + '" stroke-width="5"/>',
    '<circle r="90" fill="none" stroke="' + metal + '" stroke-width="1.3"/>',
  ]
  for (const [i, g] of path.entries()) {
    out.push(
      '<path d="' +
        line(g.vertices) +
        'Z" stroke="' +
        metal +
        '" stroke-width="1.9" fill="' +
        (i % 2 ? light : tone) +
        '" fill-opacity="' +
        (i % 2 ? 0.53 : 0.88) +
        '" stroke-linejoin="round"/>',
    )
    if (finish === 'lace' && motif !== 'current')
      out.push(
        '<path d="' +
          line(g.needle) +
          '" stroke="' +
          metal +
          '" fill="none" stroke-width="1.8" stroke-linecap="round"/>',
      )
    for (const [[x, y], r] of [
      [g.pearl, 3.9],
      [g.accent, 2.25],
    ])
      out.push('<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + metal + '"/>')
  }
  out.push(
    '<circle r="19" fill="' + base + '" stroke="' + metal + '" stroke-width="2"/>',
    '<circle r="13.5" fill="' + light + '" stroke="' + metal + '" stroke-width="3.3"/></svg>',
  )
  return out.join('')
}
function craft(style) {
  const path = geometry(style)
  const visual = { ...style, path, colors: library.colors[style.palette] }
  visual.svg = draw(visual)
  return { kind: style.kind, visual, distance: gap(path[0].vertices, path[1].vertices) }
}
async function generate(request) {
  return craft(await infer(request))
}
module.exports = { craft, generate, clean, gap }
