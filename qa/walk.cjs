const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs')
const { chromium, webkit } = require('playwright')
const port = Number(process.env.TEST_PORT || 8080)
assert(Number.isInteger(port) && port > 1023 && port < 65536)
const origin = 'http://127.0.0.1:' + port
const engine = process.env.ISLE_ENGINE === 'webkit' ? webkit : chromium
const dir = process.env.CAPTURE
if (dir) fs.mkdirSync(dir, { recursive: true })

async function suite() {
  const browser = await engine.launch({
    executablePath: (engine === chromium && process.env.CHROME_BIN) || undefined,
  })
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 968 },
      locale: 'zh-CN',
      timezoneId: 'Asia/Shanghai',
      serviceWorkers: 'block',
      acceptDownloads: false,
    })
    const problems = [],
      writes = []
    let reads = 0,
      layouts = 0
    page.setDefaultTimeout(15000)
    page.on('pageerror', (e) => problems.push(e.message.slice(0, 108)))
    page.on('console', (m) => {
      if (m.type() === 'error') problems.push(m.text().slice(0, 135))
    })
    page.on('response', (r) => {
      if (r.status() >= 400) problems.push([r.status(), new URL(r.url()).pathname])
    })
    await page.route('**/*', (route) => {
      const r = route.request(),
        u = new URL(r.url())
      if (u.origin !== origin) {
        problems.push('outbound request')
        return route.abort()
      }
      if (u.pathname.startsWith('/api/')) reads++
      if (r.postData()) writes.push({ url: u.pathname, body: r.postData() })
      return route.continue()
    })
    const L = (s) => page.locator(s),
      T = (t, exact = false) => page.getByText(t, { exact }).last()
    const B = (t) => page.getByRole('button', { name: t, exact: true }),
      F = (t) => page.getByLabel(t, { exact: true })
    const press = (t) => B(t).click(),
      fill = (label, text) => F(label).fill(text)
    const visible = (t) => T(t).waitFor({ state: 'visible' })
    const nav = async (t) => page.getByRole('link', { name: t, exact: true }).click()
    const size = (width, height = 923) => page.setViewportSize({ width, height })
    async function check(name) {
      await page.evaluate(() => document.fonts.ready)
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      assert(overflow < 2, name + ': page too wide (' + overflow + 'px)')
      if (dir)
        await page.screenshot({
          path: path.join(dir, engine.name() + '-' + name + '.png'),
          fullPage: true,
        })
      layouts++
    }
    const settled = () => L('.hero[aria-busy="false"]').waitFor()
    await page.goto(origin)
    await visible('初判可做')
    await page.waitForFunction(
      () =>
        document.querySelector('canvas[data-drawn=yes]') ||
        document.querySelector('.projection img')?.naturalWidth > 0,
    )
    const renderer = (await L('canvas[data-drawn=yes]').count()) ? 'WebGL' : 'SVG'
    await check('initial')
    if (renderer === 'WebGL') {
      await L('canvas').press('ArrowRight')
      await press('放大')
      await press('复位')
      await press('纹样平面图')
      await L('.projection img').waitFor()
      await press('立体预览')
    }
    await press('硬木香盒')
    await visible('盒面宽度')
    await settled()
    await press('六角星芒')
    await visible('星轨 · 琥珀金')
    await press('榴花红')
    await visible('星轨 · 榴花红')
    await press('圆弧')
    await T(/重 · 圆弧/).waitFor()
    const label = await L('.variantBar .quiet').textContent()
    await L('.series button').nth(1).click()
    await settled()
    assert.notEqual(await L('.variantBar .quiet').textContent(), label)
    await check('wood')
    const sample = await page.evaluate(() => {
      const c = document.createElement('canvas')
      c.width = 96
      c.height = 96
      const ctx = c.getContext('2d')
      ctx.fillStyle = '#bb2547'
      ctx.fillRect(0, 0, 96, 96)
      ctx.fillStyle = '#116674'
      ctx.fillRect(15, 25, 46, 12)
      return c.toDataURL('image/png').split(',')[1]
    })
    await L('.reference summary').click()
    await L('input[type=file]').setInputFiles({
      name: 'private-fixture.png',
      mimeType: 'image/png',
      buffer: Buffer.from(sample, 'base64'),
    })
    await fill('参考来源', '自绘试样册')
    assert(await B('应用特征').isDisabled())
    await F('有权用于本次设计参考').check()
    await press('应用特征')
    await visible('参考图色彩与结构')
    const match = writes
      .filter((x) => x.url === '/api/preview')
      .map((x) => JSON.parse(x.body))
      .find((x) => x.idea.reference)
    assert(match)
    assert.deepEqual(Object.keys(match.idea.reference).sort(), [
      'permission',
      'profile',
      'rgb',
      'source',
    ])
    assert(!writes.some((x) => x.body.includes('private-fixture') || x.body.includes(sample)))
    await press('移除')
    await settled()
    await L('.fixtures button').filter({ hasText: 'J-08' }).click()
    await visible('相邻两瓣容不下刻线和刀路')
    await press('试用疏纹并重新评估')
    await visible('初判可做')
    await size(803)
    await check('tablet')
    await L('.fixtures button').filter({ hasText: 'J-03' }).click()
    await visible('当前工位不可制作')
    await check('blocked')
    await press('改为 0.34')
    await settled()
    await press('改为 6')
    await visible('初判可做')
    await size(390, 844)
    await check('mobile')
    await press('定制顾客')
    await press('保存并送复核')
    await visible('导出 SVG')
    await press('切换到工艺师')
    await fill('复核意见', '复核尺寸与手绘样板，允许模拟打样')
    assert(await B('确认通过').isDisabled())
    await F('已对照确认图样、工位版本和质量要求').check()
    await press('确认通过')
    await L('.proofHeader').waitFor()
    await L('.history').getByText('复核通过', { exact: true }).waitFor()
    await check('review')
    await size(1180)
    await nav('工位规则')
    await press('切换到生产主管')
    await L('.options button').filter({ hasText: 'J2' }).click()
    const previous = Number(await F('工位 cast_wall').inputValue())
    const updated = previous === 0.52 ? 0.53 : 0.52
    await fill('工位 cast_wall', String(updated))
    await fill('变更理由', '更换铸模后复核最薄处')
    await press('发布新版本')
    await visible(previous + ' → ' + updated)
    await check('equipment')
    await nav('创意工作台')
    await visible('初判可做')
    assert.deepEqual(problems, [])
    console.log(engine.name(), renderer, reads + ' requests', layouts + ' layouts · ok')
  } finally {
    await browser.close()
  }
}
suite().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
