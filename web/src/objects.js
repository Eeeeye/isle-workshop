import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
const tau = 2 * Math.PI
const clamp = (v, min, max) => Math.max(min, Math.min(v, max))
const point = ([x, y], z = 0) => new T.Vector3(x / 100, -y / 100, z)

// A small synthetic studio with two softboxes and a narrow warm strip.
export function studio(renderer) {
  const data = new Uint16Array(512 * 256 * 4)
  for (let y = 0; y < 256; y++)
    for (let x = 0; x < 512; x++) {
      const u = x / 512,
        v = y / 256
      const area = (l, b, w, h) => Math.exp(-(((u - l) / w) ** 8 + ((v - b) / h) ** 8))
      const beam = 6 * area(0.31, 0.72, 0.079, 0.113) + 5 * area(0.93, 0.51, 0.028, 0.1)
      const bounce = 4.1 * area(0.62, 0.18, 0.15, 0.056) + 5 * area(0.02, 0.7, 0.032, 0.17)
      const window = 3.1 * area(0.665, 0.75, 0.047, 0.14) + 4.6 * area(0.76, 0.82, 0.018, 0.12)
      const dusk = 0.058 + 0.24 * v * v + 0.11 * (Math.sin(u * tau * 4) + 1)
      const values = [
        dusk + beam + 1.2 * bounce + 0.75 * window,
        dusk + beam + 0.95 * bounce + 0.9 * window,
        dusk + beam + 0.68 * bounce + window,
        1,
      ]
      values.forEach((t, k) => (data[(512 * y + x) * 4 + k] = T.DataUtils.toHalfFloat(t)))
    }
  const sky = new T.DataTexture(data, 512, 256, T.RGBAFormat, T.HalfFloatType)
  sky.mapping = T.EquirectangularReflectionMapping
  sky.needsUpdate = true
  const gen = new T.PMREMGenerator(renderer)
  const box = gen.fromEquirectangular(sky)
  sky.dispose()
  gen.dispose()
  return box
}

function grain() {
  const canvas = document.createElement('canvas')
  canvas.width = 768
  canvas.height = 512
  const c = canvas.getContext('2d'),
    image = c.createImageData(canvas.width, canvas.height)
  let seed = 217
  for (let y = 0; y < 512; y++)
    for (let x = 0; x < 768; x++) {
      const i = (768 * y + x) * 4
      const dist = Math.hypot((x - 622) * 0.55, (y - 278) * 2.1)
      const wave =
        y +
        0.024 * x +
        4.2 * Math.sin(x / 102 + y / 23) +
        9 * Math.sin(x / 204) +
        3 * Math.cos(dist / 17)
      seed = (seed * 16807) % 2147483647
      const r = seed / 2147483647 - 0.5
      const val =
        132 +
        7 * Math.sin(wave * 1.6) +
        9 * Math.sin(0.47 * wave) +
        14 * Math.cos(0.15 * wave) +
        r * 19 -
        16 * Math.abs(Math.sin(3.86 * wave))
      image.data.set([val, 0.54 * val, 0.323 * val, 255], i)
    }
  c.putImageData(image, 0, 0)
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  return map
}

// Use the actual outline as the edge of the glaze pool. Every repeat shares a
// high-resolution sample, including concave wind and wave patterns.
function fired(relief) {
  const polygon = relief[0].vertices.map(([x, y]) => [x * 0.01, -y * 0.01])
  const points = polygon.map(([x, y], i) => {
    const [u, v] = polygon[(i + 1) % polygon.length],
      dx = u - x,
      dy = v - y
    return [x, y, dx, dy, 1 / Math.max(0.0000001, dx * dx + dy * dy)]
  })
  const loX = Math.min(...polygon.map((p) => p[0])) - 0.025
  const loY = Math.min(...polygon.map((p) => p[1])) - 0.025
  const width = Math.max(...polygon.map((p) => p[0])) - loX + 0.025
  const height = Math.max(...polygon.map((p) => p[1])) - loY + 0.025
  const W = 144,
    H = 256,
    depth = new Float32Array(W * H),
    paint = new Uint8Array(W * H * 4),
    slopes = new Uint8Array(W * H * 4)
  let seed = 9848
  function rnd() {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      const u = (i + 0.5) / W,
        v = (j + 0.5) / H,
        x = loX + u * width,
        y = loY + v * height
      let sq = 1
      for (let k = 0; k < points.length; k++) {
        const p = points[k],
          a = x - p[0],
          b = y - p[1],
          t = clamp((a * p[2] + b * p[3]) * p[4], 0, 1)
        const sx = a - t * p[2],
          sy = b - t * p[3]
        sq = Math.min(sq, sx * sx + sy * sy)
      }
      const rim = Math.sqrt(sq)
      const field = 1 - Math.exp(-rim * 22)
      const pearl =
        Math.sin(11 * u + 4 * v + Math.sin(7 * v)) * 0.032 +
        Math.cos(34 * v - 8 * u + 0.28 * Math.sin(21 * u)) * 0.018
      const glint = rnd() > 0.983 ? 0.147 : 0
      const light = clamp(
        (0.145 + 0.855 * field) * (0.46 + 0.61 * v) + pearl + (rnd() - 0.5) * 0.073 + glint,
        0.04,
        1,
      )
      const k = i + W * j
      depth[k] = 0.018 * field + 0.0015 * pearl
      paint[k * 4] = Math.round(255 * clamp(light * 0.94 + glint * 0.75, 0, 1))
      paint[k * 4 + 1] = Math.round(255 * light)
      paint[k * 4 + 2] = Math.round(255 * clamp(light + 0.033 * (1 - v), 0, 1))
      paint[k * 4 + 3] = 255
    }
  for (let j = 0; j < H; j++)
    for (let i = 0; i < W; i++) {
      const k = i + W * j
      const x = ((depth[k - (i > 0 ? 1 : 0)] - depth[k + (i < W - 1 ? 1 : 0)]) * 0.5 * W) / width
      const y = ((depth[k - (j > 0 ? W : 0)] - depth[k + (j < H - 1 ? W : 0)]) * 0.5 * H) / height
      const len = Math.sqrt(x * x + y * y + 1)
      slopes[k * 4] = Math.round(127.5 * (1 + x / len))
      slopes[k * 4 + 1] = Math.round(127.5 * (1 + y / len))
      slopes[k * 4 + 2] = Math.round(127.5 * (1 + 1 / len))
      slopes[k * 4 + 3] = 255
    }
  function tex(data) {
    const map = new T.DataTexture(data, W, H)
    map.magFilter = T.LinearFilter
    map.minFilter = T.LinearMipmapLinearFilter
    map.generateMipmaps = true
    map.needsUpdate = true
    return map
  }
  const coat = { map: tex(paint), normalMap: tex(slopes), envMapIntensity: 0.68 }
  return {
    coat,
    orient(geometry, i) {
      const a = (tau * i) / relief.length,
        cs = Math.cos(a),
        sn = Math.sin(a)
      const { position, uv } = geometry.attributes
      for (let k = 0; k < position.count; k++) {
        const x = position.getX(k),
          y = position.getY(k)
        uv.setXY(k, (cs * x - sn * y - loX) / width, (sn * x + cs * y - loY) / height)
      }
      uv.needsUpdate = true
    },
  }
}

export function compose(visual, d) {
  const obj = new T.Group()
  const wood = visual.kind === 'case'
  const mat = (color, metalness = 0.18, roughness = 0.24, opts = {}) =>
    new T.MeshStandardMaterial({ color, metalness, roughness, ...opts })
  const add = (geo, surface, x = 0, y = 0, z = 0, parent = obj) => {
    const thing = new T.Mesh(geo, surface)
    thing.position.set(x, y, z)
    parent.add(thing)
    return thing
  }
  const { metal, base, tone, light } = visual.colors
  const gold = mat(metal, 0.906, 0.19, { envMapIntensity: 1.18 })
  const bronze = mat('#906031', 0.86, 0.28)
  const edge = mat('#fff1cd', 0.8, 0.2)
  const dark = mat(base, 0.096, 0.38, { envMapIntensity: 0.39 })
  const glaze = fired(visual.path)
  const enamel = mat(new T.Color(tone).multiplyScalar(1.05), 0.35, 0.245, glaze.coat)
  const opal = mat(new T.Color(light).lerp(new T.Color(tone), 0.69), 0.31, 0.224, glaze.coat)
  const pearl = mat(light, 0.165, 0.218)
  const medallion = new T.Group()
  obj.add(medallion)
  function box(x, y, z, w, h, r, bevel, surface) {
    return add(new RoundedBoxGeometry(w, h, r, 3, bevel), surface, x, y, z)
  }
  function ring(radius, size, z, surface, x = 0, y = 0, parent = medallion) {
    return add(
      new T.TorusGeometry(radius, size, 10, Math.max(24, Math.ceil(radius * 154))),
      surface,
      x,
      y,
      z,
      parent,
    )
  }
  function disk(radius, h, z, surface) {
    const slot = add(new T.CylinderGeometry(radius, radius, h, 128), surface, 0, 0, z, medallion)
    slot.rotation.x = Math.PI / 2
  }
  const stoneGeo = new T.SphereGeometry(1, 20, 16)
  function gem(x, y, z, r, surface, scale = 0.8) {
    const bead = add(stoneGeo, surface, x, y, z, medallion)
    bead.scale.set(r, r, r * scale)
    return bead
  }
  function wire(points, r, metal, loop = false) {
    const path = new T.CatmullRomCurve3(points, loop, 'centripetal')
    add(
      new T.TubeGeometry(path, Math.max(14, Math.min(128, points.length * 2)), r, 6, loop),
      metal,
      0,
      0,
      0,
      medallion,
    )
  }
  let bump = 0.038
  let cx = 0.139
  let engraving = 0.0095
  if (!wood) {
    const height = clamp((d.wall / d.span) * 3.3, 0.08, 0.193)
    const rim = clamp((d.bezel / d.span) * 1.45, 0.014, 0.044)
    engraving = clamp((d.line / d.span) * 1.14, 0.006, 0.016)
    cx = clamp((d.stone / d.span) * 0.89, 0.055, 0.164)
    bump = clamp((d.depth / d.span) * 7, 0.019, 0.072)
    disk(0.99, height, -height / 2, gold)
    disk(0.961, 0.023, 0.004, dark)
    ring(0.967, 0.034, -height + 0.022, bronze)
    ring(0.989, 0.016, -height + 0.056, edge)
    ring(0.975, rim, 0.012, gold)
    ring(0.927, 0.009, 0.019, edge)
    ring(0.905, 0.012, 0.022, gold)
    for (let i = 0; i < 128; i++) {
      const a = (tau * i) / 128
      gem(0.949 * Math.cos(a), 0.949 * Math.sin(a), 0.026, 0.0123, gold)
    }
    const back = ring(0.095, 0.036, -0.045, gold, 0, 1.046)
    back.scale.y = 1.12
    const bridge = ring(0.117, 0.034, -0.02, gold, 0, 1.17)
    bridge.scale.set(0.78, 1.28, 1)
    bridge.rotation.y = 1.36
    ring(0.051, 0.022, 0.01, edge, 0, 1.044).rotation.y = 0.44
    // The alternating links interlock along the cable, never a flat ribbon.
    for (const k of [-1, 1])
      for (let i = 0; i < 27; i++) {
        const t = (i + 0.26) * 0.097
        const link = ring(
          0.055,
          0.0125,
          i === 0 ? -0.012 : 0,
          i % 2 === 1 ? gold : edge,
          k * (0.66 * t - 0.052 * t * t),
          1.245 + 0.747 * t + 0.028 * t * t,
          obj,
        )
        link.scale.set(0.584, 1.19, 0.98)
        link.rotation.order = 'ZXY'
        link.rotation.z = -k * (0.731 - 0.101 * t)
        link.rotation.y = k * ((i % 2 ? -0.623 : 0.908) + i * 0.011)
      }
  } else {
    const map = grain()
    const timber = mat(0xffeddb, 0.04, 0.41, { map, bumpMap: map, bumpScale: 0.007 })
    const side = mat(0xd7ac96, 0.06, 0.34, { map })
    const height = clamp((d.stock / d.span) * 6, 0.43, 0.92)
    const border = clamp((d.tenon / d.span) * 1.5, 0.031, 0.16)
    bump = clamp((d.depth / d.span) * 2.52, 0.012, 0.072)
    engraving = clamp((d.line / d.span) * 1.37, 0.006, 0.022)
    box(0, 0, -height / 2, 2.56, 1.94, height, 0.068, timber)
    box(0, 0, 0.008, 2.526, 1.893, 0.04, 0.018, bronze)
    box(0, 0, 0.117, 2.56, 1.939, 0.182, 0.062, timber)
    box(0, 0, 0.209, 2.398, 1.768, 0.036, 0.016, bronze)
    box(0, 0, 0.229, 2.378, 1.741, 0.04, 0.018, side)
    box(0, 0, 0.243, 2.321, 1.69, 0.038, 0.014, timber)
    for (const sign of [-1, 1]) {
      for (let i = 1; i <= 4; i++) {
        const y = -1 * (height - 0.09) * (i / 5) - 0.033
        box(sign * 1.201, -0.964, y, border * 1.75, 0.022, height * 0.087, 0.004, side)
        box(sign * 1.28, -0.875, y, 0.015, border * 2, height * 0.087, 0.002, side)
      }
      box(sign * 0.975, 0.96, 0, 0.29, 0.061, 0.175, 0.022, bronze)
      for (const h of [-1, 1]) {
        const px = sign * 0.965,
          py = h * 0.652
        box(px, py, 0.268, 0.102, 0.102, 0.014, 0.007, gold).rotation.z = Math.PI / 4
        box(px, py, 0.278, 0.057, 0.057, 0.013, 0.006, bronze).rotation.z = Math.PI / 4
        box(px - sign * 0.129, py, 0.274, 0.091, 0.015, 0.012, 0.003, edge)
        box(px, py - h * 0.129, 0.274, 0.015, 0.091, 0.012, 0.003, edge)
      }
    }
    box(0, -0.977, 0, 0.332, 0.05, 0.254, 0.026, bronze)
    box(0, -1.002, 0.006, 0.269, 0.039, 0.189, 0.02, gold)
    box(0, -1.031, 0.003, 0.141, 0.069, 0.062, 0.026, bronze)
    box(0, -1.056, 0.003, 0.129, 0.045, 0.048, 0.022, edge)
    box(0, 0, -height - 0.022, 2.393, 1.77, 0.088, 0.035, side)
    medallion.position.z = 0.267
    medallion.scale.setScalar(0.755)
    disk(0.948, 0.028, 0.009, side)
    ring(0.94, 0.015, 0.027, bronze)
    ring(0.901, 0.009, 0.025, gold)
  }
  const z = 0.018 + bump
  for (const [i, cell] of visual.path.entries()) {
    const shape = new T.Shape(cell.vertices.map(([x, y]) => new T.Vector2(x / 100, -y / 100)))
    const geometry = new T.ExtrudeGeometry(shape, {
      depth: bump,
      bevelSegments: 3,
      bevelSize: 0.005,
      bevelThickness: 0.006,
      steps: 1,
    })
    glaze.orient(geometry, i)
    add(geometry, i % 2 === 0 ? enamel : opal, 0, 0, 0.018, medallion)
    const points = cell.vertices.map((p) => point(p, z + 0.004))
    if (visual.finish === 'facet') {
      for (let j = 0; j < points.length; j++) {
        const start = points[j],
          end = points[(j + 1) % points.length]
        add(new T.TubeGeometry(new T.LineCurve3(start, end), 1, engraving, 7), gold, 0, 0, 0, medallion)
        gem(start.x, start.y, start.z, engraving, gold, 1)
      }
    } else wire(points, engraving, gold, true)
    if (visual.finish === 'lace' && visual.motif !== 'current') {
      wire(
        cell.needle.map((p) => point(p, z + 0.018)),
        engraving * 0.81,
        gold,
      )
      const tip = point(cell.needle[3])
      gem(tip.x, tip.y, z + 0.018, 0.017, edge)
    }
    const a = point(cell.pearl),
      b = point(cell.accent)
    gem(a.x, a.y, 0.043, 0.041, wood ? gold : edge)
    ring(0.046, 0.008, 0.034, gold, a.x, a.y)
    gem(b.x, b.y, 0.042, 0.022, gold)
  }
  disk(0.195, z + 0.014, z / 2 + 0.016, dark)
  ring(0.192, 0.014, z + 0.015, gold)
  ring(cx + 0.012, 0.017, z + 0.038, gold)
  ring(cx, 0.006, z + 0.059, edge)
  gem(0, 0, z + 0.046, cx, pearl, 0.83)
  return obj
}
export function release(obj) {
  const maps = new Set(),
    mats = new Set(),
    geos = new Set()
  obj.traverse((child) => {
    if (child.geometry) geos.add(child.geometry)
    if (child.material) mats.add(child.material)
  })
  for (const material of mats) {
    for (const key of ['map', 'normalMap', 'bumpMap']) if (material[key]) maps.add(material[key])
    material.dispose()
  }
  for (const mesh of geos) mesh.dispose()
  for (const map of maps) map.dispose()
}
