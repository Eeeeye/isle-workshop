import React, { useState, useEffect } from 'react'
import { ArrowUpRight, FileCheck, Search, BookOpen, LayoutGrid, Rows3, RotateCcw } from 'lucide-react'
import { Reference, initial } from './Bench'
import {
  Art,
  AreaTabs,
  Blank,
  Btn,
  Card,
  Definition,
  Field,
  History,
  IndexTitle,
  Notice,
  Pill,
  Role,
  Select,
  Ticks,
  Waiting,
  dateIn,
  input,
  request,
  useAction,
  useData,
} from './ui'

const labels = {
  pending: '待审校',
  scheduled: '未生效',
  valid: '可使用',
  expired: '已到期',
  rejected: '未通过',
  revoked: '已撤回',
}
function State({ value }) {
  return (
    <Pill
      value={value === 'valid' ? 'good' : value === 'pending' ? 'pending' : 'revise'}
      label={labels[value]}
    />
  )
}
const names = (items) => Object.fromEntries(Object.entries(items).map(([key, row]) => [key, row.name]))
function Permit({ row, rules, app }) {
  const p = row.permit
  return (
    <Definition
      items={[
        ['许可来源', p.source],
        ['权利人', p.holder],
        ...(p.trial
          ? [
              ['试样记录', p.trial],
              ['联名上限', p.limit + ' 件'],
            ]
          : []),
        ['凭证', p.certificate],
        ['有效期', p.start + ' — ' + p.end],
        ['地域', rules.territories[p.territory]],
        ['品类', p.kinds.map((k) => app.catalog.products[k].name).join('、')],
        ['可用范围', p.uses.map((v) => rules.uses[v]).join('、')],
      ]}
    />
  )
}
const defaults = {
  text: '',
  use: 'display',
  kind: '',
  market: 'local',
  reference: null,
}
function Browse({ app, rules }) {
  const [filters, update] = useState(defaults)
  const [list, setList] = useState(false)
  const [generation, rekey] = useState(0)
  const [items, setItems] = useState([])
  const [problem, setProblem] = useState(null)
  const [pending, mark] = useState(true)
  const { catalog, setDraft, go } = app
  useEffect(() => {
    const c = new AbortController()
    mark(true)
    setProblem(null)
    const t = setTimeout(() => {
      request('library/search', {
        method: 'POST',
        body: { ...filters, kind: filters.kind || null },
        signal: c.signal,
      })
        .then((rows) => {
          if (!c.signal.aborted) setItems(rows)
        })
        .catch((e) => {
          if (!c.signal.aborted) setProblem(e)
        })
        .finally(() => {
          if (!c.signal.aborted) mark(false)
        })
    }, 160)
    return () => {
      clearTimeout(t)
      c.abort()
    }
  }, [filters, app.seq])
  function remix(row) {
    const kind = filters.kind || row.permit.kinds[0]
    const base = initial(catalog, kind)
    const { motif, palette, finish, prompt, variant } = row.style
    setDraft({ ...base, source_asset: row.id, idea: { kind, motif, palette, finish, prompt, variant } })
    go('studio')
  }
  return (
    <div className="archive">
      <Card className="searchCard">
        <div className="filterTitle">
          <h2>筛选条件</h2>
          <Btn
            tone="bare"
            icon={RotateCcw}
            onClick={() => {
              update(defaults)
              rekey((g) => g + 1)
            }}
          >
            重置
          </Btn>
        </div>
        <div className="searchBar">
          <Field name="图文检索">
            <div className="textSearch">
              <Search size={17} />
              <input
                aria-label="纹样关键词"
                placeholder="如 莲花、蓝色的海浪"
                maxLength={70}
                {...input(filters, update, 'text')}
              />
            </div>
          </Field>
          <Field name="许可用途">
            <Select
              name="筛选用途"
              value={filters.use}
              options={rules.uses}
              onChange={(use) => update({ ...filters, use })}
            />
          </Field>
          <Field name="适用品类">
            <Select
              name="筛选品类"
              value={filters.kind}
              options={{ '': '全部品类', ...names(catalog.products) }}
              onChange={(kind) => update({ ...filters, kind })}
            />
          </Field>
          <Field name="目标地域">
            <Select
              name="筛选地域"
              value={filters.market}
              options={{ local: '境内样区', overseas: '境外样区' }}
              onChange={(market) => update({ ...filters, market })}
            />
          </Field>
        </div>
        <div className="imageBar">
          <Reference
            key={generation}
            value={filters.reference}
            onChange={(reference) => update({ ...filters, reference })}
          />
        </div>
      </Card>
      <section className="shelf" aria-label="检索结果">
        <div className="indexLine">
          <p aria-live="polite">
            {pending ? (
              '检索中…'
            ) : (
              <>
                <b>{items.length}</b> 份可用纹样<span>按相似度排列</span>
              </>
            )}
          </p>
          <div role="group" aria-label="展示方式">
            <button type="button" onClick={() => setList(false)} aria-pressed={!list}>
              <LayoutGrid size={15} aria-hidden /> 图录
            </button>
            <button type="button" onClick={() => setList(true)} aria-pressed={list}>
              <Rows3 size={15} aria-hidden /> 清单
            </button>
          </div>
        </div>
        {problem ? (
          <Notice>{problem.message}</Notice>
        ) : items.length ? (
          <div className={'gallery' + (list ? ' inventory' : '')} aria-busy={pending}>
            {items.map((r) => (
              <Card key={r.id} className="motifItem">
                <div className="mat">
                  <svg
                    className="crosses"
                    aria-hidden="true"
                    viewBox="0 0 300 238"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth=".7"
                  >
                    <path d="M13 14H25M19 8V20 M275 14H287M281 8V20M13 224H25M19 218V230 M275 224H287M281 218V230" />
                    <circle cx="150" cy="119" r="96" />
                    <path d="M150 16V28M150 210V222M48 119H60M240 119H252" />
                  </svg>
                  <span>{r.id}</span>
                  <Art visual={r.svg} alt={r.title} />
                </div>
                <div className="record">
                  <div className="row apart">
                    <h2>{r.title}</h2>
                    <Pill value="good" label={rules.territories[r.permit.territory]} />
                  </div>
                  <div>
                    <p>{r.summary}</p>
                    <small>{r.matched.join(' · ') || r.style.name}</small>
                  </div>
                  <p className="useSummary">{r.permit.uses.map((x) => rules.uses[x]).join(' · ')}</p>
                </div>
                <div className="itemActions">
                  <details className="more">
                    <summary>查看许可与来源</summary>
                    <Permit row={r} app={app} rules={rules} />
                  </details>
                  <Btn
                    tone="soft"
                    disabled={
                      pending || !r.permit.uses.includes('adapt') || r.permit.territory === 'overseas'
                    }
                    icon={ArrowUpRight}
                    onClick={() => remix(r)}
                  >
                    {!r.permit.uses.includes('adapt') || r.permit.territory === 'overseas'
                      ? '无本地改编许可'
                      : '用此纹样创作'}
                  </Btn>
                </div>
              </Card>
            ))}
          </div>
        ) : pending ? (
          <Waiting />
        ) : (
          <Blank title="未找到符合当前许可的纹样">可以调整地域、用途或品类。</Blank>
        )}
      </section>
    </div>
  )
}

function NewEntry({ app, rules }) {
  const { value: rows, error } = useData('designs?limit=80', app.seq)
  const [design, choose] = useState(app.focus.original || '')
  const [title, name] = useState('')
  const [cap, limit] = useState('')
  const [summary, explain] = useState('')
  const [data, set] = useState({
    source: '',
    holder: '',
    certificate: '',
    start: dateIn(0),
    end: dateIn(365),
    territory: 'local',
    uses: ['display'],
    kinds: [],
  })
  const { busy, submit } = useAction(app.notify)
  if (!rows) return <Waiting error={error} />
  const originals = rows.filter(
    (r) =>
      r.status === 'approved' &&
      !r.outdated &&
      !r.source_asset &&
      (!r.festival || r.festival.state === 'winner'),
  )
  const current = originals.find((r) => r.id === design) || originals[0]
  if (!current)
    return (
      <Blank
        title="需要已复核的原创方案"
        action={<Btn onClick={() => app.go('studio')}>去工作台创作</Btn>}
      >
        改编稿沿用上游许可，不能重新登记为原创。
      </Blank>
    )
  const products = names(app.catalog.products)
  const trial = current.festival
  function sample() {
    if (trial) limit(String(trial.cap))
    name('潮间带 · ' + current.style.name)
    explain('虚构演练，使用自制纹样完成本次登记')
    set({
      source: trial ? trial.entry + ' · 独立限量授权演练凭证' : '演练图册 · 自制样稿',
      holder: '虚构美术工作室',
      certificate: 'TEST-' + current.id,
      start: dateIn(0),
      end: dateIn(365),
      territory: 'local',
      uses: trial ? ['display', 'limited'] : ['display', 'adapt', 'custom'],
      kinds: [current.kind],
    })
  }
  function save() {
    submit(async () => {
      const row = await request('library', {
        method: 'POST',
        role: app.role,
        body: {
          title,
          summary,
          design: current.id,
          permit: trial ? { ...data, trial: trial.id, limit: +cap } : data,
        },
      })
      app.go('library', { library: 'manage', entry: row.id })
    }, '已提交许可，复核前不会开放使用')
  }
  const required =
    title.trim().length < 2 ||
    summary.trim().length < 3 ||
    data.source.trim().length < 2 ||
    data.holder.trim().length < 2 ||
    !data.certificate ||
    !data.uses.length ||
    !data.kinds.length ||
    (trial &&
      (!Number.isInteger(+cap) ||
        +cap < 1 ||
        +cap > trial.cap ||
        data.kinds.length !== 1 ||
        !data.kinds.includes(current.kind) ||
        data.uses.length !== 2 ||
        !data.uses.includes('display') ||
        !data.uses.includes('limited')))
  return (
    <div className="split">
      <Card title="选择确认稿" tag={<FileCheck size={18} />}>
        <Field name="原创稿件">
          <Select
            name="登记稿件"
            value={current.id}
            options={originals.map((t) => [t.id, t.id + ' · ' + t.style.name])}
            onChange={(id) => {
              choose(id)
              name('')
              explain('')
              limit('')
              set({ ...data, holder: '', source: '', uses: ['display'], kinds: [], certificate: '' })
            }}
          />
        </Field>
        <img className="thumbnail" alt="原稿" src={'/api/designs/' + current.id + '/vector'} />
        <Definition
          items={[
            ['图样', current.style.name],
            ['品类', products[current.kind]],
            ['指纹', current.style.stamp],
            ['来源说明', current.style.reference?.source || '内置纹样生成'],
          ]}
        />
        <p className="quiet">
          先核对真实权利材料。演练空间只填写虚构信息与凭证编号，不上传合同、证件或原图。
        </p>
        <Btn tone="paper" disabled={Boolean(current.style.reference)} onClick={sample}>
          填入自制样例
        </Btn>
      </Card>
      <Card title="许可登记">
        {trial && (
          <>
            <p>
              {trial.entry} · 试样记录 {trial.id}。请按独立凭证核对陈列、限量联名及对应品类。上限{' '}
              {trial.cap} 件。
            </p>
            <Field name="联名授权件数">
              <input
                type="number"
                min={1}
                max={trial.cap}
                value={cap}
                onChange={(e) => limit(e.target.value)}
              />
            </Field>
          </>
        )}
        <Field name="名称">
          <input
            maxLength={35}
            placeholder="如 归潮"
            value={title}
            onChange={(e) => name(e.target.value)}
          />
        </Field>
        <Field name="纹样说明">
          <input
            maxLength={120}
            value={summary}
            onChange={(e) => explain(e.target.value)}
            placeholder="记录图意、颜色和适用场景"
          />
        </Field>
        <Field name="授权来源">
          <input maxLength={90} placeholder="创作记录或许可文件出处" {...input(data, set, 'source')} />
        </Field>
        <div className="fieldGrid">
          <Field name="权利人">
            <input maxLength={50} {...input(data, set, 'holder')} />
          </Field>
          <Field name="凭证编号">
            <input maxLength={40} placeholder="如 ART-ALPHA" {...input(data, set, 'certificate')} />
          </Field>
          <Field name="许可起日">
            <input type="date" {...input(data, set, 'start')} />
          </Field>
          <Field name="许可到期日">
            <input type="date" {...input(data, set, 'end')} />
          </Field>
        </div>
        <Field name="许可地域">
          <Select
            options={rules.territories}
            value={data.territory}
            onChange={(territory) => set({ ...data, territory })}
          />
        </Field>
        <div className="field">
          <span>允许品类</span>
          <Ticks options={products} value={data.kinds} change={(kinds) => set({ ...data, kinds })} />
        </div>
        <div className="field">
          <span>允许用途</span>
          <Ticks options={rules.uses} value={data.uses} change={(uses) => set({ ...data, uses })} />
        </div>
        <Role app={app} roles={['editor']}>
          <Btn onClick={save} disabled={busy || required}>
            提交入库审核
          </Btn>
        </Role>
      </Card>
    </div>
  )
}

function Audit({ app, rules }) {
  const { role, seq, focus } = app
  const inventory = useData('library', seq, role)
  const current = inventory.value?.find((x) => x.id === focus.entry) || inventory.value?.[0]
  const record = useData(current ? 'library/' + current.id : null, seq, role)
  if (!inventory.value) return <Waiting error={inventory.error} />
  if (!current) return <Blank title="尚无登记资料" />
  return (
    <div className="split">
      <Card title="许可记录">
        <div className="options">
          {inventory.value.map((r) => (
            <button
              aria-pressed={current.id === r.id}
              key={r.id}
              onClick={() => app.select({ ...focus, entry: r.id })}
            >
              <div className="row apart">
                <b>{r.title}</b>
                <State value={r.effective} />
              </div>
              <small>
                {r.id} · {r.permit.certificate}
              </small>
            </button>
          ))}
        </div>
      </Card>
      {record.value ? (
        <LicenseDetails app={app} rules={rules} row={record.value} key={record.value.version} />
      ) : (
        <Waiting error={record.error} />
      )}
    </div>
  )
}
function LicenseDetails({ app, rules, row }) {
  const { submit, busy } = useAction(app.notify)
  const [note, setNote] = useState(''),
    [checked, confirm] = useState(false)
  const review = (decision) =>
    submit(async () => {
      await request('library/' + row.id + '/moderate', {
        role: app.role,
        method: 'POST',
        body: { decision, checked, note, version: row.version },
      })
      app.refresh()
    }, '已记录许可决定')
  const blocked = busy || !checked || note.trim().length < 3
  return (
    <div className="stack">
      <Card title={row.title} tag={<State value={row.effective} />}>
        <div className="proofHeader">
          {row.svg && <Art visual={row.svg} alt="待审纹样" />}
          <div>
            <b>{row.summary}</b>
            <p className="quiet">
              {row.id} · {row.style.stamp}
            </p>
          </div>
        </div>
        <Permit app={app} rules={rules} row={row} />
        {row.note && <p>最近意见 · {row.note}</p>}
        {['pending', 'valid'].includes(row.state) && (
          <Role app={app} roles={['publisher']}>
            <Field name="许可意见">
              <textarea
                rows={2}
                maxLength={130}
                placeholder="核对依据或撤回理由"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </Field>
            <label className="check">
              <input type="checkbox" checked={checked} onChange={(e) => confirm(e.target.checked)} />
              已检查来源、权利人、凭证与许可范围
            </label>
            <div className="row wrap">
              {row.state === 'pending' ? (
                <>
                  <Btn disabled={blocked} onClick={() => review('valid')}>
                    通过许可
                  </Btn>
                  <Btn tone="paper" disabled={blocked} onClick={() => review('rejected')}>
                    拒绝登记
                  </Btn>
                </>
              ) : (
                <Btn tone="paper" disabled={blocked} onClick={() => review('revoked')}>
                  撤回许可并停止新增使用
                </Btn>
              )}
            </div>
          </Role>
        )}
      </Card>
      <Card title="权利记录">
        <History rows={row.history} />
      </Card>
    </div>
  )
}
export function Library({ app }) {
  const { value: rules, error } = useData('library/rules', app.seq)
  const k = app.focus.library || 'find'
  const props = { rules, app }
  return (
    <>
      <IndexTitle
        title="纹样与授权"
        actions={
          <Btn tone="paper" icon={BookOpen} onClick={() => app.go('studio')}>
            去创作
          </Btn>
        }
      />
      <AreaTabs
        options={{ find: '探索纹样', new: '登记作品', manage: '许可审校' }}
        value={k}
        select={(library) => app.go('library', { library })}
      />
      {!rules ? (
        <Waiting error={error} />
      ) : k === 'find' ? (
        <Browse {...props} />
      ) : k === 'new' ? (
        <NewEntry {...props} />
      ) : (
        <Role app={app} roles={['publisher', 'editor']}>
          <Audit {...props} />
        </Role>
      )}
    </>
  )
}
