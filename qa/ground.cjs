// A repeatable wash drawing on a 1000-unit plate. No source photographs or network requests.
function coastline() {
  const paper = document.createElement('canvas')
  const W = 2000,
    H = 1480
  paper.width = W
  paper.height = H
  const ctx = paper.getContext('2d', { alpha: false })
  ctx.scale(2, 2)
  let state = 27793
  function rnd() {
    state = (16807 * state) % 2147483647
    return state / 2147483647
  }
  const { cos, sin, PI } = Math
  function wash(x, y, rx, ry, alpha, colour, angle = 0) {
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    ctx.scale(rx, ry)
    ctx.globalAlpha = alpha
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1)
    g.addColorStop(0, colour)
    g.addColorStop(1, colour + '00')
    ctx.fillStyle = g
    ctx.fillRect(-1, -1, 2, 2)
    ctx.restore()
  }
  function stroke(points, c, width = 1, opacity = 1) {
    ctx.strokeStyle = c
    ctx.lineWidth = width
    ctx.lineCap = 'round'
    ctx.globalAlpha = opacity
    ctx.beginPath()
    for (const [x, y] of points) ctx.lineTo(x, y)
    ctx.stroke()
    ctx.globalAlpha = 1
  }
  ctx.fillStyle = '#ede7d8'
  ctx.fillRect(0, 0, 1000, 740)
  wash(592, 289, 740, 640, 0.88, '#fffcf1')
  for (let i = 0; i < 110; i++)
    wash(
      1000 * rnd(),
      740 * rnd(),
      85 + rnd() * 208,
      39 + rnd() * 127,
      0.042,
      i % 2 ? '#bdb397' : '#fffdf3',
      -0.71,
    )
  wash(782, 92, 422, 142, 0.51, '#fffef4', -0.72)
  wash(937, 61, 343, 112, 0.22, '#a49b82', -0.68)
  wash(361, 304, 574, 47, 0.33, '#fffdf4', -0.68)
  wash(68, 38, 221, 428, 0.32, '#d1c4a9', -0.58)

  // Each layer starts with a few hand-placed peaks and some broken edges.
  const offset = (x, j) =>
    sin(0.082 * x + j) +
    0.78 * sin(0.164 * x + 2.2 * j) +
    0.38 * sin(0.47 * x + 1.4 * j) +
    0.15 * sin(2.17 * x + j) +
    0.153 * sin(0.762 * x - 2.1 * j)
  function ridge(knots, end, strength, col, j) {
    const path = []
    let k = 1
    for (let x = knots[0][0]; x <= knots.at(-1)[0]; x += 0.46) {
      if (x > knots[k][0]) k++
      const [a, b] = knots[k - 1],
        [u, v] = knots[k]
      const t = (x - a) / (u - a)
      const y =
        b + (v - b) * (0.73 * t + 0.27 * 0.5 * (1 - cos(PI * t))) + 2.47 * offset(x, j) + rnd() * 1.21
      path.push([x, y])
    }
    ctx.save()
    ctx.beginPath()
    ctx.rect(0, 0, 1000, end)
    ctx.clip()
    ctx.beginPath()
    ctx.moveTo(path[0][0], end + 8)
    for (const [x, y] of path) ctx.lineTo(x, y)
    ctx.lineTo(path.at(-1)[0], end + 8)
    ctx.closePath()
    ctx.clip()
    for (let i = 0; i < 4; i++) {
      const g = ctx.createLinearGradient(0, end - 59 - i * 12, 0, end)
      g.addColorStop(0, col)
      g.addColorStop(0.48, col + 'b9')
      g.addColorStop(1, col + '00')
      ctx.globalAlpha = strength * 0.26
      ctx.fillStyle = g
      ctx.fillRect(0, 0, 1000, 740)
    }
    for (let i = 0; i < path.length; i++) {
      const [x, y] = path[i]
      if (rnd() < 0.32) wash(x, y, 11 + 22 * rnd(), 15 + 46 * rnd(), strength * 0.058, col, -0.35)
      if (rnd() < 0.15) {
        const r = 4 + 26 * rnd()
        const pts = []
        for (let k = 0; k < r; k += 1.2)
          pts.push([x + 0.18 * k - 0.55 * offset(x + k, j), y + k + 0.38 * rnd()])
        stroke(pts, col, 0.24 + 0.83 * rnd(), strength * (0.04 + 0.21 * rnd()))
      }
      if (i % 5 === 1 && rnd() < 0.6) {
        stroke(path.slice(i, i + 2 + Math.round(rnd() * 18)), col, 0.5 + 0.5 * rnd(), 0.28 * strength)
      }
    }
    ctx.restore()
  }
  const cold = '#537876',
    blue = '#384e4d',
    bronze = '#957b4f'
  ridge(
    [
      [-25, 379],
      [23, 406],
      [52, 392],
      [77, 417],
      [103, 408],
      [134, 429],
      [170, 456],
      [191, 437],
      [224, 453],
      [273, 427],
      [319, 459],
      [356, 509],
      [415, 532],
      [542, 603],
    ],
    572,
    0.3,
    cold,
    2,
  )
  ridge(
    [
      [489, 609],
      [530, 558],
      [629, 522],
      [711, 539],
      [758, 489],
      [796, 470],
      [840, 504],
      [897, 438],
      [921, 447],
      [960, 397],
      [994, 422],
      [1040, 372],
    ],
    586,
    0.19,
    cold,
    4,
  )
  ridge(
    [
      [-25, 469],
      [22, 442],
      [44, 474],
      [65, 463],
      [100, 493],
      [125, 511],
      [155, 513],
      [202, 541],
      [267, 520],
      [304, 530],
      [363, 570],
      [450, 614],
    ],
    588,
    0.5,
    cold,
    6,
  )
  ridge(
    [
      [628, 628],
      [681, 600],
      [790, 539],
      [821, 558],
      [884, 501],
      [918, 489],
      [941, 503],
      [979, 468],
      [1060, 474],
    ],
    603,
    0.32,
    cold,
    7,
  )
  for (let i = 0; i < 160; i++) {
    const y = 530 + 31 * rnd(),
      x = rnd() * 1000
    wash(x, y, 15 + 151 * rnd(), 1 + 5 * rnd(), 0.115, '#fff9e9')
  }
  ridge(
    [
      [-20, 523],
      [31, 529],
      [77, 559],
      [100, 538],
      [133, 545],
      [152, 573],
      [208, 578],
      [246, 593],
      [331, 635],
    ],
    618,
    0.68,
    blue,
    9,
  )
  ridge(
    [
      [649, 635],
      [704, 611],
      [863, 580],
      [925, 586],
      [968, 553],
      [999, 574],
      [1020, 581],
    ],
    619,
    0.51,
    blue,
    1,
  )
  for (let i = 0; i < 880; i++) {
    const x = 1000 * rnd(),
      y = 573 + rnd() * 127
    const d = Math.abs((x - 500) / 500)
    const pat = sin(y / 3 + x / 83)
    if (pat < -0.5 || rnd() > 0.34 + d * 0.81) continue
    const n = rnd() ** 2 * 54 + 3
    stroke(
      [
        [x, y],
        [x + n * 0.6, y + 0.34 * rnd()],
        [x + n, y - 0.4 * rnd()],
      ],
      i % 5 === 0 ? bronze : i % 2 ? cold : '#fffdf6',
      0.18 + rnd() * 0.69,
      0.34 * (0.6 * d + 0.36) * rnd(),
    )
  }
  // A fishing skiff seen in a handful of brush strokes.
  ctx.save()
  ctx.translate(212, 630)
  ctx.scale(0.88, 0.88)
  stroke(
    [
      [-27, -3],
      [-21, 0],
      [12, 0.2],
      [24, -2],
    ],
    blue,
    1.6,
    0.9,
  )
  stroke(
    [
      [-19, -2],
      [7, -2],
      [16, -1],
    ],
    blue,
    1.2,
    0.8,
  )
  stroke(
    [
      [-6, -2],
      [-9, -7],
      [-7, -10],
    ],
    blue,
    1.9,
  )
  stroke(
    [
      [-11, -10],
      [-7, -11],
      [-4, -10],
    ],
    blue,
    1.32,
  )
  stroke(
    [
      [-23, 5],
      [-10, -5],
      [-4, -7],
    ],
    blue,
    0.71,
  )
  stroke(
    [
      [-28, 2],
      [-21, 2],
      [12, 2],
      [33, 0.7],
    ],
    cold,
    0.53,
    0.61,
  )
  for (let i = 0; i < 22; i++) {
    const x = rnd() * 48 - 29,
      y = 3 + rnd() * 13
    stroke(
      [
        [x, y],
        [x + rnd() * 11, y + rnd() - 0.53],
      ],
      blue,
      0.62,
      0.32,
    )
  }
  ctx.restore()
  for (const [x, y, s, a] of [
    [802, 158, 1.1, 0.08],
    [841, 144, 0.82, -0.18],
    [863, 115, 0.58, 0.06],
    [772, 181, 0.57, 0.32],
  ]) {
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.rotate(a)
    ctx.beginPath()
    ctx.moveTo(-14, -5)
    ctx.bezierCurveTo(-9, -6, -3, -2, 0, 0)
    ctx.quadraticCurveTo(4, -5, 12, -7)
    ctx.quadraticCurveTo(4, -3, 1, 2)
    ctx.bezierCurveTo(-6, -2, -7, -4, -14, -5)
    ctx.fillStyle = '#314745'
    ctx.fill()
    ctx.restore()
  }
  wash(500, 706, 870, 92, 0.72, '#efeadd')
  const image = ctx.getImageData(0, 0, W, H)
  const d = image.data
  let drift = 0
  for (let i = 0; i < d.length; i += 4) {
    drift = drift * 0.68 + (rnd() - 0.5) * 2
    const grain = (rnd() + rnd() - 1) * 9 + drift
    d[i] += grain
    d[i + 1] += grain
    d[i + 2] += grain
  }
  ctx.putImageData(image, 0, 0)
  return paper.toDataURL('image/webp', 0.88).split(',')[1]
}

const fs = require('node:fs')
const { chromium } = require('playwright')
async function paint() {
  const session = await chromium.launch({ executablePath: process.env.CHROME_BIN || undefined })
  try {
    const page = await session.newPage()
    const bytes = await page.evaluate(coastline)
    const data = Buffer.from(bytes, 'base64')
    if (data.toString('ascii', 8, 12) !== 'WEBP') throw Error('Expected WebP encoding')
    fs.mkdirSync('assets/studio', { recursive: true })
    fs.writeFileSync('assets/studio/inlet.webp', data)
  } finally {
    await session.close()
  }
}
paint().catch((err) => {
  console.error(err)
  process.exitCode = 1
})
