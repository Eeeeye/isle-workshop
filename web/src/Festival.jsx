import React, { useState } from 'react'
import { ArrowRight, Download } from 'lucide-react'
import { initial } from './Bench'
import {
  AreaTabs,
  Art,
  Btn,
  Card,
  Definition,
  Field,
  History,
  Notice,
  Role,
  Select,
  Ticks,
  Waiting,
  request,
  useAction,
  useData,
} from './ui'

const sections = { jury: '匿名评审', trial: '试制与联名', programme: '赛程与传播' }
const states = {
  testing: '待验样',
  rework: '退修中',
  passed: '待终评',
  winner: '终评入选',
  closed: '本轮结束',
}
const checklist = (items) => Object.fromEntries(items.map((v, i) => [i, v]))

function Print() {
  return (
    <svg
      viewBox="0 0 560 204"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
      className="tideMark"
    >
      <circle cx="298" cy="99" r="81" fill="#f4c686" />
      <path
        d="M-10 107 Q65 58 148 117 Q181 141 220 120 C319 65 384 77 449 115 Q533 150 586 98 L604 224 H-10Z"
        fill="#9a321f"
      />
      <g fill="none" strokeWidth="1.35" stroke="#f9dcad">
        {Array.from({ length: 17 }, (_, i) => (
          <path
            key={i}
            transform={'translate(0 ' + i * 7.2 + ')'}
            d="M-10 107 Q65 58 148 117 Q181 141 220 120 C319 65 384 77 449 115 Q533 150 586 98"
          />
        ))}
      </g>
      <path
        d="M120 65q12 -4 19 2 9 -9 22 -5 -13 -1 -22 10 -9 -8 -19 -7M160 43q10 -3 14 1 9 -7 17 -5 -10 1 -17 9 -5 -4 -14 -5"
        fill="#f9dcad"
      />
    </svg>
  )
}
function Agenda({ guide, rules }) {
  return (
    <div className="seasonPlan">
      <section>
        <div className="callKit">
          <div>
            <h2>双语赛事包</h2>
            <p>中英简章、交件页、匿名评分、打样与授权表、传播文稿等 11 份演练资料。</p>
          </div>
          <a className="btn paper" href="/api/festival/materials.zip" download>
            <Download size={17} aria-hidden="true" />
            下载赛事包
          </a>
        </div>
        <h2>从征稿到展出</h2>
        {guide.agenda.map(([time, action, desc]) => (
          <div key={action} className="agendaRow">
            <span>{time}</span>
            <div>
              <h3>{action}</h3>
              <p>{desc}</p>
            </div>
          </div>
        ))}
      </section>
      <section>
        <h2>赛道与交件</h2>
        <div className="briefTracks">
          <div>
            <h3>{rules.tracks.pendant}</h3>
            <p>随身吊饰。附正背面、挂接和镶口剖面，检查线距及最薄处。</p>
          </div>
          <div>
            <h3>{rules.tracks.case}</h3>
            <p>硬木香盒。附开合图、榫接剖面、木纹方向与表面处理要求。</p>
          </div>
        </div>
        <h2>传播矩阵</h2>
        <div className="editionNotes">
          {guide.channels.map(([when, how, check, metric]) => (
            <article key={when}>
              <h3>{when}</h3>
              <div>
                <b>{how}</b>
                <p>核对　{check}</p>
                <p>复盘　{metric}</p>
              </div>
            </article>
          ))}
        </div>
        <p className="quiet">仅供模拟。无权展示的作品不得投放。撤回后按发布清单逐处处理并留档。</p>
      </section>
    </div>
  )
}

function Gallery({ data, entry, pick, show }) {
  const { rules, entries } = data
  return (
    <div className="juryGrid">
      <section className="entryRoster">
        <div className="heatLine">
          <h2>入围评议</h2>
          <span>两条赛道　/　{entries.length} 份演练稿</span>
        </div>
        {entries.map((r) => (
          <button
            type="button"
            key={r.entry}
            aria-pressed={entry.entry === r.entry}
            onClick={() => pick(r.entry)}
            aria-label={'审看 ' + r.entry + ' ' + r.title}
          >
            <Art visual={r.drawing} alt="" />
            <div>
              <small>
                {r.entry}　{rules.tracks[r.track]}
              </small>
              <h3>{r.title}</h3>
            </div>
            <div className="ruling">
              <b>{r.points?.toFixed(2) ?? '—'}</b>
              <span>{states[r.trial?.state] || r.next_step}</span>
            </div>
          </button>
        ))}
      </section>
      <section className="scorePanel">
        <div className="scoreHeading">
          <div>
            <small>
              {entry.entry}　/　{rules.tracks[entry.track]}
            </small>
            <h2>{entry.title}</h2>
            <p>{entry.caption}</p>
          </div>
          <Art visual={entry.drawing} alt={entry.title + '纹样'} />
        </div>
        <div className="judgeCount">
          <span>
            有效评委 {entry.valid} 人　回避 {entry.recused} 人
          </span>
          <span>分数线 {rules.threshold}</span>
        </div>
        {entry.hold.length > 0 ? (
          <div className="stopList">
            <b>暂缓 · 尚需完成</b>
            {entry.hold.map((t) => (
              <p key={t}>{t}</p>
            ))}
          </div>
        ) : (
          <div className="marks">
            {Object.entries(rules.weights).map(([k, w]) => (
              <div key={k}>
                <span>{rules.criteria[k]}</span>
                <small>{w}%</small>
                <meter min={0} max={100} value={entry.median[k]} aria-label={rules.criteria[k]} />
                <b>{entry.median[k]}</b>
              </div>
            ))}
          </div>
        )}
        <div className="juryButtons">
          <div>
            <b>{entry.next_step}</b>
            <span>{entry.points === null ? '暂不计分' : entry.points.toFixed(2) + ' 分'}</span>
          </div>
          {entry.next_step === '试样候选' && (
            <Btn icon={ArrowRight} onClick={show}>
              查看试制
            </Btn>
          )}
        </div>
        <p className="quiet">
          每项取中位数再加权。每赛道一个试样席位。同分按工艺、独立表达依次比较，仍同分须复议。评审结果不授予销售许可。
        </p>
      </section>
    </div>
  )
}

function TrialForm({ app, data, entry }) {
  const t = entry.trial,
    first = !t,
    testing = ['testing', 'rework'].includes(t?.state)
  const [note, write] = useState(''),
    [checks, tick] = useState([]),
    [batch, mark] = useState('')
  const [permit, allow] = useState(false),
    [uid, choose] = useState('')
  const { busy, submit } = useAction(app.notify)
  const role = first ? 'manager' : testing ? 'qc' : 'publisher'
  const ds = entry.designs,
    design = ds.find((d) => d.id === uid) || ds[0]
  const proposed = testing ? data.guide.checks : data.guide.decision
  const full = checks.length === proposed.length
  const ready =
    note.trim().length >= 5 &&
    !busy &&
    (first ? permit && design : !testing || /^P-[A-Z0-9]{2,10}$/.test(batch))
  const send = (step) =>
    submit(
      async () => {
        const result = await request(
          'festival/' + entry.entry + '/trials' + (t ? '/' + t.id : ''),
          {
            method: 'POST',
            role: app.role,
            body: {
              stamp: data.stamp,
              note,
              ...(first
                ? { permission: permit, design: design.id }
                : {
                    step,
                    revision: t.revision,
                    checks: checks.map(Number),
                    ...(testing ? { batch } : {}),
                  }),
            },
          },
        )
        app.refresh()
        return result
      },
      first ? '已登记试样去向' : '已保存本轮结论',
    )
  if (t?.outdated || (t && t.stamp !== data.stamp))
    return <Notice>工位或底表发生变更，请停止该稿流转并重新评估。</Notice>
  if (t?.state === 'closed') return <Notice>本轮未入选。已保留试制和评审记录。</Notice>
  if (t?.state === 'winner') {
    const grant = t.permit
    return (
      <Card title="获奖作品与许可">
        <p>
          终评已入选。作者可拒绝商业联名。展示与销售各自核对许可。联名需另核对应稿号、范围、期限、地域和数量，单款最多{' '}
          {t.cap} 件。
        </p>
        {t.edition ? (
          <>
            <Definition
              items={[
                ['款号', t.edition.id],
                ['编号已分配', t.edition.allocated + ' / ' + t.edition.capacity],
              ]}
            />
            <Btn onClick={() => app.go('production', { flow: 'browse', edition: t.edition.id })}>
              查看联名款
            </Btn>
          </>
        ) : grant?.state === 'valid' ? (
          <>
            <p>已审校凭证　{grant.id}。发起款式时将重新核实许可期限和地域。</p>
            <Btn onClick={() => app.go('production', { flow: 'new', selection: t.design })}>
              前往登记限量款
            </Btn>
          </>
        ) : grant ? (
          <>
            <p>
              {grant.id} ·{' '}
              {{ pending: '待审校', rejected: '许可未通过', revoked: '许可已撤回' }[grant.state]}
            </p>
            <Btn onClick={() => app.go('library', { library: 'manage', entry: grant.id })}>
              查看许可审校
            </Btn>
          </>
        ) : (
          <Btn onClick={() => app.go('library', { library: 'new', original: t.design })}>
            前往登记独立许可
          </Btn>
        )}
        <p className="quiet">演练编号只分配一次。退款保留作废记录，不恢复可用名额。</p>
      </Card>
    )
  }
  const spec = app.catalog.products[entry.track]
  function reproduce() {
    app.setRole('designer')
    const draft = initial(app.catalog, entry.track)
    app.setDraft({ ...draft, idea: entry.idea })
    app.go('studio', { entryCode: entry.entry })
  }
  return (
    <Card title={first ? '工艺复核与试制' : testing ? '样件质量记录' : '终评意见'}>
      {first ? (
        <>
          <p>
            带入工作台后可调整尺寸并送工艺师复核。复核通过后回到「共创赛事」，在这里核对并选用原稿。变更纹样会改变指纹。
          </p>
          <Btn tone="paper" onClick={reproduce}>
            带入工作台
          </Btn>
          {design ? (
            <>
              <Field name="已复核图样">
                <Select
                  name="已复核图样"
                  value={design.id}
                  options={ds.map((x) => [x.id, x.id + '　' + x.shop + ' v' + x.revision])}
                  onChange={choose}
                />
              </Field>
              <p>
                {spec.specs.map((p) => p.label + ' ' + design.measures[p.key] + ' mm').join(' · ')}
              </p>
              <label className="check">
                <input type="checkbox" checked={permit} onChange={() => allow(!permit)} />
                已核对试制许可、费用与材料约定
              </label>
            </>
          ) : (
            <p className="quiet">还没有指纹一致、未登记过的本赛道设计师复核稿。</p>
          )}
        </>
      ) : (
        <>
          {testing && (
            <>
              <p>每件最多两轮。若第一轮退修，复检使用新批次，保留原记录。</p>
              <Field name="试制批号">
                <input
                  maxLength={12}
                  value={batch}
                  onChange={(e) => mark(e.target.value.toUpperCase())}
                  placeholder="如 P-A01"
                />
              </Field>
            </>
          )}
          <Ticks options={checklist(proposed)} value={checks} change={tick} />
        </>
      )}
      {(!first || design) && (
        <>
          <Field name={first ? '送样说明' : testing ? '实测摘要' : '终评说明'}>
            <textarea
              rows={3}
              value={note}
              maxLength={130}
              placeholder="限虚构演练资料，至少五个字"
              onChange={(e) => write(e.target.value)}
            />
          </Field>
          <Role app={app} roles={[role]}>
            <div className="row wrap">
              <Btn
                disabled={!ready || (!first && !full)}
                onClick={() => send(testing ? 'pass' : 'winner')}
              >
                {first ? '提交试制' : testing ? '确认验样通过' : '确认终评入选'}
              </Btn>
              {!first && (
                <Btn
                  disabled={!ready || (testing && full)}
                  tone="paper"
                  onClick={() => send(testing ? 'rework' : 'close')}
                >
                  {testing ? '记录试样退修' : '本轮不入选'}
                </Btn>
              )}
            </div>
          </Role>
        </>
      )}
    </Card>
  )
}
function Trials({ data, entry, app, pick }) {
  const pool = data.entries.filter((r) => r.next_step === '试样候选'),
    t = entry.trial
  if (!pool.length) return <Notice>本轮还没有可试制稿件。</Notice>
  return (
    <div className="trialPair">
      <div className="stack">
        <Card
          title="试样席位"
          tag={<span className="quiet">{t ? states[t.state] : '待工艺确认'}</span>}
        >
          <Select
            name="试样席位"
            value={entry.entry}
            options={pool.map((e) => [
              e.entry,
              e.entry + ' · ' + e.title + '　' + data.rules.tracks[e.track],
            ])}
            onChange={pick}
          />
          <div className="proofHeader">
            <Art visual={entry.drawing} alt={entry.title + '赛稿'} />
            <div>
              <h3>{entry.title}</h3>
              <p>{entry.caption}</p>
              <small>指纹　{entry.drawing_key}</small>
            </div>
          </div>
          <Definition
            items={[
              ['评议分数', entry.points?.toFixed(2)],
              ['图样要求', entry.prompt],
              ['试样记录', t?.id || '待登记'],
              ['复核稿号', t?.design || '待复核'],
            ]}
          />
        </Card>
        {t && (
          <Card title="试制记录">
            {t.samples.map((s) => (
              <div className="sourceRow" key={s.id}>
                <b>
                  {s.batch}　{s.passed ? '验样通过' : '退修'}
                </b>
                <p>{s.note}</p>
                <small>{s.criteria.join(' · ') || '无已核实检查项'}</small>
              </div>
            ))}
            <History rows={t.history} />
          </Card>
        )}
      </div>
      <TrialForm key={entry.entry + ':' + t?.revision} {...{ app, data, entry }} />
    </div>
  )
}

export function Festival({ app }) {
  const { value: data, error } = useData('festival', app.seq)
  const [panel, choose] = useState(app.focus.entryCode ? 'trial' : 'jury')
  if (!data) return <Waiting error={error} />
  const selected = data.entries.find((x) => x.entry === app.focus.entryCode)
  const entry =
    panel === 'trial' && selected?.next_step !== '试样候选'
      ? data.entries.find((x) => x.next_step === '试样候选') || data.entries[0]
      : selected || data.entries[0]
  const pick = (entryCode) => app.select({ ...app.focus, entryCode })
  const change = (t) => {
    if (t === 'trial' && entry.next_step !== '试样候选')
      pick(data.entries.find((x) => x.next_step === '试样候选')?.entry)
    choose(t)
  }
  return (
    <div className="season">
      <header className="seasonHead">
        <Print />
        <div>
          <p>全球青年设计师及独立工作室　/　共创演练</p>
          <h1>海岸共创季</h1>
          <p>{data.guide.brief}</p>
        </div>
      </header>
      <AreaTabs options={sections} value={panel} select={change} />
      {panel === 'jury' ? (
        <Gallery
          {...{ data, entry, pick }}
          show={() => {
            pick(entry.entry)
            change('trial')
          }}
        />
      ) : panel === 'programme' ? (
        <Agenda guide={data.guide} rules={data.rules} />
      ) : (
        <Trials {...{ app, data, entry, pick }} />
      )}
    </div>
  )
}
