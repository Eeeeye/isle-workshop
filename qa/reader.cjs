const { chromium, webkit } = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const fixtures = require('../config/concepts.json')
const base = process.env.ISLE_GUIDE || 'http://127.0.0.1:8172/isle-workshop/'
const includeVideo = process.env.ISLE_MEDIA === '1'
const engine = process.env.ISLE_ENGINE === 'webkit' ? webkit : chromium
assert(
  ['http://127.0.0.1:8172/isle-workshop/', 'https://eeeeye.github.io/isle-workshop/'].includes(
    base,
  ),
)
async function run() {
  const browser = await engine.launch({
    executablePath: engine === chromium ? process.env.CHROME_BIN : undefined,
  })
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 900 },
      locale: 'zh-CN',
      serviceWorkers: 'block',
    })
    const errors = [],
      writes = []
    const L = (s) => page.locator(s)
    const B = (s) => page.getByRole('button', { name: s, exact: true })
    const F = (s) => page.getByLabel(s, { exact: true })
    const article = L('.trialBook')
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('request', (r) => {
      if (!['GET', 'HEAD'].includes(r.method())) writes.push(r.method())
    })
    await page.goto(base)
    await article.waitFor()
    await page.evaluate(() => document.fonts.ready)
    for (const width of [1440, 1280, 1024, 858, 768, 650, 390, 320]) {
      await page.setViewportSize({ width, height: 844 })
      await page.waitForTimeout(110)
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width)
      const actual = await L('.bound a').first().boundingBox()
      const last = await L('.bound a').last().boundingBox()
      assert(last.y > actual.y + 4 * actual.height && Math.abs(last.x - actual.x) < 2)
    }
    await page.setViewportSize({ width: 390, height: 844 })
    for (const r of fixtures) {
      await F('工艺判例').selectOption(r.id)
      assert.equal(await article.getAttribute('data-id'), r.id)
      assert.equal(await L('.testRow').count(), 7)
      assert.equal(await L('.testRow.alarm').count(), r.expected.length)
      assert.equal(await L('.strip button[aria-pressed=true]').count(), 1)
      for (let j = 0; j < 3 && (await L('.testRow.alarm').count()); j++)
        await L('.tryAgain').click()
      assert.equal(await L('.testRow.alarm').count(), 0, r.id)
    }
    await F('工艺判例').selectOption('J-08')
    assert.match(await L('.rulingText').innerText(), /0\.24 mm/)
    await B('保留尺寸，试用疏纹').click()
    assert.match(await L('.rulingText').innerText(), /1\.509 mm/)
    await F('工艺判例').selectOption('J-06')
    await F('试制工位').selectOption('J1')
    assert((await L('.testRow.alarm').count()) > 0)
    await B('恢复原始判例').click()
    assert.equal(await F('试制工位').inputValue(), 'J2')
    await F('调节项目').selectOption('span')
    await L('.caliper').press('End')
    assert((await L('.testRow.alarm').count()) > 0)
    await B('恢复原始判例').click()
    assert.equal(await L('.testRow.alarm').count(), 0)
    const saved = page.waitForEvent('download')
    await page.getByRole('link', { name: '下载双语赛事包', exact: true }).click()
    const pack = await saved
    assert.equal(pack.suggestedFilename(), 'coastal-call.zip')
    assert.equal(await pack.failure(), null)
    assert.deepEqual(
      fs.readFileSync(await pack.path()),
      fs.readFileSync(path.resolve(__dirname, '../docs/reader/coastal-call.zip')),
    )
    if (includeVideo) {
      const seek = async (index, offset, duration) => {
        await L('.cues button').nth(index).click()
        await page.waitForFunction(
          ({ t, d }) => {
            const v = document.querySelector('video')
            return v.duration === d && v.currentTime >= t && !v.paused && !v.seeking
          },
          { t: offset, d: duration },
        )
        await page.evaluate(() => document.querySelector('video').pause())
        assert((await L('video').evaluate((v) => v.currentTime)) < offset + 3)
      }
      await seek(6, 45.6, 60)
      await B('《雾港来信》首集').click()
      await seek(4, 26, 36)
    }
    const flat = await browser.newPage({ viewport: { width: 390, height: 844 }, locale: 'zh-CN' })
    await flat.addInitScript(() => {
      const get = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function (k, ...args) {
        return k === 'webgl2' ? null : get.call(this, k, ...args)
      }
    })
    await flat.goto(base + '#W-08')
    await flat.locator('.projection img').evaluate((el) => el.decode())
    assert.equal(await flat.locator('.trialBook').getAttribute('data-id'), 'W-08')
    assert.match(await flat.locator('.rulingText').innerText(), /0\.531 mm/)
    await flat.locator('.tryAgain').click()
    assert.match(await flat.locator('.rulingText').innerText(), /3\.339 mm/)
    assert.deepEqual(errors, [])
    assert.deepEqual(writes, [])
    console.log(
      engine.name(),
      '8 widths · 18 cases and fixes · station · slider · ZIP · no WebGL',
      includeVideo ? '· two video jumps' : '',
      'OK',
    )
  } finally {
    await browser.close()
  }
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
