import React, { useState, useEffect } from 'react'
import {
  BookOpenCheck,
  ArrowUpRight,
  Download,
  RefreshCw,
  MessagesSquare,
  CircleCheck,
  Files,
  Send,
  ChartNoAxesCombined,
  ClipboardList,
} from 'lucide-react'
import {
  useData,
  useAction,
  Btn,
  Card,
  Blank,
  Role,
  Field,
  Select,
  IndexTitle,
  AreaTabs,
  Definition,
  Notice,
  Pill,
  History,
  Waiting,
  token,
  request,
} from './ui'

const TABS = { knowledge: '知识助手', studio: '独立站', queue: '询盘跟进', metrics: '经营看板' }
const cleanTime = (t) => (t ? t.slice(5, 16).replace('T', ' ') : '已归档')
const base = (p) => 'desks/' + p.key
const ticket = (p) => base(p) + '/inquiries'
const salesRoles = ['sales', 'manager']
const siteLink = (p, lang) => '/show/' + p.key + '/' + lang + '/'

function SwitchDesk({ p, cfg, change, lang }) {
  return (
    <div className="verticals" role="group" aria-label="行业档案">
      {cfg.profiles.map((item) => (
        <button
          type="button"
          key={item.key}
          aria-pressed={p.key === item.key}
          onClick={() => change(item.key)}
        >
          <img alt="" src={'/show/' + item.key + '/poster.svg'} />
          <span>
            {item.sector}
            <small>{item.sku}</small>
          </span>
        </button>
      ))}
    </div>
  )
}

function Proof({ advice }) {
  if (!advice) return null
  return (
    <div className="sourceBox">
      <div className="row wrap apart">
        <Pill
          value={advice.route === 'manual' ? 'revise' : 'pending'}
          label={advice.route === 'manual' ? '需转交核实' : '待业务复核'}
        />
        <small>
          {advice.sku} · {advice.lang.toUpperCase()}
        </small>
      </div>
      <p lang={advice.lang}>{advice.draft}</p>
      {advice.reason && <p className="why">{advice.reason}</p>}
      {advice.evidence.map(({ document: d, matches }) => (
        <div key={d.id} className="evidence">
          <b>
            <BookOpenCheck size={16} /> {d.title}
          </b>
          <small>
            {d.id} · v{d.version} · {d.fingerprint}
          </small>
          <span>匹配词 · {matches.join('、')}</span>
        </div>
      ))}
    </div>
  )
}

function Knowledge({ app, p, cfg, lang, setLang }) {
  const [text, edit] = useState('')
  const [answer, show] = useState(null)
  const { busy, error, submit } = useAction(app.notify)
  const { value: notes, error: problem } = useData(base(p) + '/notes?lang=' + lang, app.seq)
  const [selected, choose] = useState('craft')
  const prompts = {
    zh: ['这款的用料和尺寸？', '打样需要哪些资料？', '最低起订量与包装方式？', '能给最终报价吗？'],
    en: [
      'What materials and dimensions?',
      'How long is sampling?',
      'Minimum quantity and packaging?',
      'Can I get a price?',
    ],
    ja: ['寸法と素材は？', '試作は何日ですか？', '最小ロットと包装は？', '価格の保証は可能ですか？'],
  }
  async function run(question) {
    edit(question)
    show(null)
    await submit(async () => {
      const result = await request(base(p) + '/answer', {
        method: 'POST',
        body: { text: question, lang },
      })
      show(result)
      if (result.evidence.length) choose(result.evidence[0].document.topic)
    })
  }
  const current = notes?.find((n) => n.topic === selected)
  return (
    <div className="deskGrid">
      <div className="cardWrap">
        <Card className="productCard">
          <img src={'/show/' + p.key + '/poster.svg'} alt={p.product[lang]} />
          <div>
            <small>
              {p.sku} · {p.owner}
            </small>
            <h2>{p.product[lang]}</h2>
            <p>{p.scene[lang]}</p>
          </div>
        </Card>
        <Card
          title="产品知识库"
          tag={
            <span className="step">
              {p.sku} · v{p.version}
            </span>
          }
        >
          {notes ? (
            <>
              <div className="picks">
                {notes.map((x) => (
                  <button
                    key={x.topic}
                    aria-pressed={selected === x.topic}
                    onClick={() => choose(x.topic)}
                  >
                    {x.title}
                  </button>
                ))}
              </div>
              {current && (
                <div className="noteCard">
                  <p lang={lang}>{current.content}</p>
                  <small>
                    {current.id} · {current.fingerprint}
                  </small>
                </div>
              )}
            </>
          ) : (
            <Waiting error={problem} />
          )}
        </Card>
      </div>
      <Card title="准备询盘答复" tag={<MessagesSquare size={20} />}>
        <Field name="答复语言">
          <Select name="答复语言" value={lang} options={cfg.languages} onChange={setLang} />
        </Field>
        <Field name="客户问题">
          <textarea
            aria-label="客户问题"
            placeholder={prompts[lang][1]}
            rows={3}
            value={text}
            disabled={busy}
            maxLength={180}
            onChange={(e) => {
              edit(e.target.value)
              show(null)
            }}
          />
        </Field>
        <div className="quickQs">
          {prompts[lang].map((x) => (
            <button disabled={busy} key={x} onClick={() => run(x)}>
              {x}
            </button>
          ))}
        </div>
        <Btn icon={Send} onClick={() => run(text)} disabled={busy || text.trim().length < 2}>
          生成答复草稿
        </Btn>
        <Notice>{error}</Notice>
        <Proof advice={answer} />
        <p className="quiet">
          仅使用本行业已配置的样本知识。价格、合同、诊疗与缺资料的问题转交复核。草稿不会自动发送。
        </p>
      </Card>
    </div>
  )
}

function Studios({ app, p, cfg, lang, setLang, mode }) {
  const { value, error } = useData(base(p) + '/site', app.seq)
  const [via, source] = useState('show')
  if (!value) return <Waiting error={error} />
  const meta = value.languages[lang]
  const href = meta.path + '?via=' + via
  return (
    <div className="deskGrid">
      <Card className="landingCard">
        <a href={href} target="_blank" rel="noreferrer">
          <img src={value.image} alt={p.product[lang]} />
          <div className="row apart">
            <small>
              {p.sku} · {cfg.languages[lang]}
            </small>
            <ArrowUpRight />
          </div>
          <h2>{p.product[lang]}</h2>
        </a>
        <p>{meta.description}</p>
        <div className="row wrap">
          <a href={href} className="btn solid" target="_blank" rel="noreferrer">
            打开独立站 <ArrowUpRight size={18} />
          </a>
          <a className="btn paper" download href={value.archive}>
            <Download size={18} />
            下载三语目录
          </a>
        </div>
      </Card>
      <div className="cardWrap">
        <Card title="页面生成" tag={<span className="step">版本 {value.version.slice(0, 8)}</span>}>
          <div className="fieldGrid">
            <Field name="站点语言">
              <Select name="站点语言" options={cfg.languages} value={lang} onChange={setLang} />
            </Field>
            <Field name="询盘来源">
              <Select name="询盘来源" options={cfg.channels} value={via} onChange={source} />
            </Field>
          </div>
          <Definition
            items={[
              ['页面标题', meta.title],
              ['语种代码', meta.htmlLang],
              ['规范地址', meta.canonical],
              ['结构化商品', meta.structured.sku],
              ['抓取策略', meta.indexing],
            ]}
          />
          <details className="more">
            <summary>语言映射与结构化数据</summary>
            <pre>{JSON.stringify({ hreflang: meta.alternates, product: meta.structured }, null, 2)}</pre>
          </details>
          <p className="quiet">
            现场预览只写本机。下载包包含三种语言的静态页面、产品图、站点地图和元数据。保留域名与禁止索引设置仅供演练。
          </p>
        </Card>
        <Card title="体验获客流程" tag={<ClipboardList size={18} />}>
          <ol className="flowSteps">
            <li>选择来源，打开本地独立站，填写一条虚构询盘。</li>
            <li>提交后记下回执编号，回到这里切换到业务专员。</li>
            <li>在询盘列表核对编号、渠道和跟进期限，审核答复。</li>
          </ol>
          <Btn tone="soft" onClick={() => mode('queue')} go>
            查看询盘
          </Btn>
        </Card>
      </div>
    </div>
  )
}

function Closing({ row, app, p, op }) {
  const [reply, replace] = useState(row.advice.draft || '')
  const [memo, write] = useState('')
  const [days, schedule] = useState(3)
  const [ok, ack] = useState(false)
  const [id] = useState(token)
  const { busy, error, submit } = useAction(app.notify)
  const needsDay = ['follow', 'sample'].includes(op)
  const disabled =
    !ok ||
    busy ||
    memo.trim().length < 3 ||
    (op === 'approve' && reply.trim().length < 2) ||
    (needsDay && (!Number.isInteger(+days) || +days < 1 || +days > 60))
  const send = () =>
    submit(async () => {
      await request(ticket(p) + '/' + row.id + '/actions', {
        method: 'POST',
        role: app.role,
        body: {
          token: id,
          step: op,
          revision: row.rev,
          memo,
          checked: ok,
          ...(needsDay ? { days: +days } : {}),
          ...(op === 'approve' ? { reply } : {}),
        },
      })
      if (op === 'erase') app.select((v) => ({ ...v, inquiry: null }))
      app.refresh()
    }, '处理已记入本地台账')
  return (
    <div className="doReview">
      {op === 'approve' && (
        <Field name="审核后的答复">
          <textarea
            aria-label="审核后的答复"
            readOnly={row.priority === 'manual'}
            value={reply}
            rows={5}
            maxLength={650}
            onChange={(e) => replace(e.target.value)}
          />
        </Field>
      )}
      {needsDay && (
        <Field name="下次跟进间隔（天）">
          <input
            type="number"
            min={1}
            max={60}
            value={days}
            onChange={(e) => schedule(e.target.value)}
          />
        </Field>
      )}
      <Field name="本次跟进记录">
        <textarea
          rows={2}
          aria-label="本次跟进记录"
          value={memo}
          placeholder="只记录虚构的业务动作"
          maxLength={132}
          onChange={(e) => write(e.target.value)}
        />
      </Field>
      {op === 'erase' && (
        <Notice>将清空问题、草稿、确认稿与跟进文字，保留编号和状态变更。此项操作不可恢复。</Notice>
      )}
      <label className="check">
        <input type="checkbox" checked={ok} onChange={(e) => ack(e.target.checked)} />
        {op === 'erase' ? '确认撤回并清空文字' : '已复核样本资料，操作仅作本机演练'}
      </label>
      <Btn disabled={disabled} onClick={send} icon={CircleCheck}>
        确认{row.actions[op]}
      </Btn>
      <Notice>{error}</Notice>
    </div>
  )
}

function Case({ row, app, p, cfg }) {
  const [op, choose] = useState(Object.keys(row.actions).find((k) => k !== 'erase'))
  const limit = row.due ? cleanTime(row.due) : '已归档'
  return (
    <div className="contactGrid" data-rev={row.rev} data-id={row.id}>
      <div className="cardWrap">
        <Card
          title={row.id}
          tag={
            <Pill
              label={row.label}
              value={row.stage === 'won' ? 'approved' : row.past_due ? 'revise' : 'pending'}
            />
          }
        >
          <p className="quoteLine">{row.prompt}</p>
          <Definition
            items={[
              ['产品与数量', row.sku + ' × ' + row.quantity],
              ['意向', cfg.services[row.service].zh],
              ['来源', cfg.channels[row.channel] + ' · ' + cfg.markets[row.market]],
              ['语言', cfg.languages[row.lang]],
              ['分配', row.team + ' · ' + cfg.routing.priorities[row.priority]],
              ['下次处理', limit + (row.past_due ? ' · 已过期' : '')],
              ['记录时间', cleanTime(row.opened)],
            ]}
          />
          {row.reply ? (
            <div className="sourceBox">
              <b>已核对的答复</b>
              <p>{row.reply}</p>
            </div>
          ) : (
            <Proof advice={row.advice} />
          )}
        </Card>
        <Card title="进度与备注">
          <History
            rows={row.history.map((h) => ({
              ...h,
              data: { note: row.touches.find((t) => t.step === h.event)?.note },
            }))}
          />
        </Card>
      </div>
      <Card title="记录处理" tag={<Files size={17} />}>
        <p className="quiet">登记动作仅更新演练档案，不会向外部发送消息或形成真实交易。</p>
        <Role app={app} roles={['sales']}>
          <div className="picks">
            {Object.entries(row.actions).map(([k, t]) => (
              <button type="button" key={k} onClick={() => choose(k)} aria-pressed={op === k}>
                {t}
              </button>
            ))}
          </div>
          {op ? (
            <Closing key={op} {...{ op, row, app, p }} />
          ) : (
            <p className="quiet">此条询盘已归档。如收到撤回请求，请先核对编号，再选择清空操作。</p>
          )}
        </Role>
      </Card>
    </div>
  )
}

function Queue({ app, p, cfg, mode }) {
  const { value: items, error } = useData(ticket(p), app.seq, app.role)
  const uid = items?.find((x) => x.id === app.focus.inquiry)?.id || items?.[0]?.id
  const { value: row, error: problem } = useData(uid ? ticket(p) + '/' + uid : null, app.seq, app.role)
  if (!items) return <Waiting error={error} />
  if (!items.length)
    return (
      <Blank
        title="这个行业暂无询盘"
        action={
          <Btn onClick={() => mode('studio')} go>
            打开站点预览
          </Btn>
        }
      >
        可在任一语种的本地站点提交一条虚构询盘进行分派。
      </Blank>
    )
  return (
    <div className="deskInbox">
      <Card title="询盘列表" tag={<span className="step">{items.length} 项</span>}>
        <div className="options">
          {items.map((r) => (
            <button
              type="button"
              key={r.id}
              aria-pressed={r.id === uid}
              onClick={() => app.select((v) => ({ ...v, inquiry: r.id }))}
            >
              <div className="row apart">
                <b>{cfg.services[r.service].zh}</b>
                <Pill
                  value={r.past_due ? 'revise' : r.stage === 'won' ? 'approved' : 'pending'}
                  label={r.label}
                />
              </div>
              <small>{r.id}</small>
              <small>
                {cfg.languages[r.lang]} · {r.quantity} 件 · {cleanTime(r.due)}
              </small>
            </button>
          ))}
        </div>
      </Card>
      {row && row.consent ? (
        <Case key={row.id + row.rev} {...{ row, app, p, cfg }} />
      ) : (
        <Waiting error={problem} />
      )}
    </div>
  )
}

function Bars({ title, items, total }) {
  return (
    <Card title={title}>
      <div className="chartBars">
        {items.map(([t, n]) => (
          <div className="chartLine" key={t}>
            <span>{t}</span>
            <progress max={total || 1} value={n} aria-label={t} />
            <b>{n}</b>
          </div>
        ))}
      </div>
    </Card>
  )
}
function Stats({ app, p, cfg }) {
  const { value: v, error } = useData(base(p) + '/metrics', app.seq, app.role)
  if (!v) return <Waiting error={error} />
  function counts(obj, dic) {
    return Object.entries(obj).map(([key, n]) => [dic[key], n])
  }
  const totals = [
    ['有效询盘', v.total],
    ['在办', v.in_flight],
    ['超期', v.overdue],
    ['已跟进过', v.contacted],
    ['模拟成交', v.won],
    ['模拟成交率', v.rate === null ? '—' : v.rate + '%'],
  ]
  return (
    <div className="cardWrap">
      <div className="salesScore" data-volume={v.total}>
        {totals.map(([k, n]) => (
          <div key={k}>
            <small>{k}</small>
            <b>{n}</b>
          </div>
        ))}
      </div>
      <div className="deskGrid">
        <div className="cardWrap">
          <Bars
            title="当前处理阶段"
            items={Object.values(v.stage).map((x) => [x.name, x.count])}
            total={v.total}
          />
          <Bars title="询盘来源" items={counts(v.channel, cfg.channels)} total={v.total} />
        </div>
        <div className="cardWrap">
          <Bars title="跟进分流" items={counts(v.category, cfg.routing.priorities)} total={v.total} />
          <Bars title="咨询语言" items={counts(v.language, cfg.languages)} total={v.total} />
          <Card title="统计口径" tag={<ChartNoAxesCombined size={20} />}>
            <p>
              当前行业全部有效演练询盘，含归档，已撤回除外。成交率按模拟成交数除以有效询盘数计算。超期统计未在计划时间内处理的在办记录。切换行业可分别查看。
            </p>
            <p>
              已核稿 {v.reviewed} 条。首次登记跟进平均用时{' '}
              {v.avg_reply_hours === null ? '暂无样本' : v.avg_reply_hours + ' 小时'}。
            </p>
          </Card>
        </div>
      </div>
    </div>
  )
}

export function Desk({ app }) {
  const { value: cfg, error } = useData('desks', app.seq)
  const [lang, setLang] = useState('zh')
  const tab = app.focus.view || 'knowledge'
  const mode = (view) => app.go('desk', { view, inquiry: null })
  useEffect(() => {
    if (tab !== 'queue' && tab !== 'metrics') return
    const update = () => app.refresh()
    window.addEventListener('focus', update)
    return () => window.removeEventListener('focus', update)
  }, [tab, app.refresh])
  if (!cfg) return <Waiting error={error} />
  const p = cfg.profiles.find((x) => x.key === app.focus.industry) || cfg.profiles[0]
  const change = (industry) => app.select((v) => ({ ...v, industry, inquiry: null }))
  const props = { app, cfg, p, mode, lang, setLang }
  const Current = { knowledge: Knowledge, studio: Studios, queue: Queue, metrics: Stats }[tab]
  return (
    <>
      <IndexTitle
        kicker="ISLE  /  TRADE DESK"
        title="企业服务"
        actions={
          <Btn icon={RefreshCw} tone="paper" onClick={app.refresh}>
            刷新记录
          </Btn>
        }
      >
        按行业选择资料与业务规则。全程使用虚构产品与本地演练询盘。
      </IndexTitle>
      <SwitchDesk {...props} change={change} />
      <AreaTabs value={tab} options={TABS} select={mode} />
      {['queue', 'metrics'].includes(tab) ? (
        <Role app={app} roles={salesRoles}>
          <Current key={p.key + tab} {...props} />
        </Role>
      ) : (
        <Current key={p.key + tab + (tab === 'knowledge' ? lang : '')} {...props} />
      )}
    </>
  )
}
