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
    const proof = require('../docs/reader/proof.json')
    assert.equal(proof.work.length, 18)
    assert.equal(proof.desks.length, 36)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const link = (label) => page.getByRole('link', { name: label, exact: true })
    await link('验收记录').click()
    assert.equal(new URL(page.url()).hash, '#verify')
    const checkExport = async (el, name) => {
      const ready = page.waitForEvent('download')
      await el.click()
      const file = await ready
      assert.equal(file.suggestedFilename(), name)
      assert.equal(await file.failure(), null)
      return fs.readFileSync(await file.path())
    }
    for (const [label, name] of [
      ['下载复核包', 'review.zip'],
      ['工艺核验册', 'workshop.xlsx'],
    ]) {
      assert.deepEqual(
        await checkExport(link(label), name),
        fs.readFileSync(path.resolve(__dirname, '../docs/reader/', name)),
      )
    }
    for (const r of proof.work) {
      await B('核对 ' + r.id).click()
      const paper = L('.readSlip').first()
      assert.equal(await paper.locator('h3').textContent(), r.title)
      assert((await paper.innerText()).includes(r.after || r.decision))
      assert.deepEqual(r.expected, r.observed)
      if (r.id === 'J-02') {
        await L('.oldSheet summary').click()
        assert((await L('.oldSheet p').innerText()).includes('0.700 mm'))
        assert.equal(proof.calibration.old_authorization, 409)
        assert(proof.calibration.retained && proof.calibration.next === 'pending')
      }
      for (let n = 0; n < r.issues.length; n++) {
        const row = r.issues[n]
        assert.deepEqual(await paper.locator('tbody tr').nth(n).locator('td').allTextContents(), [
          row.value.toFixed(3),
          row.symbol + ' ' + row.bound.toFixed(3),
          row.retest.toFixed(3),
        ])
      }
    }
    await link('试做 W-09').click()
    await L('.trialBook[data-id="W-09"]').waitFor()
    await link('看改稿与询盘记录').click()
    await B('企业询盘').click()
    for (const t of proof.desks) {
      await F('核验行业').selectOption(t.key)
      await B({ zh: '中文', en: 'English', ja: '日本語' }[t.lang]).click()
      await B(t.quantity + ' 件').click()
      assert.equal(await L('.ownerSlip strong').textContent(), t.limit + ' 小时内')
      assert((await L('.ownerSlip b').textContent()).includes(t.owner))
      assert.equal(await L('.replyText p').textContent(), t.quote)
      assert.equal(await L('.replyText').getAttribute('lang'), t.lang)
      assert.deepEqual(await L('.crmSlip li').allTextContents(), t.stages)
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390)
    }
    await B('逐项清单').click()
    const tick = L('.proofList input')
    assert.equal(await tick.count(), 12)
    await tick.nth(3).check()
    await tick.nth(11).check()
    await B('分期交验').click()
    const links = await L('.phases article a').evaluateAll((els) =>
      els.map((a) => a.href.split('/').pop().slice(0, 7)),
    )
    assert.deepEqual(links, ['ae59f1e', 'e81b10d', '79b6917', '3c99d12'])
    await B('逐项清单').click()
    assert((await L('.proofInfo span').textContent()).includes('2 / 12'))
    const report = (await checkExport(B('保存核对单'), 'isle-checklist.txt')).toString('utf8')
    assert(
      report.includes('已核对　3　工艺判定') &&
        report.includes('已核对　D　共创赛事') &&
        report.includes('待核对　2　素材许可'),
    )
    const evidence = await L('#verify a[href*="/blob/main/"]').evaluateAll((els) =>
      els.map((a) => a.href.split('/blob/main/')[1]),
    )
    for (const file of evidence)
      assert(fs.statSync(path.resolve(__dirname, '..', file)).isFile(), file)
    for (const width of [1440, 1280, 1024, 858, 768, 650, 390, 320]) {
      await page.setViewportSize({ width, height: 844 })
      for (const name of ['逐项清单', '工艺改稿', '企业询盘', '分期交验']) {
        await B(name).click()
        assert.equal(
          await page.evaluate(() => document.documentElement.scrollWidth),
          width,
          name + ' ' + width,
        )
        assert.deepEqual(
          await L('#verify').evaluate((el) =>
            [...el.querySelectorAll('table,button,section,article')]
              .filter((x) => x.scrollWidth > x.clientWidth + 2)
              .map((x) => x.className),
          ),
          [],
        )
      }
    }
    await page.setViewportSize({ width: 390, height: 844 })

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
    await F('工艺判例').selectOption('J-08')
    const calls = []
    const track = (req) => {
      if (/^https?:/.test(req.url()) && req.resourceType() !== 'media') calls.push(req.url())
    }
    page.on('request', track)
    await B('自创纹样').click()
    await B('密云').click()
    await B('生成三款并核对工艺').click()
    await L('.threeMotifs button').first().waitFor()
    assert.equal(await L('.threeMotifs button').count(), 3)
    for (const width of [320, 390, 650, 768, 1280]) {
      await page.setViewportSize({ width, height: 770 })
      assert(await L('.sketch').evaluate((el) => el.scrollWidth <= el.clientWidth))
    }
    await B('试做第 1 款').click()
    assert.match(await L('.rulingText').innerText(), /0\.239 mm/)
    await B('保留尺寸，改为 6 瓣').click()
    assert.match(await L('.rulingText').innerText(), /0\.477 mm/)
    assert.equal(await L('.ownStrip [aria-pressed=true]').count(), 1)
    for (const width of [1440, 1280, 1024, 858, 768, 650, 390, 320]) {
      await page.setViewportSize({ width, height: 844 })
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width)
    }
    const vector = (await checkExport(link('下载试稿 SVG'), 'isle-pattern.svg')).toString('utf8')
    assert.equal((vector.match(/<path/g) || []).length, 6)
    assert(!vector.includes('十二瓣') && !vector.includes('script') && !vector.includes('image'))
    await B('切换新稿 1').click()
    assert.match(await L('.rulingText').innerText(), /0\.239 mm/)
    await B('试样册').click()
    assert.equal(await F('工艺判例').inputValue(), 'J-08')
    await B('自创纹样').click()
    assert.equal(await F('图样描述').inputValue(), '')
    await F('图样描述').fill('https://example.invalid')
    await B('生成三款并核对工艺').click()
    await L('.sketch [role=alert]').waitFor()
    assert.equal(await L('.threeMotifs button').count(), 0)
    await F('图样描述').fill('')
    await L('summary').filter({ hasText: '用自有图片试一试' }).click()
    assert.equal(await F('载入自有参考图').count(), 0)
    await L('.imageOption input[type=checkbox]').check()
    const image = await page.evaluate(() => {
      const canvas = document.createElement('canvas')
      canvas.width = 96
      canvas.height = 96
      const ctx = canvas.getContext('2d')
      ctx.fillStyle = '#9f2c3e'
      ctx.fillRect(0, 0, 96, 96)
      ctx.fillStyle = '#ffc084'
      ctx.fillRect(36, 14, 24, 68)
      return canvas.toDataURL('image/png').split(',')[1]
    })
    await F('载入自有参考图').setInputFiles({
      name: 'studio-example.png',
      mimeType: 'image/png',
      buffer: Buffer.from(image, 'base64'),
    })
    await L('.swatch').waitFor()
    await B('生成三款并核对工艺').click()
    await B('试做第 2 款').click()
    assert.equal(await F('工艺判例').inputValue(), 'my')
    await B('自创纹样').click()
    assert.equal(await L('.swatch').count(), 0)
    await B('关闭画稿').click()
    assert.deepEqual(calls, [])
    page.off('request', track)
    await F('工艺判例').selectOption('W-08')
    await B('自创纹样').click()
    await F('图样描述').fill('青色、六瓣竹叶，圆弧')
    await B('生成三款并核对工艺').click()
    await B('试做第 1 款').click()
    assert.match(await L('.display.case h1').innerText(), /新篁/)
    assert.equal(await L('.testRow').count(), 7)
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
      '8 widths · 18 cases and fixes · 36 inquiries · 12 checks · 4 stages · 5 exports · text, reference and rework · station · slider · no WebGL',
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
