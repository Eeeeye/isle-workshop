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
    await size(1330)
    await press('登记纹样许可')
    await press('填入自制样例')
    await press('切换到策展编辑')
    await press('提交入库审核')
    await press('切换到内容复核')
    await fill('许可意见', '已核对演练图册的地域和定制范围')
    await F('已检查来源、权利人、凭证与许可范围').check()
    await press('通过许可')
    await visible('许可通过')
    await check('grant')
    await press('探索纹样')
    await fill('纹样关键词', '莲花')
    await L('.gallery > .card').first().getByText('莲塘初露').waitFor()
    await F('筛选用途').selectOption('limited')
    await page.waitForFunction(() => document.querySelectorAll('.motifItem').length === 4)
    await check('rights')
    await nav('工艺复核')
    await press('发起定制')
    await press('切换到定制顾客')
    await F('已核实创作来源、制作许可、批量和验收条件').check()
    await press('登记款式')
    await F('已核对工艺、交期、质检和退款约定').check()
    await press('模拟下单')
    await visible('订单台账')
    const actor = async (who) => F('演练身份').selectOption(who)
    const event = async (title, who, n, expect) => {
      const panel = L('.stepSide>.card').first()
      await panel.locator('.picks').getByText(title, { exact: true }).click()
      await actor(who)
      await fill('本次处理说明', '演练核对 ' + title)
      if (expect === 'shipped') await fill('模拟运单号', 'SIM-ISLE')
      for (let i = 0; i < n; i++) await panel.locator('.ticks input').nth(i).check()
      const reply = page.waitForResponse(
        (r) => r.request().method() === 'POST' && r.url().endsWith('/events'),
      )
      await panel.locator('button.btn.solid').click()
      const response = await reply
      assert(response.ok(), String(response.status()))
      const order = await response.json()
      assert.equal(order.status, expect)
      await page.waitForFunction(
        (rev) => document.querySelectorAll('.history li').length >= rev,
        order.history.length,
      )
      return order
    }
    await event('生成工艺单', 'manager', 0, 'ticketed')
    await event('派发到工位', 'manager', 0, 'assigned')
    await event('提交品控', 'factory', 0, 'inspecting')
    await event('要求返工', 'qc', 2, 'rework')
    await check('rework')
    await event('提交品控', 'factory', 0, 'inspecting')
    await event('品控通过', 'qc', 3, 'passed')
    await event('登记发货', 'factory', 0, 'shipped')
    await event('确认收货', 'buyer', 0, 'received')
    const final = await event('执行分账', 'bookkeeper', 0, 'settled')
    assert.equal(final.balances.held, 0)
    assert.equal(final.ledger.length, 4)
    await visible('分账完成')
    await check('settled')
    await size(360, 795)
    await check('mobile-order')
    await size(1180)
    await nav('纹样库')
    await L('.motifItem')
      .filter({ hasText: 'A-BASE-02' })
      .getByRole('button', { name: '用此纹样创作' })
      .click()
    await press('设计师')
    await visible('初判可做')
    await press('保存并送复核')
    await press('切换到工艺师')
    await fill('复核意见', '已核对许可与工位的适用范围')
    await F('已对照确认图样、工位版本和质量要求').check()
    await press('确认通过')
    await L('.history').getByText('复核通过', { exact: true }).waitFor()
    async function startEdition(mode) {
      await press('发起预售或联名')
      await actor('designer')
      await F('共创方式').selectOption(mode)
      await F('已核实创作来源、制作许可、批量和验收条件').check()
    }
    async function orderCopies(qty) {
      await actor('buyer')
      await fill('订购数量', String(qty))
      await F('已核对工艺、交期、质检和退款约定').check()
      const reply = page.waitForResponse(
        (r) => r.request().method() === 'POST' && r.url().endsWith('/api/orders'),
      )
      await press('模拟下单')
      const response = await reply
      assert(response.ok(), String(response.status()))
      await visible('订单台账')
      return response.json()
    }
    await startEdition('presale')
    await fill('成团数量', '2')
    await press('登记款式')
    await visible('成团进度')
    await check('presale')
    const presale = await orderCopies(2)
    assert.equal(presale.status, 'reserved')
    assert.equal(presale.frozen.license.asset, 'A-BASE-02')
    await nav('工艺复核')
    await startEdition('limited')
    await fill('限量件数', '3')
    await press('提交联名确认')
    await visible('待工厂确认')
    await actor('factory')
    await fill('联名复核意见', '同意按图样和约定数量试作')
    await press('工厂确认联名')
    const limited = await orderCopies(2)
    assert.deepEqual(
      limited.numbers.map((x) => x.serial),
      [1, 2],
    )
    await press('№ 002 / 3')
    await visible('已登记 · 仅供演练')
    await check('collection')
    await event('提出退款争议', 'buyer', 0, 'disputed')
    await event('同意全额退款', 'support', 0, 'refunded')
    await visible('编号已作废')
    await size(397, 838)
    await check('mobile-refund')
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
