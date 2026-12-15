// Raw bytes, filename and metadata stay in this browser.
export async function characterize(file) {
  if (!file || !['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 4194304) {
    throw new Error('仅可使用 4 MB 内的 PNG、JPEG 或 WebP 自有图片')
  }
  const url = URL.createObjectURL(file)
  try {
    const image = new Image()
    image.src = url
    await image.decode()
    if (image.naturalWidth * image.naturalHeight > 16000000)
      throw new Error('请选用 1600 万像素以内的图片')
    const side = 80
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = side
    const ctx = canvas.getContext('2d', { willReadFrequently: true })
    ctx.fillStyle = '#faf9f5'
    ctx.fillRect(0, 0, side, side)
    const scale = side / Math.max(image.naturalWidth, image.naturalHeight)
    const w = image.naturalWidth * scale,
      h = image.naturalHeight * scale
    ctx.drawImage(image, (side - w) / 2, (side - h) / 2, w, h)
    const px = ctx.getImageData(0, 0, side, side).data
    const grey = [],
      color = [0, 0, 0]
    let weight = 0,
      mean = 0,
      edges = 0,
      filled = 0,
      error = 0
    for (let i = 0; i < px.length; i += 4) {
      const values = [px[i], px[i + 1], px[i + 2]]
      const level = values[0] * 0.299 + values[1] * 0.587 + values[2] * 0.114
      const saturation = (Math.max(...values) - Math.min(...values)) / 255
      const importance = 0.004 + saturation ** 1.65 + (0.2 * (1 - level / 255)) ** 2
      values.forEach((v, k) => (color[k] += importance * v))
      weight += importance
      grey.push(level)
      mean += level
    }
    mean /= side * side
    for (let y = 0; y < side; y++)
      for (let x = 0; x < side; x++) {
        const i = y * side + x
        if (grey[i] < mean * 0.965) filled++
        if (x > 0 && y > 0) edges += Math.hypot(grey[i - 1] - grey[i], grey[i - side] - grey[i])
        error += Math.abs(grey[i] - grey[y * side + side - 1 - x])
      }
    const norm = (t) => Math.max(0, Math.min(1, +t.toFixed(3)))
    return {
      rgb: color.map((v) => Math.round(v / weight)),
      profile: [norm(1 - error / (6400 * 86)), norm(filled / 6400), norm(edges / (6400 * 37))],
    }
  } finally {
    URL.revokeObjectURL(url)
  }
}
