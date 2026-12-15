import React, { useState, useEffect, useRef } from 'react'
import {
  Check,
  CheckCircle2,
  ChevronDown,
  CircleAlert,
  Download,
  ImagePlus,
  RefreshCw,
  Files,
  ArrowUpRight,
  ArrowRight,
  X,
} from 'lucide-react'
import {
  Art,
  Blank,
  Btn,
  Card,
  Field,
  History,
  IndexTitle,
  Notice,
  Pill,
  Role,
  Select,
  Waiting,
  request,
  time,
  useAction,
  useData,
} from './ui'
import { characterize } from './reference'
import { Model } from './Model'
import { Cut, Motif, TypeMark } from './Devices'

export function initial(catalog, kind = 'pendant') {
  const product = catalog.products[kind]
  return {
    idea: {
      kind,
      prompt: '八瓣莲花，海松青与细金丝，像雨后水面上的微光',
      finish: 'auto',
      palette: 'auto',
      motif: 'auto',
      variant: 0,
    },
    workshop: product.workshop,
    measures: product.defaults,
    source_asset: null,
  }
}
function copyDraft(d) {
  const { kind, prompt, motif, finish, palette, variant, reference } = d.style
  return {
    idea: { kind, prompt, motif, finish, palette, variant, reference },
    workshop: d.shop,
    measures: d.measures,
    source_asset: d.source_asset,
  }
}
function format(n) {
  return +Number(n).toFixed(6)
}
function useVisual(draft) {
  const [result, setResult] = useState(null)
  const [problem, setProblem] = useState(null)
  useEffect(() => {
    const controller = new AbortController()
    const task = setTimeout(() => {
      request('preview', { body: draft, method: 'POST', signal: controller.signal })
        .then((value) => {
          if (!controller.signal.aborted) {
            setResult({ value, draft })
            setProblem(null)
          }
        })
        .catch((error) => {
          if (!controller.signal.aborted) setProblem({ error, draft })
        })
    }, 140)
    return () => {
      clearTimeout(task)
      controller.abort()
    }
  }, [draft])
  return {
    value: result?.value,
    from: result?.draft,
    stale: draft !== result?.draft,
    error: problem?.draft === draft ? problem.error : null,
  }
}
export function Reference({ value, onChange }) {
  const [source, setSource] = useState(value?.source || '')
  const [ok, confirm] = useState(value?.permission || false)
  const [data, setData] = useState(null)
  const [problem, setProblem] = useState('')
  const [working, busy] = useState(false)
  async function file(e) {
    const input = e.currentTarget
    if (!input.files?.[0]) return
    busy(true)
    setProblem('')
    try {
      setData(await characterize(input.files[0]))
    } catch (err) {
      setProblem(err.message)
    } finally {
      input.value = ''
      busy(false)
    }
  }
  const ref = data || value
  return (
    <details className="reference" open={value ? true : undefined}>
      <summary>
        <ImagePlus size={17} />
        {value ? '参考图已应用' : '用图片提取色彩和结构'}
        <ChevronDown size={14} />
      </summary>
      <p className="quiet">用自有或获准参考的图。只传 6 个特征数，原图留在浏览器内。</p>
      <input
        aria-label="选择参考图"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        disabled={working}
        onChange={file}
      />
      {ref && (
        <>
          <div className="refData">
            <i style={{ background: 'rgb(' + ref.rgb.join(',') + ')' }} />
            <span>
              对称 · 密度 · 细节
              <br />
              {ref.profile.map((t) => Math.round(t * 100) + '%').join(' / ')}
            </span>
          </div>
          <Field name="参考来源">
            <input
              value={source}
              maxLength={90}
              onChange={(e) => setSource(e.target.value)}
              placeholder="如 自绘海浪草稿第七版"
            />
          </Field>
          <label className="check">
            <input type="checkbox" checked={ok} onChange={(e) => confirm(e.target.checked)} />
            有权用于本次设计参考
          </label>
          <div className="row wrap">
            <Btn
              tone="soft"
              disabled={!ok || source.trim().length < 2 || working}
              onClick={() => onChange({ ...ref, source, permission: true })}
            >
              应用特征
            </Btn>
            <Btn
              tone="bare"
              icon={X}
              onClick={() => {
                setData(null)
                confirm(false)
                setSource('')
                onChange(null)
              }}
            >
              移除
            </Btn>
          </div>
        </>
      )}
      <Notice>{problem}</Notice>
    </details>
  )
}
function Piece({ app }) {
  const { draft, catalog, setDraft } = app
  function switchProduct(kind) {
    if (draft.idea.kind !== kind)
      setDraft({
        ...initial(catalog, kind),
        idea: { ...draft.idea, kind },
        source_asset: draft.source_asset,
      })
  }
  return (
    <div className="pickPiece" role="group" aria-label="选择产品">
      {Object.entries(catalog.products).map(([key, p]) => (
        <button
          type="button"
          key={key}
          aria-pressed={draft.idea.kind === key}
          onClick={() => switchProduct(key)}
        >
          <TypeMark kind={key} />
          <span>{p.name}</span>
        </button>
      ))}
    </div>
  )
}

function Inspiration({ app, view, preview }) {
  const { draft, setDraft, catalog, role } = app
  const { idea } = draft
  function change(values) {
    setDraft({ ...draft, idea: { ...idea, ...values, variant: 0 } })
  }
  const style = preview.value?.visual
  const selected = style?.name?.split(' · ') || []
  return (
    <div className="inspiration tabbody" hidden={view !== 'decor'} id="decor" aria-label="纹样设计">
      <div className="creative">
        <div className="row apart">
          <label htmlFor="brief">{role === 'buyer' ? '定制想法' : '设计描述'}</label>
          <div className="suggest">
            <span>试试</span>
            {['青色浪花', '六角星芒'].map((word, i) => (
              <button
                key={word}
                onClick={() =>
                  change({
                    prompt: i ? '琥珀金，六角星芒和几何切面' : '海浪轻卷，湖水般的青色，线条柔和',
                    motif: 'auto',
                    finish: 'auto',
                    palette: 'auto',
                  })
                }
              >
                {word}
              </button>
            ))}
          </div>
        </div>
        <div className="briefPad">
          <textarea
            id="brief"
            aria-label="设计描述"
            maxLength={130}
            rows={2}
            placeholder="写下图案、用料或色彩"
            value={idea.prompt}
            onChange={(e) => change({ prompt: e.target.value })}
          />
          {draft.source_asset ? (
            <div className="sourceLine">
              <span>源纹样 {draft.source_asset}</span>
              <Btn
                title="放弃改编，重新创作"
                tone="bare"
                icon={X}
                onClick={() => setDraft(initial(catalog, idea.kind))}
              />
            </div>
          ) : (
            <Reference
              key={idea.reference?.source || 'source'}
              value={idea.reference}
              onChange={(reference) => change({ reference })}
            />
          )}
        </div>
      </div>
      <div className="swatchField">
        <div className="row apart">
          <span>纹样家族</span>
          <small>{selected[0] || ''}</small>
        </div>
        <div className="drawn family" role="group" aria-label="纹样家族">
          {[{ id: 'auto', name: '自动', shape: '根据设计描述匹配' }, ...catalog.motifs].map((m) => (
            <button
              key={m.id}
              type="button"
              title={m.shape}
              aria-pressed={m.id === idea.motif}
              onClick={() => change({ motif: m.id })}
            >
              <Motif id={m.id} /> {m.name}
            </button>
          ))}
        </div>
      </div>
      <div className="swatchField">
        <span>线条风格</span>
        <div className="drawn finishes" role="group" aria-label="线条风格">
          {Object.entries({ auto: '自动', ...catalog.finishes }).map(([id, name]) => (
            <button
              key={id}
              type="button"
              aria-pressed={id === idea.finish}
              onClick={() => change({ finish: id })}
            >
              <Cut id={id} />
              {name}
            </button>
          ))}
        </div>
      </div>
      <div className="swatchField">
        <div className="row apart">
          <span>釉色与镶边</span>
          <small>{selected[1] || ''}</small>
        </div>
        <div className="colors" role="group" aria-label="配色">
          <button
            aria-label="自动配色"
            title="自动配色"
            aria-pressed={idea.palette === 'auto'}
            onClick={() => change({ palette: 'auto' })}
          >
            <span>自动</span>
          </button>
          {catalog.palettes.map((p) => (
            <button
              key={p.id}
              aria-label={p.name}
              title={p.name}
              aria-pressed={idea.palette === p.id}
              onClick={() => change({ palette: p.id })}
            >
              <i
                style={{
                  background:
                    'linear-gradient(132deg,' + p.base + ' 0%,' + p.tone + ' 67%,' + p.metal + ' 68%)',
                }}
              />
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
function Display({ app, preview }) {
  const { value, from, stale, error } = preview
  const { draft, setDraft, catalog } = app
  if (!value)
    return (
      <Card>
        <Waiting text="正在绘制纹样" error={error} />
      </Card>
    )
  const { visual: v, variants } = value
  const product = catalog.products[from.idea.kind]
  function choose(variant) {
    setDraft({ ...draft, idea: { ...draft.idea, variant } })
  }
  return (
    <article aria-busy={stale && !error} className="hero">
      <Model visual={v} measures={from.measures} product={product} />
      <div className="variantBar" data-key={v.stamp}>
        <div className="seriesHeader">
          <h2>同系试样</h2>
          <div className="quiet">
            {v.petals} 重 · {catalog.finishes[v.finish]}
          </div>
        </div>
        <div className="series">
          {variants.map((p, i) => (
            <button
              key={p.stamp}
              aria-pressed={!stale && i === 0}
              disabled={stale}
              onClick={() => choose(p.variant)}
            >
              <Art visual={p.svg} alt="" />
              <span>
                {['当前', '其二', '其三'][i]}
                <small>{p.petals} 重</small>
              </span>
            </button>
          ))}
        </div>
        <Btn
          tone="bare"
          icon={RefreshCw}
          disabled={stale}
          onClick={() => choose((v.variant + 3) % 10000)}
        >
          换一组
        </Btn>
      </div>
    </article>
  )
}
function shopOptions(rows, kind) {
  return rows.filter((t) => t.kind === kind).map((t) => [t.id, t.name + ' · ' + t.equip])
}

function Reason({ row, onFix }) {
  return (
    <div className="failure">
      <div>
        <strong>
          {row.stage} · {row.reason}
        </strong>
        <p>{row.change}</p>
      </div>
      {onFix && row.proposal != null && (
        <Btn tone="bare" onClick={() => onFix(row)}>
          改为 {format(row.proposal)}
        </Btn>
      )}
    </div>
  )
}
function Verdict({ report, onFix, inspect }) {
  return (
    <>
      <div className={'verdict ' + (report.feasible ? 'pass' : 'fail')}>
        {report.feasible ? <CheckCircle2 size={19} /> : <CircleAlert size={19} />}
        <div>
          <b>{report.verdict}</b>
          {inspect ? (
            <button className="checkDetails" onClick={inspect}>
              查看判据
              <span>
                {report.checks.length - report.failed.length}/{report.checks.length}
              </span>
              <ChevronDown aria-hidden size={14} />
            </button>
          ) : (
            <small>
              工位版本 {report.revision} · {report.checks.length - report.failed.length} /{' '}
              {report.checks.length} 项达标
            </small>
          )}
        </div>
      </div>
      {report.checks
        .filter((r) => !r.ok)
        .map((r) => (
          <Reason row={r} key={r.id} onFix={onFix} />
        ))}
    </>
  )
}
function Dimensions({ app, preview, view, select, inspect }) {
  const { draft, setDraft, role, notify, catalog, showDesign } = app
  const { measures, idea, workshop } = draft
  const product = catalog.products[idea.kind]
  const { submit, busy } = useAction(notify)
  const { value, stale, error } = preview
  const report = stale ? null : value.report
  const bad = report?.checks.filter((r) => !r.ok).map((r) => r.field) || []
  function set(key, value) {
    setDraft({ ...draft, measures: { ...measures, [key]: value } })
  }
  function save() {
    submit(async () => {
      const record = await request('designs', { method: 'POST', body: draft, role })
      showDesign(record.id)
      notify(
        record.report.feasible ? '方案已保存，等待复核' : '已存为受限稿，请先调整尺寸',
        record.report.feasible,
      )
    })
  }
  const physical = report?.feasible
  return (
    <aside className="inspector" aria-label="设计与工艺">
      <div className="toolHeading">
        <div role="group" aria-label="编辑内容">
          <button
            type="button"
            aria-pressed={view === 'decor'}
            aria-controls="decor"
            onClick={() => select('decor')}
          >
            纹样设计
          </button>
          <button
            type="button"
            aria-pressed={view === 'build'}
            aria-controls="build"
            onClick={() => select('build')}
          >
            工艺与尺寸
          </button>
        </div>
        <button className="toReview" onClick={() => app.go('review')}>
          查看送审稿 <ArrowUpRight aria-hidden size={15} />
        </button>
      </div>
      <Piece app={app} />
      <Inspiration app={app} preview={preview} view={view} />
      <div className="dimension tabbody" id="build" hidden={view !== 'build'} aria-label="工艺与尺寸">
        <Field name="试制工位">
          <Select
            name="试制工位"
            value={workshop}
            options={shopOptions(catalog.workshops, idea.kind)}
            onChange={(id) => setDraft({ ...draft, workshop: id })}
          />
        </Field>
        <div className="row apart metricTitle">
          <span>规格参数 · mm</span>
          <Btn
            tone="bare"
            icon={RotateBack}
            onClick={() => setDraft({ ...draft, measures: product.defaults })}
          >
            恢复样例
          </Btn>
        </div>
        <div className="readouts">
          {product.specs.map((s) => {
            const m = measures[s.key]
            return (
              <div className={'metric ' + (bad.includes(s.key) ? 'wrong' : '')} key={s.key}>
                <label htmlFor={'num-' + s.key}>{s.label}</label>
                <input
                  aria-label={s.label + '滑杆'}
                  type="range"
                  min={s.min}
                  max={s.max}
                  step={s.step}
                  value={m === '' ? s.min : m}
                  onChange={(e) => set(s.key, Number(e.target.value))}
                />
                <input
                  id={'num-' + s.key}
                  type="number"
                  min={s.min}
                  max={s.max}
                  step="any"
                  value={m}
                  onChange={(e) => set(s.key, e.target.value === '' ? '' : Number(e.target.value))}
                />
              </div>
            )
          })}
        </div>
      </div>
      <div className="decision">
        <div className="verdictWrap" aria-live="polite">
          {error ? (
            <Notice>{error.message}</Notice>
          ) : report ? (
            <Verdict report={report} inspect={inspect} onFix={(r) => set(r.field, r.proposal)} />
          ) : (
            <div className="checking">正在评估当前规格…</div>
          )}
        </div>
        {report?.failed.includes('motif_gap') && (
          <Btn
            tone="soft"
            onClick={() =>
              setDraft({
                ...draft,
                idea: { ...idea, prompt: '四瓣莲花，圆弧', finish: 'soft', motif: 'lotus', variant: 0 },
              })
            }
          >
            试用疏纹并重新评估
          </Btn>
        )}
        <Role app={app} roles={['designer', 'buyer']}>
          <Btn disabled={busy || stale} onClick={save}>
            {physical === false ? '存为受限稿' : '保存并送复核'}
            <ArrowRight aria-hidden size={20} />
          </Btn>
        </Role>
      </div>
    </aside>
  )
}
function RotateBack() {
  return <RefreshCw size={13} />
}
export function Details({ report }) {
  if (!report) return null
  return (
    <>
      <ul className="constraints">
        {report.checks.map((r) => (
          <li key={r.id} className={r.ok ? 'met' : 'missed'}>
            <span>{r.stage}</span>
            <b>{r.label}</b>
            <span className="num">{format(r.value)} mm</span>
            <span className="num">
              {r.symbol} {format(r.bound)} mm
            </span>
            {r.ok ? (
              <Check size={16} aria-label="通过" />
            ) : (
              <CircleAlert size={16} aria-label="未通过" />
            )}
          </li>
        ))}
      </ul>
      {report.analogy && (
        <div className="analog">
          <p>
            <b>样本类比 · {report.analogy.lean}</b>　最紧约束为{report.analogy.critical}
          </p>
          <p className="quiet">
            参考合成试样 {report.analogy.neighbors.join('、')}，其中 {report.analogy.votes}{' '}
            件建议送审。以逐项检查和工艺师意见为准。
          </p>
        </div>
      )}
    </>
  )
}
function Examples({ app, edit }) {
  const { value: results, error } = useData('proof')
  const { draft, setDraft, catalog } = app
  function load(id) {
    const f = catalog.fixtures.find((x) => x.id === id)
    if (!f) return
    setDraft({
      ...draft,
      source_asset: null,
      idea: { ...initial(catalog, f.kind).idea, prompt: f.prompt },
      workshop: f.workshop,
      measures: f.measure,
    })
    edit('build')
    window.scrollTo({ top: 0 })
  }
  return (
    <Card
      title="用样例试做"
      tag={
        results && (
          <Pill
            value="good"
            label={results.filter((t) => t.consistent).length + ' / ' + results.length + ' 基准一致'}
          />
        )
      }
    >
      <p className="quiet">基准取自出厂配置。载入后改用当前工位规则，不影响已保存稿件。</p>
      {error && <Notice>{error.message}</Notice>}
      <div className="fixtures">
        {catalog.fixtures.map((f) => (
          <button key={f.id} onClick={() => load(f.id)}>
            <span className={f.expected.length ? 'neg' : ''}>{f.id}</span>
            {f.title}
          </button>
        ))}
      </div>
    </Card>
  )
}
export function Bench({ app }) {
  const preview = useVisual(app.draft)
  const { value, stale } = preview
  const [view, edit] = useState('decor')
  const bench = useRef(null)
  function inspect() {
    bench.current?.focus({ preventScroll: true })
    bench.current?.scrollIntoView({
      block: 'start',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    })
  }
  return (
    <>
      <section className="worktable" aria-label="创意工作台">
        <Display app={app} preview={preview} />
        <Dimensions app={app} preview={preview} view={view} select={edit} inspect={inspect} />
      </section>
      <div className="twocol container proofBench" ref={bench} tabIndex={-1} aria-label="工艺判据和试样">
        <Card
          title="工位判断依据"
          tag={value && <span className="step">规则版本 {value.report.standard.slice(0, 8)}</span>}
        >
          {!stale && (
            <>
              <Details report={value.report} />
              <p className="quiet">{value.visual.trace.join(' · ')}</p>
              <p className="quiet">
                从图样计算相邻轮廓距离，应至少容纳刻线和刀路。材质效果用于选款，打样前由工艺师核对剖面、公差和实际刀路。
              </p>
            </>
          )}
        </Card>
        <Examples app={app} edit={edit} />
      </div>
    </>
  )
}

export function Review({ app }) {
  const { focus, showDesign, seq, go, catalog, setDraft } = app
  const { value: records, error } = useData('designs', seq)
  const id = focus.design || records?.[0]?.id
  const { value: d, error: err } = useData(id ? 'designs/' + id : null, seq)
  return (
    <>
      <IndexTitle
        title="工艺复核"
        actions={
          <Btn tone="paper" onClick={() => go('studio')} go>
            返回创意工作台
          </Btn>
        }
      />
      {!records ? (
        <Waiting error={error} />
      ) : records.length === 0 ? (
        <Blank title="还没有送审稿" action={<Btn onClick={() => go('studio')}>创作第一份稿件</Btn>}>
          在工作台保存方案后，这里会显示尺寸判据和复核记录。
        </Blank>
      ) : (
        <div className="split">
          <Card title="最近的稿件" tag={<span className="step">{records.length}</span>}>
            <div className="options">
              {records.map((x) => (
                <button key={x.id} aria-pressed={x.id === id} onClick={() => showDesign(x.id)}>
                  <div className="row apart">
                    <b>{x.style.name}</b>
                    <Pill
                      value={x.outdated ? 'revise' : x.status}
                      label={x.outdated ? '已过期' : null}
                    />
                  </div>
                  <small>
                    {catalog.products[x.kind].name} · {x.shop} · {time(x.created)}
                  </small>
                  <small>{x.id}</small>
                </button>
              ))}
            </div>
          </Card>
          {d ? (
            <Inspect
              key={id}
              app={app}
              d={d}
              copy={() => {
                setDraft(copyDraft(d))
                go('studio')
              }}
            />
          ) : (
            <Waiting error={err} />
          )}
        </div>
      )}
    </>
  )
}
function Inspect({ app, d, copy }) {
  const { role, notify, refresh, catalog } = app
  const { busy, submit } = useAction(notify)
  const [note, setNote] = useState('')
  const [checked, setChecked] = useState(false)
  async function decide(decision) {
    await submit(
      async () => {
        await request('designs/' + d.id + '/review', {
          role,
          method: 'POST',
          body: { decision, note, stamp: d.style.stamp },
        })
        refresh()
      },
      decision === 'approved' ? '复核通过，已记录意见' : '已退回修改',
    )
  }
  const product = catalog.products[d.kind]
  const who = catalog.workshops.find((x) => x.id === d.shop)
  return (
    <div className="stack">
      <Card title={d.style.name} tag={<Pill value={d.status} />}>
        <div className="proofHeader">
          <Art visual={d.visual} alt={d.style.name} />
          <div>
            <b>
              {product.name} · {who.name} · {catalog.people[d.owner]}
            </b>
            <p>{d.style.prompt || '自选纹样参考'}</p>
            <small>
              方案 {d.id} · 稿件指纹 {d.style.stamp}
            </small>
          </div>
        </div>
        <div className="row wrap">
          <Btn tone="soft" icon={Download} href={'/api/designs/' + d.id + '/vector'} download>
            导出 SVG
          </Btn>
          <Btn tone="paper" icon={Files} onClick={copy}>
            复制到工作台
          </Btn>
        </div>
        {d.outdated && <Notice>工位规则已更新，此稿禁止新投产。复制到工作台重新评估。</Notice>}
        <Verdict
          report={
            d.status === 'approved' || d.status === 'revise'
              ? {
                  ...d.report,
                  verdict: '送审时初判可做 · ' + (d.status === 'approved' ? '复核通过' : '已退回修改'),
                }
              : d.report
          }
        />
        <Details report={d.report} />
        <p className="quiet">验收要求 · {product.grade}</p>
        {d.status === 'pending' && !d.outdated && (
          <Role roles={['reviewer']} app={app}>
            <div className="stack">
              <Field name="复核意见">
                <textarea
                  rows={2}
                  placeholder="填写试制意见或需要修改的尺寸"
                  value={note}
                  maxLength={120}
                  onChange={(e) => setNote(e.target.value)}
                />
              </Field>
              <label className="check">
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(e) => setChecked(e.target.checked)}
                />
                已对照确认图样、工位版本和质量要求
              </label>
              <div className="row wrap">
                <Btn
                  icon={Check}
                  disabled={busy || !checked || note.trim().length < 3}
                  onClick={() => decide('approved')}
                >
                  确认通过
                </Btn>
                <Btn
                  tone="paper"
                  disabled={busy || note.trim().length < 3}
                  onClick={() => decide('revise')}
                >
                  退回修改
                </Btn>
              </div>
            </div>
          </Role>
        )}
        {d.note && <p>工艺师意见 · {d.note}</p>}
        {d.status === 'approved' && !d.outdated && (
          <div className="row wrap">
            <Btn onClick={() => app.go('production', { flow: 'new', selection: d.id })} go>
              {d.owner === 'buyer' ? '发起定制' : '发起预售或联名'}
            </Btn>
            {!d.source_asset && (
              <Btn tone="paper" onClick={() => app.go('library', { library: 'new', original: d.id })}>
                登记纹样许可
              </Btn>
            )}
          </div>
        )}
      </Card>
      <Card title="操作记录">
        <History rows={d.history} />
      </Card>
    </div>
  )
}
export function Equipment({ app }) {
  const { catalog } = app
  const [key, setKey] = useState('J1')
  const shop = catalog.workshops.find((s) => s.id === key)
  return (
    <>
      <IndexTitle title="工位规则">更新后仅影响新判断。旧稿保留原始阈值，并停止用于新投产。</IndexTitle>
      <div className="split">
        <Card title="选择工位">
          <div className="options">
            {catalog.workshops.map((s) => (
              <button key={s.id} aria-pressed={s.id === key} onClick={() => setKey(s.id)}>
                <div className="row apart">
                  <b>
                    {s.id} · {s.name}
                  </b>
                  <span className="step">v{s.revision}</span>
                </div>
                <small>
                  {catalog.products[s.kind].name} · {s.equip}
                </small>
              </button>
            ))}
          </div>
        </Card>
        <EquipmentForm app={app} key={key + '-' + shop.revision} shop={shop} />
      </div>
    </>
  )
}
function EquipmentForm({ app, shop }) {
  const { catalog, role, notify, refresh, seq } = app
  const { submit, busy } = useAction(notify)
  const [caps, setCaps] = useState(shop.caps)
  const [note, setNote] = useState('')
  const { value: history, error } = useData('equipment/' + shop.id + '/history', seq)
  const product = catalog.products[shop.kind]
  const rules = catalog.rules.filter((r) => r.kind === shop.kind)
  const field = (k) => product.specs.find((s) => s.key === k)
  const save = () =>
    submit(async () => {
      await request('equipment/' + shop.id, {
        method: 'PUT',
        role,
        body: { caps, revision: shop.revision, note },
      })
      refresh()
    }, '已启用新工位版本')
  return (
    <div className="stack">
      <Card
        title={shop.name + ' · 设备能力'}
        tag={<Pill value="good" label={'版本 ' + shop.revision} />}
      >
        <div className="equipmentList">
          {rules.map((r) => (
            <div className="equip" key={r.id}>
              <div>
                <b>
                  {r.stage} · {field(r.field).label} {r.op === 'min' ? '≥' : '≤'}{' '}
                  {r.scale ? field(r.scale).label + ' × 比例' : '阈值'}
                </b>
                <small>
                  {r.reason} · {r.advice}
                </small>
              </div>
              <div className="row">
                <input
                  aria-label={'工位 ' + r.id}
                  type="number"
                  step=".001"
                  disabled={role !== 'manager'}
                  value={caps[r.cap]}
                  onChange={(e) =>
                    setCaps({ ...caps, [r.cap]: e.target.value === '' ? '' : Number(e.target.value) })
                  }
                />
                <span className="quiet">{r.scale ? '比例' : 'mm'}</span>
              </div>
            </div>
          ))}
        </div>
        <Role roles={['manager']} app={app}>
          <Field name="变更理由">
            <input
              value={note}
              maxLength={110}
              placeholder="如 新批次铸造样片已复测"
              onChange={(e) => setNote(e.target.value)}
            />
          </Field>
          <Btn disabled={busy || note.trim().length < 3} onClick={save}>
            发布新版本
          </Btn>
        </Role>
      </Card>
      <Card title="修订记录">
        {history ? (
          <>
            <History rows={history} />
            {history.map((t) => (
              <p className="quiet" key={t.seq}>
                版本 {t.data.previous} → {t.data.previous + 1} ·{' '}
                {Object.entries(t.data.changed)
                  .map(
                    ([key, v]) =>
                      field(rules.find((r) => r.cap === key).field).label + ' ' + v[0] + ' → ' + v[1],
                  )
                  .join('，')}
              </p>
            ))}
          </>
        ) : (
          <Waiting error={error} />
        )}
      </Card>
    </div>
  )
}
