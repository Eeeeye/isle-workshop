// Match the demonstration service's decimal limits using thousandths of a millimetre.
// Multiplying two thousandths leaves millionths. All products here fit safe integers.
function measure(data, sample, values, shopCode) {
  const shop = data.shops[shopCode],
    kind = sample.kind
  if (!shop || shop.kind !== kind) throw new Error('工位与工艺不匹配')
  const specs = data.products[kind].specs
  const milli = (n) => Math.round(n * 1000)
  const fields = Object.fromEntries(specs.map((s) => [s.key, s]))
  for (const spec of specs) {
    const n = values[spec.key]
    if (!Number.isFinite(n) || n < spec.min || n > spec.max || Math.abs(n - milli(n) / 1000) > 1e-9)
      throw new Error('尺寸超出范围')
  }
  const checks = data.rules
    .filter((r) => r.kind === kind)
    .map((r) => {
      const spec = fields[r.field],
        value = values[r.field],
        lower = r.op === 'min'
      const bound = milli(shop.caps[r.cap]) * (r.scale ? milli(values[r.scale]) : 1000)
      const ok = lower ? milli(value) * 1000 >= bound : milli(value) * 1000 <= bound
      const limit = (lower ? Math.ceil : Math.floor)(bound / 1000) / 1000
      return {
        id: r.id,
        label: spec.label,
        field: r.field,
        stage: r.stage,
        value,
        bound: bound / 1e6,
        op: lower ? '≥' : '≤',
        ok,
        reason: r.reason,
        tip: r.advice,
        proposal: !ok && limit >= spec.min && limit <= spec.max ? limit : null,
      }
    })
  const projection = data.projection[kind]
  const spacing = Math.floor(
    (sample.distance * projection.diameter_to_span * values.span * 1000) / 200,
  )
  const needed = milli(values.line) + milli(shop.caps.minTool)
  checks.push({
    id: 'motif_gap',
    field: 'span',
    stage: projection.stage,
    label: '相邻纹距',
    value: spacing / 1000,
    bound: needed / 1000,
    op: '≥',
    ok: spacing >= needed,
    reason: '两道刻线间放不下刀路',
    tip: '试用疏纹或放大图样',
    proposal: null,
  })
  return checks
}

module.exports = { measure }
