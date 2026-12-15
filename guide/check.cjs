const assert = require('node:assert/strict')
const cases = require('../work/studio-probes.json')
const data = require('../work/reader.json')
const { generate, gap } = require('./craft.cjs')
const { measure } = require('./measure.cjs')
async function run() {
  assert(cases.length >= 238)
  for (const t of cases) {
    const s = await generate(t.request)
    const visual = s.visual
    for (const [key, x] of Object.entries(t.style))
      assert.deepEqual(visual[key], x, t.request.prompt + ' ' + key)
    assert.deepEqual(visual.path[0], t.first)
    assert(Math.abs(s.distance - t.distance) < 1e-9)
    for (const [sid, failed, value] of t.reports) {
      const checks = measure(data, s, t.values, sid)
      assert.deepEqual(
        checks.filter((r) => !r.ok).map((r) => r.id),
        failed,
      )
      assert.equal(checks.at(-1).value, value)
    }
  }
  assert.equal(
    gap(
      [
        [0, 0],
        [2, 2],
        [3, 1],
      ],
      [
        [1, 0],
        [0, 1],
        [1, 3],
      ],
    ),
    0,
  )
  const art = await generate({ kind: 'case', prompt: '独一份原创红色荷花' })
  assert(!art.visual.svg.includes('独一份') && !art.visual.svg.includes('script'))
  for (const prompt of [
    '',
    '<>',
    '123456789',
    'https://demo.example',
    '收件@域名',
    'a'.repeat(131),
  ]) {
    await assert.rejects(generate({ kind: 'case', prompt }))
  }
  await assert.rejects(generate({ kind: 'case', prompt: '莲花', reference: { permission: false } }))
  console.log(
    cases.length +
      ' designs, ' +
      cases.length * 2 +
      ' shop comparisons and local-only input checks OK',
  )
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
