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
    await page.context().route('**/*', (route) => {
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
    async function check(name, target = page) {
      await target.evaluate(() => document.fonts.ready)
      const overflow = await target.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      assert(overflow < 2, name + ': page too wide (' + overflow + 'px)')
      if (dir && target === page && (await L('.toast').count()))
        await page.evaluate(() => document.querySelector('.toast button')?.click())
      if (dir)
        await target.screenshot({
          path: path.join(dir, engine.name() + '-' + name + '.png'),
          fullPage: target === page || engine === webkit,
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
    await L('.checkDetails').click()
    assert.ok(await L('.proofBench').evaluate((el) => document.activeElement === el))
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }))
    if (renderer === 'WebGL') {
      await L('canvas').press('ArrowRight')
      await press('放大')
      await press('复位')
      await press('纹样平面图')
      await L('.projection img').waitFor()
      await press('立体预览')
    }
    await press('硬木香盒')
    await press('工艺与尺寸')
    await visible('盒面宽度')
    await press('纹样设计')
    await settled()
    await press('六角星芒')
    await L('h1[aria-label="星轨 · 琥珀金"]').waitFor()
    await press('榴花红')
    await L('h1[aria-label="星轨 · 榴花红"]').waitFor()
    await press('圆弧')
    await T(/重 · 圆弧/).waitFor()
    const label = await L('.variantBar').getAttribute('data-key')
    await L('.series button').nth(1).click()
    await settled()
    assert.notEqual(await L('.variantBar').getAttribute('data-key'), label)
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
    await press('下一组栏目')
    assert.ok(await L('.navFlow nav').evaluate((el) => el.scrollLeft > 0))
    await press('上一组栏目')
    assert.equal(await L('.navFlow nav').evaluate((el) => el.scrollLeft), 0)
    await F('演练身份').selectOption('buyer')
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
    await press('清单')
    await L('.gallery.inventory').waitFor()
    await L('.gallery .more summary').first().click()
    await L('.gallery details[open] dd').first().waitFor()
    await check('rights-list')
    await size(355)
    await check('mobile-rights')
    await press('重置')
    assert.equal(await F('纹样关键词').inputValue(), '')
    await press('图录')
    await L('.gallery:not(.inventory)').waitFor()
    await size(1440, 968)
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
    await actor('designer')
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
    await size(1440, 1150)
    await nav('企业服务')
    await press('打样需要哪些资料？')
    await L('.sourceBox .evidence').first().waitFor()
    await check('evidence')
    await press('能给最终报价吗？')
    await visible('需转交核实')
    await L('.verticals button').filter({ hasText: '古典硬木家具' }).click()
    await press('独立站')
    await F('站点语言').selectOption('en')
    await check('newsite')
    const landing = page.waitForEvent('popup')
    await page.getByRole('link', { name: '打开独立站' }).click()
    const guest = await landing
    guest.setDefaultTimeout(12000)
    guest.on('pageerror', (e) => problems.push(e.message.slice(0, 108)))
    await guest.waitForLoadState()
    assert.match(guest.url(), /\/show\/wood\/en\/.*via=show/)
    assert.equal(
      await guest.locator('[rel=canonical]').getAttribute('href'),
      'https://wood.isle.example/en/',
    )
    const lead = guest.locator('#ask')
    await guest.getByRole('link', { name: '日本語' }).click()
    await guest.setViewportSize({ width: 375, height: 780 })
    await guest.getByRole('link', { name: 'English' }).waitFor()
    await check('site-ja', guest)
    await guest.getByRole('link', { name: 'English' }).click()
    await guest.waitForURL(/wood\/en\/.*via=show/)
    await guest.setViewportSize({ width: 1440, height: 960 })
    await guest.waitForLoadState('load')
    await guest.locator('img').evaluate((e) => e.decode())
    await check('site-en', guest)
    await lead.locator('[name=service]').selectOption('sample')
    await lead.locator('[name=market]').selectOption('west')
    await lead.locator('[name=quantity]').fill('12')
    await lead.locator('[name=question]').fill('What should we prepare for a sample?')
    assert.equal(await lead.evaluate((e) => e.checkValidity()), false)
    await lead.locator('[name=consent]').check()
    const reply = guest.waitForResponse(
      (x) => x.url().endsWith('/inquiries') && x.request().method() === 'POST',
    )
    await lead.locator('button').click()
    const posted = await reply
    assert.equal(posted.status(), 201)
    const { id: leadId } = await posted.json()
    await guest.getByText(leadId, { exact: false }).first().waitFor()
    await guest.close()
    await actor('sales')
    await press('查看询盘')
    await L('.options button').filter({ hasText: leadId }).click()
    const prefix = '.contactGrid[data-id="' + leadId + '"]'
    await L(prefix).waitFor()
    assert.match(await F('审核后的答复').inputValue(), /12 calendar days/)
    await check('inquiry')
    const step = async (title, result) => {
      await press(title)
      await fill('本次跟进记录', '虚构演练 · ' + title)
      assert(await B('确认' + title).isDisabled())
      await F('已复核样本资料，操作仅作本机演练').check()
      const pending = page.waitForResponse(
        (x) => x.url().endsWith('/' + leadId + '/actions') && x.request().method() === 'POST',
      )
      await press('确认' + title)
      const res = await pending,
        row = await res.json()
      assert.equal(res.status(), 200)
      assert.deepEqual(
        [row.stage, row.team, row.channel, row.lang],
        [result, '木作试制组', 'show', 'en'],
      )
      await L(prefix + '[data-rev="' + row.rev + '"]').waitFor()
    }
    await step('审核答复', 'ready')
    await step('登记跟进', 'followed')
    await step('确认打样', 'sample')
    await step('模拟成交', 'won')
    await visible('此条询盘已归档')
    assert.equal(await F('确认撤回并清空文字').count(), 0)
    await press('经营看板')
    await L('.salesScore').waitFor()
    assert(Number(await L('.salesScore').getAttribute('data-volume')) > 0)
    await check('metrics')
    await size(380, 830)
    await check('metrics-touch')
    await size(1260)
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
