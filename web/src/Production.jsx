import React, { useState } from 'react'
import { TicketSheet } from './TicketSheet'
import {
  ArrowRight,
  PackagePlus,
  CheckCircle2,
  Clock3,
  FileCheck2,
  FilePlus2,
  ReceiptText,
} from 'lucide-react'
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
  money,
  request,
  time,
  token,
  useAction,
  useData,
} from './ui'

const market = { local: '境内样区', overseas: '境外样区' }
const offerModes = { custom: '参与式定制', presale: '设计师预售', limited: '艺术家联名' }
function Shares({ items, production }) {
  return (
    <div className="chips">
      {Object.entries(items).map(([k, v]) => (
        <span key={k}>
          {production.accounts[k]} {v / 100}%
        </span>
      ))}
    </div>
  )
}
function Rules({ terms, production }) {
  return (
    <div className="conditions">
      <p>
        <b>成品标准</b>　{terms.quality}
      </p>
      <p>
        <b>品控</b>　{terms.qc}
      </p>
      <p>
        <b>争议与退款</b>　{terms.refund}
      </p>
      <Shares items={terms.shares} production={production} />
    </div>
  )
}
function Specs({ row, app }) {
  const prod = app.catalog.products[row.kind]
  return (
    <div className="chips">
      {prod.specs.map((p) => (
        <span key={p.key}>
          {p.label} {row.measures[p.key]} mm
        </span>
      ))}
    </div>
  )
}

function NewEdition({ app, production }) {
  const { value: all, error } = useData('designs?limit=80', app.seq)
  const [chosen, choose] = useState(app.focus.selection || '')
  if (!all) return <Waiting error={error} />
  const valid = all.filter((x) => x.status === 'approved' && !x.outdated)
  if (!valid.length)
    return (
      <Blank title="先准备可制作的稿件" action={<Btn onClick={() => app.go('studio')}>进入工作台</Btn>}>
        定制顾客可发起个人定制。设计师可发起原创预售或限量联名。请先完成工艺复核。
      </Blank>
    )
  const selected = valid.find((x) => x.id === chosen) || valid[0]
  return (
    <div className="split">
      <Card title="已复核稿件">
        <div className="options">
          {valid.map((r) => (
            <button key={r.id} aria-pressed={r.id === selected.id} onClick={() => choose(r.id)}>
              <div className="row apart">
                <b>{r.style.name}</b>
                <Pill value="good" label={app.catalog.people[r.owner]} />
              </div>
              <small>
                {r.id} · {app.catalog.products[r.kind].name}
              </small>
            </button>
          ))}
        </div>
      </Card>
      <Compose app={app} production={production} row={selected} key={selected.id} />
    </div>
  )
}
function Compose({ app, production, row }) {
  const designer = row.owner === 'designer'
  const { submit, busy, error } = useAction(app.notify)
  const prod = app.catalog.products[row.kind]
  const [mode, setMode] = useState(row.festival ? 'limited' : designer ? 'presale' : 'custom')
  const [title, setTitle] = useState(row.style.name + ' ' + prod.name)
  const [price, setPrice] = useState((prod.cost / 100).toFixed(2))
  const [capacity, limit] = useState(row.festival?.limit || (designer ? 12 : 1)),
    [goal, setGoal] = useState(3)
  const [lead, days] = useState(prod.lead)
  const [territory, area] = useState('local')
  const [cutoff, setEnd] = useState(dateIn(5))
  const [agreed, approve] = useState(false)
  const [key] = useState(token)
  const choice = production.modes[mode]
  const blocked =
    busy ||
    !agreed ||
    !/^\d{1,5}(\.\d{1,2})?$/.test(price) ||
    Number(price) < 1 ||
    Number(price) > 50000 ||
    Number(lead) < prod.lead ||
    !Number.isInteger(+lead) ||
    +capacity < 1 ||
    (row.festival && (row.festival.review !== 'valid' || +capacity > row.festival.limit)) ||
    (mode === 'presale' && (!cutoff || +capacity < +goal || +goal < 2)) ||
    title.trim().length < 2
  const send = () =>
    submit(
      async () => {
        const edition = await request('editions', {
          role: app.role,
          method: 'POST',
          body: {
            design: row.id,
            mode,
            title,
            market: territory,
            unit_price: Math.round(Number(price) * 100),
            goal: mode === 'presale' ? +goal : 1,
            capacity: +capacity,
            lead: +lead,
            close_date: mode === 'presale' ? cutoff : null,
            agreed,
            token: key,
          },
        })
        app.go('production', { flow: 'browse', edition: edition.id })
      },
      mode === 'limited' ? '已送工厂确认联名' : '款式已登记，可以模拟下单',
    )
  return (
    <Card title="发起共创" tag={<span className="step">款式设置</span>}>
      <div className="proofHeader">
        <img alt="确认图样" src={'/api/designs/' + row.id + '/vector'} />
        <div>
          <b>
            {prod.name} · {row.style.name}
          </b>
          <p>{row.style.prompt}</p>
          <small>
            复核稿 {row.id} · 工位 {row.shop} v{row.revision}
          </small>
        </div>
      </div>
      <Specs row={row} app={app} />
      {row.source_asset && (
        <p className="quiet">改编自 {row.source_asset}，系统将检查品类、用途、地域和交期。</p>
      )}
      {row.style.reference && (
        <Notice>参考图的使用确认仅覆盖构思。请先将该稿件登记并获得生产许可。</Notice>
      )}
      <div className="fieldGrid">
        {row.festival && (
          <div className="quiet">
            <b>赛稿 {row.festival.entry}</b>
            <p>
              {row.festival.review === 'valid'
                ? '仅可登记一款，上限 ' + row.festival.limit + ' 件。'
                : '完成试制、终评及独立许可审校后可登记。'}
            </p>
            <Btn tone="paper" onClick={() => app.go('festival', { entryCode: row.festival.entry })}>
              查看赛稿
            </Btn>
          </div>
        )}
        <Field name="共创方式">
          <Select
            name="共创方式"
            options={Object.entries(offerModes).filter(
              ([k]) => production.modes[k].owner === row.owner && (!row.festival || k === 'limited'),
            )}
            value={mode}
            onChange={(v) => {
              setMode(v)
              approve(false)
            }}
          />
        </Field>
        <Field name="目标地域">
          <Select options={market} name="目标地域" value={territory} onChange={area} />
        </Field>
      </div>
      <Field name="款式名称">
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={38} />
      </Field>
      <div className="fieldGrid">
        <Field name="模拟单价（元）">
          <input
            inputMode="decimal"
            maxLength={8}
            value={price}
            onChange={(e) => setPrice(e.target.value)}
          />
        </Field>
        <Field name="承诺工期（自然日）" hint={'样例工期至少 ' + prod.lead + ' 天'}>
          <input
            aria-label="承诺工期（自然日）"
            value={lead}
            type="number"
            min={prod.lead}
            max={90}
            onChange={(e) => days(e.target.value)}
          />
        </Field>
        {designer && (
          <Field name={mode === 'limited' ? '限量件数' : '预售上限'}>
            <input
              type="number"
              min={1}
              max={2000}
              value={capacity}
              onChange={(e) => limit(e.target.value)}
            />
          </Field>
        )}
        {mode === 'presale' && (
          <>
            <Field name="成团数量">
              <input
                type="number"
                min={2}
                max={2000}
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
              />
            </Field>
            <Field name="截止日">
              <input
                type="date"
                min={dateIn(0)}
                max={dateIn(60)}
                value={cutoff}
                onChange={(e) => setEnd(e.target.value)}
              />
            </Field>
          </>
        )}
      </div>
      <Rules
        production={production}
        terms={{
          quality: prod.grade,
          qc: production.quality,
          refund: production.terms,
          shares: choice.shares,
        }}
      />
      <Role app={app} roles={[row.owner]}>
        <label className="check">
          <input type="checkbox" checked={agreed} onChange={(e) => approve(e.target.checked)} />
          已核实创作来源、制作许可、批量和验收条件
        </label>
        <Btn disabled={blocked} icon={PackagePlus} onClick={send}>
          {mode === 'limited' ? '提交联名确认' : '登记款式'}
        </Btn>
      </Role>
      <Notice>{error}</Notice>
    </Card>
  )
}

const editionStatus = { awaiting: '待工厂确认', expired: '已截止', stopped: '未通过', live: '可下单' }
function Stage({ e }) {
  const state = e.stage === 'live' && e.reason ? '已暂停' : editionStatus[e.stage]
  return (
    <Pill value={!e.reason ? 'good' : e.stage === 'awaiting' ? 'pending' : 'revise'} label={state} />
  )
}
function Partner({ row, app }) {
  const [note, set] = useState('')
  const { submit, busy } = useAction(app.notify)
  const decide = (approved) =>
    submit(
      async () => {
        await request('editions/' + row.id + '/confirm', {
          method: 'POST',
          role: app.role,
          body: { approved, note, version: row.ver },
        })
        app.refresh()
      },
      approved ? '已确认联名' : '未确认联名',
    )
  return (
    <Role app={app} roles={['factory']}>
      <Field name="联名复核意见">
        <input
          placeholder="请复核图样、上限、使用区域和交期"
          value={note}
          onChange={(e) => set(e.target.value)}
          maxLength={110}
        />
      </Field>
      <div className="row wrap">
        <Btn disabled={busy || note.trim().length < 3} onClick={() => decide(true)}>
          工厂确认联名
        </Btn>
        <Btn tone="paper" disabled={busy || note.trim().length < 3} onClick={() => decide(false)}>
          拒绝联名
        </Btn>
      </div>
    </Role>
  )
}
function EndPresale({ row, app }) {
  const [note, set] = useState('')
  const { submit, busy } = useAction(app.notify)
  const end = () =>
    submit(async () => {
      await request('editions/' + row.id + '/close', { method: 'POST', role: app.role, body: { note } })
      app.refresh()
    }, '已核对并关闭预售')
  return (
    <Role app={app} roles={['manager']}>
      <Notice>
        {row.released
          ? '本次预售已成团，关闭后继续履行已接订单。'
          : '未成团，关闭后所有尚未退款的订单将全额退回。'}
      </Notice>
      <Field name="截止核对意见">
        <input value={note} onChange={(e) => set(e.target.value)} maxLength={100} />
      </Field>
      <Btn disabled={busy || note.trim().length < 3} onClick={end}>
        核对到期订单并关闭
      </Btn>
    </Role>
  )
}
function Purchase({ app, row }) {
  const [qty, set] = useState('1')
  const [ok, agree] = useState(false),
    [key] = useState(token)
  const { submit, busy, error } = useAction(app.notify)
  const buy = () =>
    submit(async () => {
      const order = await request('orders', {
        method: 'POST',
        role: app.role,
        body: { token: key, quantity: +qty, agreed: ok, edition: row.id, version: row.ver },
      })
      app.go('production', { flow: 'orders', order: order.id })
    }, '模拟预留成功，订单和金额已记录')
  const limit = Math.min(row.balance, 20)
  return (
    <Role app={app} roles={['buyer']}>
      <div className="checkout">
        <Field name="订购数量">
          <input
            aria-label="订购数量"
            type="number"
            min={1}
            max={limit}
            step={1}
            value={qty}
            onChange={(e) => set(e.target.value)}
            disabled={limit === 1}
          />
        </Field>
        <div>
          <small>模拟合计</small>
          <div className="total">{money(row.unit_price * (+qty || 0))}</div>
        </div>
      </div>
      <label className="check">
        <input type="checkbox" checked={ok} onChange={(e) => agree(e.target.checked)} />
        已核对工艺、交期、质检和退款约定
      </label>
      <Btn
        onClick={buy}
        disabled={busy || !ok || +qty < 1 || !Number.isInteger(+qty) || +qty > limit}
        go
      >
        模拟下单
      </Btn>
      <Notice>{error}</Notice>
    </Role>
  )
}
function Edition({ app, row, production }) {
  const terms = row.agreed
  const latest = new Date(
    Math.max(Date.parse(dateIn(0)), row.close_date && !row.released ? Date.parse(row.close_date) : 0) +
      row.lead * 86400000,
  )
    .toISOString()
    .slice(0, 10)
  return (
    <div className="stack">
      <Card title={row.title} tag={<Stage e={row} />}>
        <div className="proofHeader">
          {row.image && <Art visual={row.image} alt={row.title} />}
          <div>
            <small>
              {terms.type} · {app.catalog.products[row.kind].name}
            </small>
            <div className="total">
              {money(row.unit_price)} <small>/ 件</small>
            </div>
            <small>
              {row.id} · {market[row.market]}
            </small>
          </div>
        </div>
        {row.mode === 'presale' && (
          <div className="progress">
            <div className="row apart">
              <b>{row.released ? '已成团' : '成团进度'}</b>
              <span>
                {row.active_count} / {row.goal} 件
              </span>
            </div>
            <progress max={row.goal} value={Math.min(row.active_count, row.goal)} />
            <small>截止 {row.close_date}，当日有效。成团后不撤销生产承诺。</small>
          </div>
        )}
        <Definition
          items={[
            [
              '制作工位',
              terms.workshop.name + ' · ' + terms.workshop.id + ' v' + terms.workshop.revision,
            ],
            ['工艺流程', terms.steps.join(' → ')],
            ['图样指纹', terms.design_stamp],
            ['授权来源', row.license.origin + (row.license.asset ? ' · ' + row.license.asset : '')],
            ['模拟交期', row.lead + ' 天 · 当前下单最迟 ' + latest],
            [
              row.mode === 'limited' ? '限量与余号' : '可订数量',
              '剩余 ' + row.balance + ' / ' + row.capacity + ' 件',
            ],
            ...(row.factory_note ? [['联名意见', row.factory_note]] : []),
          ]}
        />
        <Rules terms={terms} production={production} />
        {row.stage === 'awaiting' ? (
          <Partner row={row} app={app} />
        ) : row.stage === 'live' && row.close_date && row.close_date < dateIn(0) ? (
          <EndPresale row={row} app={app} />
        ) : row.reason ? (
          <Notice>{row.reason}</Notice>
        ) : (
          <Purchase row={row} app={app} />
        )}
      </Card>
      <Card title="款式记录">
        <History rows={row.history} />
      </Card>
    </div>
  )
}
function Browse({ app, production }) {
  const { value: items, error } = useData('editions', app.seq)
  const uid = app.focus.edition || items?.[0]?.id
  const { value: row, error: err } = useData(uid ? 'editions/' + uid : null, app.seq)
  if (!items) return <Waiting error={error} />
  if (!items.length)
    return (
      <Blank
        title="暂无可下单款式"
        action={<Btn onClick={() => app.go('production', { flow: 'new' })}>发起共创</Btn>}
      >
        根据已复核稿件发起原创预售、参与式定制或限量联名。
      </Blank>
    )
  return (
    <div className="split">
      <Card title="共创款式" tag={<span className="step">{items.length}</span>}>
        <div className="options">
          {items.map((r) => (
            <button
              key={r.id}
              aria-pressed={r.id === uid}
              onClick={() => app.select({ ...app.focus, edition: r.id })}
            >
              <div className="row apart">
                <b>{r.title}</b>
                <Stage e={r} />
              </div>
              <small>
                {offerModes[r.mode]} · {money(r.unit_price)}
              </small>
              <small>{r.id}</small>
            </button>
          ))}
        </div>
      </Card>
      {row ? (
        <Edition row={row} key={row.id} app={app} production={production} />
      ) : (
        <Waiting error={err} />
      )}
    </div>
  )
}

const stages = [
  ['预留', ['gathering', 'reserved']],
  ['工艺单', ['ticketed']],
  ['派单', ['assigned']],
  ['品控', ['inspecting', 'rework', 'passed']],
  ['发货', ['shipped']],
  ['签收', ['received']],
  ['分成', ['settled']],
]
export function Progress({ status }) {
  const step = stages.findIndex(([, states]) => states.includes(status))
  if (step === -1) return null
  return (
    <ol className="journey">
      {stages.map(([title], i) => (
        <li key={title} className={i < step ? 'done' : i === step ? 'now' : ''}>
          <span>{i < step ? <CheckCircle2 size={16} /> : i + 1}</span>
          {title}
        </li>
      ))}
    </ol>
  )
}
function OrderState({ row, config }) {
  const k = ['disputed', 'refunded', 'rework'].includes(row.status)
    ? 'revise'
    : row.status === 'settled'
      ? 'approved'
      : 'pending'
  return <Pill value={k} label={config.states[row.status]} />
}

function Book({ row, production }) {
  const amount = row.balances.held
  return (
    <Card className="bookCard" title="订单台账" tag={<ReceiptText size={19} />}>
      <div className="balance">
        <div>
          <small>订单金额</small>
          <b>{money(row.total)}</b>
        </div>
        <div>
          <small>待结算</small>
          <b>{money(amount)}</b>
        </div>
      </div>
      <div className="entries">
        {row.ledger.map((e) => (
          <div key={e.seq}>
            <div>
              <b>
                {production.accounts[e.source]} → {production.accounts[e.target]}
              </b>
              <small>
                {time(e.recorded)} · 第 {e.seq} 条
              </small>
            </div>
            <b>{money(e.cents)}</b>
          </div>
        ))}
      </div>
      <Shares items={row.frozen.agreed.shares} production={production} />
      <small>仅模拟余额划分。以分计价，余数按小数部分从大到小分配。</small>
    </Card>
  )
}
function Collection({ row }) {
  const [n, choose] = useState(row.numbers[0]?.serial)
  const { value: card, error } = useData(n ? 'collections/' + row.edition + '/' + n : null, row.rev)
  if (!row.numbers.length) return null
  return (
    <Card title="联名收藏档案">
      <div className="row wrap">
        {row.numbers.map((obj) => (
          <Btn
            key={obj.serial}
            tone={obj.serial === n ? 'solid' : 'paper'}
            onClick={() => choose(obj.serial)}
          >
            № {String(obj.serial).padStart(3, '0')} / {row.frozen.capacity}
          </Btn>
        ))}
      </div>
      {card ? (
        <>
          <Pill
            value={card.voided ? 'revise' : 'good'}
            label={card.voided ? '编号已作废' : '已登记 · 仅供演练'}
          />
          <Definition
            items={[
              ['图样', card.design],
              ['制作工位', card.workshop],
              ['联名确认', card.confirmation],
              ['工艺单', card.ticket],
              ['档案指纹', card.archive],
            ]}
          />
        </>
      ) : (
        <Waiting error={error} />
      )}
    </Card>
  )
}

function Step({ app, row, action, production }) {
  const [label, who] = production.actions[action]
  const [note, setNote] = useState('')
  const [key] = useState(token)
  const [checks, setChecks] = useState([])
  const [tracking, setCode] = useState('')
  const [workcell, setShop] = useState(row.frozen.design.shop)
  const { submit, busy, error } = useAction(app.notify)
  const inspection = action === 'pass' || action === 'fail'
  const list = row.frozen.agreed.inspection
  const disabled =
    busy ||
    note.trim().length < 3 ||
    (action === 'ship' && !/^SIM-[A-Z]{4,12}$/.test(tracking)) ||
    (action === 'pass' && checks.length !== list.length) ||
    (action === 'fail' && checks.length === list.length)
  const move = () =>
    submit(async () => {
      const extra = inspection
        ? { passed: checks }
        : action === 'assign'
          ? { workcell }
          : action === 'ship'
            ? { tracking }
            : {}
      await request('orders/' + row.id + '/events', {
        method: 'POST',
        role: app.role,
        body: { action, note, token: key, revision: row.rev, ...extra },
      })
      app.refresh()
    }, label + '已记录')
  return (
    <>
      <p className="quiet">
        由{app.catalog.people[who]}处理 · 订单版本 {row.rev}
      </p>
      <Role app={app} roles={[who]}>
        {inspection && (
          <div className="field">
            <span>逐项勾选合格项目，保留未通过项</span>
            <Ticks options={Object.fromEntries(list)} value={checks} change={setChecks} />
          </div>
        )}
        {action === 'ship' && (
          <Field name="模拟运单号" hint="仅接受 SIM- 加 4 到 12 个大写字母">
            <input
              aria-label="模拟运单号"
              placeholder="如 SIM-ISLE"
              maxLength={16}
              value={tracking}
              onChange={(e) => setCode(e.target.value.toUpperCase())}
            />
          </Field>
        )}
        {action === 'assign' && (
          <Field name="派往工位" hint="只可派到确认稿对应的工位">
            <Select
              value={workcell}
              onChange={setShop}
              options={app.catalog.workshops
                .filter((w) => w.id === row.frozen.design.shop)
                .map((w) => [w.id, w.id + ' · ' + w.name])}
            />
          </Field>
        )}
        <Field name="本次处理说明">
          <textarea
            aria-label="本次处理说明"
            maxLength={128}
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder={
              action === 'dispute'
                ? '说明质量问题或延期情况，给出退款理由'
                : action === 'fail'
                  ? '说明缺陷位置和返工要求'
                  : '写下本次核对结果或处理依据'
            }
          />
        </Field>
        <Btn disabled={disabled} onClick={move} icon={ArrowRight}>
          {label}
        </Btn>
      </Role>
      <Notice>{error}</Notice>
    </>
  )
}
function Decision({ row, production, app }) {
  const [action, pick] = useState(row.available[0])
  if (!row.available.length) return null
  return (
    <Card title="下一步" tag={<Clock3 size={18} />}>
      {row.status === 'gathering' && (
        <div className="stack">
          <p>尚未达到预售门槛，成团前不会开工。</p>
          <Btn
            tone="soft"
            onClick={() => app.go('production', { flow: 'browse', edition: row.edition })}
          >
            查看成团进度
          </Btn>
        </div>
      )}
      {row.status === 'disputed' && <Notice>争议已冻结进度 · {row.problem}</Notice>}
      {row.status === 'rework' && <Notice>请先修复问题，再重新提交品控。</Notice>}
      <div className="picks">
        {row.available.map((k) => (
          <button key={k} aria-pressed={k === action} onClick={() => pick(k)}>
            {production.actions[k][0]}
          </button>
        ))}
      </div>
      <Step key={action} row={row} app={app} production={production} action={action} />
    </Card>
  )
}
function Ticket({ row, app }) {
  const d = row.frozen.design
  const terms = row.frozen.agreed
  const t = row.ticket
  return (
    <Card title={t ? '工艺单 ' + t.id : '确认稿与质量要求'} tag={<FileCheck2 size={19} />}>
      <Definition
        items={[
          ['委托工位', terms.workshop.name + ' · ' + d.shop + ' v' + d.revision],
          ['派单状态', row.assigned_to ? '已派往 ' + row.assigned_to : '尚未派发'],
          ['加工顺序', terms.steps.join(' → ')],
          ['图样指纹', d.style.stamp],
          ['约定最迟日', row.due],
          ['快照校验', row.snapshot],
          ...(row.tracking ? [['模拟运单', row.tracking]] : []),
        ]}
      />
      <Specs app={app} row={d} />
      <p className="quiet">{terms.quality}</p>
      <details className="more">
        <summary>查看工艺、许可与争议约定</summary>
        <p>授权来源 · {row.frozen.license.origin}</p>
        <p>{terms.qc}</p>
        <p>{terms.refund}</p>
      </details>
      {row.checks.map((c, i) => (
        <div className={'inspected ' + (c.failed.length ? 'bad' : 'ok')} key={i}>
          <b>
            第 {i + 1} 轮 · {c.failed.length ? '需返工' : '合格'}
          </b>
          <p>{c.note}</p>
          {c.failed.length > 0 && (
            <small>
              未通过　{c.failed.map((k) => Object.fromEntries(terms.inspection)[k]).join('、')}
            </small>
          )}
        </div>
      ))}
    </Card>
  )
}
function OrderDetails({ app, production, row }) {
  return (
    <div className="stack">
      <Card>
        <div className="lineup">
          <Art visual={row.image} alt={row.frozen.title} />
          <div>
            <h2>{row.frozen.title}</h2>
            <p>
              {offerModes[row.frozen.mode]} · {row.quantity} 件 · {money(row.total)}
            </p>
            <small>
              {row.id} · {row.placed.slice(0, 10)}
            </small>
          </div>
          <aside className="slipLink">
            <OrderState row={row} config={production} />
            <TicketSheet key={row.id} row={row} app={app} production={production} />
          </aside>
        </div>
        <Progress status={row.status} />
        {row.late && <Notice>已超过约定交付日，可按约定协商或发起争议。</Notice>}
      </Card>
      <div className="orderColumns">
        <div className="stack">
          <Ticket app={app} row={row} />
          <Collection row={row} />
        </div>
        <div className="stack stepSide">
          <Decision app={app} row={row} production={production} key={row.rev} />
          <Book row={row} production={production} />
        </div>
      </div>
      <Card
        title="订单时间线"
        className="orderHistory"
        tag={<span className="quiet">共 {row.history.length} 项</span>}
      >
        <History rows={row.history} />
      </Card>
    </div>
  )
}
function Orders({ app, production }) {
  const { value: items, error } = useData('orders', app.seq)
  const uid = app.focus.order || items?.[0]?.id
  const { value: row, error: err } = useData(uid ? 'orders/' + uid : null, app.seq)
  if (!items) return <Waiting error={error} />
  if (!items.length)
    return (
      <Blank
        title="暂无制造订单"
        action={<Btn onClick={() => app.go('production', { flow: 'browse' })}>查看款式</Btn>}
      >
        下单后，可在这里查看派单、质检、发货和分账记录。
      </Blank>
    )
  return (
    <div className="split orderSplit">
      <Card title="最近订单">
        <div className="options">
          {items.map((r) => (
            <button
              key={r.id}
              aria-pressed={r.id === uid}
              onClick={() => app.select({ ...app.focus, order: r.id })}
            >
              <b>{r.title}</b>
              <small>{r.id}</small>
              <div className="row apart">
                <span>{money(r.total)}</span>
                <OrderState row={r} config={production} />
              </div>
            </button>
          ))}
        </div>
      </Card>
      {row ? (
        <OrderDetails row={row} key={row.id} app={app} production={production} />
      ) : (
        <Waiting error={err} />
      )}
    </div>
  )
}
export function Production({ app }) {
  const { value: production, error } = useData('production', app.seq)
  const tab = app.focus.flow || 'browse'
  const view = { browse: Browse, new: NewEdition, orders: Orders }
  const Current = view[tab]
  return (
    <>
      <IndexTitle
        title="制造与订单"
        actions={
          <Btn tone="paper" icon={FilePlus2} onClick={() => app.go('production', { flow: 'new' })}>
            发起共创
          </Btn>
        }
      >
        本地模拟交易，不会扣款、拨款或通知真实工厂。
      </IndexTitle>
      <AreaTabs
        value={tab}
        options={{ browse: '款式与预售', new: '发起款式', orders: '制造跟进' }}
        select={(flow) => app.go('production', { flow })}
      />
      {production ? <Current production={production} app={app} /> : <Waiting error={error} />}
    </>
  )
}
