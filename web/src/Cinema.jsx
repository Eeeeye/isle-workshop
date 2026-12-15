import React, { useRef, useState, useEffect } from 'react'
import {
  ArrowDownToLine,
  ArrowUpRight,
  ChevronRight,
  Play,
  Pause,
  RotateCcw,
  Check,
  ChevronLeft,
} from 'lucide-react'
import {
  AreaTabs,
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

const path = '/assets/tide/'
const serial = (i) => String(i + 1).padStart(2, '0')
const tc = (seconds) =>
  String(Math.floor(seconds / 60)).padStart(2, '0') +
  '∶' +
  String(Math.floor(seconds % 60)).padStart(2, '0')
const asOptions = (arr) => Object.fromEntries(arr.map((v, i) => [i, v]))

// Keep the strip in sync without scrolling the document when playback moves to another shot.
function FilmStrip({ book, current, seek }) {
  const track = useRef()
  useEffect(() => {
    const el = track.current,
      item = el.children[current]
    const left = item.offsetLeft
    if (left < el.scrollLeft || left + item.offsetWidth > el.scrollLeft + el.clientWidth)
      el.scrollLeft = left - (el.clientWidth - item.offsetWidth) * 0.5
  }, [current])
  return (
    <div className="cuts" role="group" aria-label="分镜时间轴" ref={track}>
      {book.shots.map((shot, i) => (
        <button
          type="button"
          key={shot.key}
          onClick={() => seek(i)}
          aria-pressed={current === i}
          aria-label={'跳至分镜 ' + serial(i) + ' ' + shot.title}
        >
          <img src={path + 'shots/' + shot.key + '.webp'} width="576" height="324" alt="" />
          <span>
            <b>{serial(i)}</b>
            {shot.title}
          </span>
        </button>
      ))}
    </div>
  )
}

function Player({ data, media, current, select, seek, broken, setBroken, stage }) {
  const { book } = data,
    [playing, toggle] = useState(false),
    [ended, finish] = useState(false)
  const [problem, explain] = useState('')
  const [progress, update] = useState(0)
  const elapsed = broken ? book.shots[current].frame / book.fps : progress
  const shot = book.shots[current]
  async function flip() {
    const el = media.current
    explain('')
    try {
      if (!el.paused) {
        el.pause()
        return
      }
      if (el.ended) el.currentTime = 0
      await el.play()
    } catch (e) {
      if (e.name !== 'AbortError') explain('此浏览器无法播放，可保存样片后用本机播放器查看。')
    }
  }
  function time() {
    const el = media.current
    if (!el) return
    const now = el.currentTime
    const frame = Math.min(book.fps * book.duration - 1, Math.floor(now * book.fps + 0.0001))
    const ix = book.shots.findIndex((s) => s.frame <= frame && frame < s.until)
    if (ix !== -1) select(ix)
    update(now)
  }
  return (
    <section ref={stage} className="screening" aria-label="样片放映">
      <div className="cinemagrid">
        <div className="moving">
          <video
            ref={media}
            preload="metadata"
            controls={!broken}
            playsInline
            poster={path + 'cover.webp'}
            onTimeUpdate={time}
            onSeeked={() => {
              finish(media.current?.ended ?? false)
              time()
            }}
            onPause={() => toggle(false)}
            onPlay={() => {
              finish(false)
              toggle(true)
              explain('')
            }}
            onEnded={() => {
              finish(true)
              toggle(false)
            }}
            onError={() => setBroken(true)}
            aria-label={book.series + ' · ' + book.title + '，含中英字幕'}
            src={path + 'inlet.mp4'}
          >
            <track
              kind="descriptions"
              srcLang="zh"
              label="中英对白和音效"
              src={path + 'accessible.vtt'}
            />
          </video>
          {broken && (
            <>
              <img
                className="stillFrame"
                src={path + 'shots/' + shot.key + '.webp'}
                alt={shot.title + ' · 分镜静帧'}
              />
              <div className="noMedia">正在浏览分镜静帧。本机暂时无法播放，可保存样片后查看。</div>
            </>
          )}
        </div>
        <div className="sleeve">
          <div className="featureHead">
            <p className="imprint">
              <span>屿造出品</span>
              <i />
              海上故事 &nbsp;·&nbsp; 第一集
            </p>
            <h1>{book.series}</h1>
            <div className="episode">
              <h2>{book.title}</h2>
              <span lang="en">{book.english}</span>
            </div>
            <p className="premise">{book.premise}</p>
          </div>
          <div className="filmButtons">
            {!broken && (
              <button className="flip" type="button" onClick={flip}>
                {ended ? (
                  <RotateCcw size={17} />
                ) : playing ? (
                  <Pause size={16} fill="currentColor" />
                ) : (
                  <Play size={16} fill="currentColor" />
                )}
                {ended ? '再看一次' : playing ? '暂停放映' : progress > 0 ? '继续播放' : '播放样片'}
              </button>
            )}
            <span className="movieTime">
              {tc(elapsed)}
              <i>/</i>
              {tc(book.duration)}
            </span>
          </div>
          {problem && <p className="filmError">{problem}</p>}
          <div className="downloads">
            <a href={path + 'inlet.mp4'} download="雾港来信-第三声.mp4">
              <ArrowDownToLine size={15} />
              保存样片
            </a>
            <a href={path + 'accessible.vtt'} download="雾港来信-双语字幕.vtt">
              字幕文件
            </a>
            <span>{book.label}</span>
          </div>
        </div>
      </div>
      <div className="spool">
        <div className="projectionNotes">
          <div className="cueLine">
            <span>分镜 {serial(current)}</span>
            <b>{shot.title}</b>
            <i>{shot.lens}</i>
          </div>
          <p>{shot.action}</p>
          <div className="jumpCuts">
            <button
              type="button"
              disabled={!current}
              aria-label="上一镜"
              onClick={() => seek(current - 1)}
            >
              <ChevronLeft size={17} />
            </button>
            <button
              type="button"
              disabled={current + 1 === book.shots.length}
              aria-label="下一镜"
              onClick={() => seek(current + 1)}
            >
              <ChevronRight size={17} />
            </button>
          </div>
        </div>
        <FilmStrip book={book} current={current} seek={seek} />
      </div>
    </section>
  )
}

function Script({ book, seek }) {
  return (
    <div className="scriptBook">
      {book.shots.map((shot, i) => {
        const lines = book.lines.filter((l) => l.frame >= shot.frame && l.frame < shot.until)
        return (
          <article key={shot.key}>
            <button type="button" onClick={() => seek(i, true)} title={'定位 ' + shot.title}>
              <img src={path + 'shots/' + shot.key + '.webp'} alt="" width="576" height="324" />
              <span>
                <Play size={13} fill="currentColor" />
                {serial(i)} &nbsp; {tc(shot.frame / book.fps)}
              </span>
            </button>
            <div>
              <h3>{shot.title}</h3>
              <small>{shot.lens}</small>
              <p>{shot.action}</p>
            </div>
            <div className="lineBook">
              {lines.map((line) => (
                <div key={line.frame}>
                  <b>{book.cast[line.who].name}</b>
                  <p>{line.zh}</p>
                  <p lang="en">{line.text}</p>
                </div>
              ))}
              <p className="cueText">声音　{shot.cue}</p>
            </div>
          </article>
        )
      })}
    </div>
  )
}

function ContactSheet({ book }) {
  const views = { front: '正面', profile: '侧面', back: '背面' }
  const [view, set] = useState('front')
  return (
    <section className="castLibrary">
      <header>
        <h2>两位守灯人</h2>
        <div className="directions" role="group" aria-label="双角色视角">
          {Object.entries(views).map(([key, v]) => (
            <button type="button" key={key} aria-pressed={view === key} onClick={() => set(key)}>
              {v}
            </button>
          ))}
        </div>
      </header>
      <div className="castPair">
        {Object.entries(book.cast).map(([key, who]) => {
          const src = path + 'cast/' + key + '-' + view + '.webp'
          return (
            <article key={key}>
              <a href={src} target="_blank" rel="noreferrer" title="查看角色大图">
                <img src={src} alt={who.name + ' · ' + views[view]} width={872} height={984} />
              </a>
              <div className="castText">
                <p className="gift">
                  {who.gift}　/　{who.motif}
                </p>
                <h3>
                  {who.name} <span lang="en">{who.en}</span>
                </h3>
                <p>{who.signature}</p>
                <p>{who.family}</p>
                <p>{who.tone}</p>
                <a href={src} download>
                  <ArrowDownToLine size={15} />
                  保存{views[view]}图
                </a>
              </div>
            </article>
          )
        })}
      </div>
      <div className="pairNote">
        <img src={path + 'letter.webp'} alt="纸帆展开后，左侧是眼形纹，右侧是回声螺纹。" />
        <div>
          <h2>信封上的落款</h2>
          <p>
            照岚把月光收进镜圈，汀铃在螺耳中听见敲击声。两人胸前的章纹随纸帆展开，构成一对无字的署名。
          </p>
          <p>{book.continuity}</p>
          <a href={path + 'cast/pair.webp'} target="_blank" rel="noreferrer">
            查看双人定妆照
            <ArrowUpRight size={15} />
          </a>
        </div>
      </div>
    </section>
  )
}

function Process({ data }) {
  const { book, guide, report } = data
  return (
    <div className="filmColumns">
      <section className="runBook">
        <h2>从剧本到交片</h2>
        <ol>
          {guide.pipeline.map(([name, part, caption], i) => (
            <li key={name}>
              <span>{serial(i)}</span>
              <div>
                <h3>
                  {name}　{part}
                </h3>
                <p>{caption}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
      <div className="stack">
        <Card title="版本与复验">
          <Definition
            items={[
              ['片号', book.id + ' · v' + book.version],
              ['画面', book.width + ' × ' + book.height + ' · ' + book.fps + ' 帧/秒'],
              ['复验状态', data.verified ? '画面、声轨与资料指纹一致' : '尚未完成复验'],
              ['样片指纹', report?.sha256 || '待复验'],
              ['资料版本', data.stamp],
            ]}
          />
        </Card>
        <Card title="素材台账">
          {guide.materials.map((x) => (
            <div key={x.record} className="sourceRow">
              <b>{x.part}</b>
              <small>{x.record}</small>
              <p>{x.source}</p>
              <p>{x.limit}</p>
            </div>
          ))}
          <p className="quiet">{guide.boundary}</p>
        </Card>
      </div>
    </div>
  )
}

const states = {
  submitted: '待内容复核',
  approved: '内部样片通过',
  revise: '退回修改',
  withdrawn: '已撤回',
}
function VerdictForm({ data, active, app, send, busy }) {
  const submit = !active || ['revise', 'withdrawn'].includes(active.state)
  const withdraw = active?.state === 'approved'
  const [checks, tick] = useState([])
  const [note, change] = useState('')
  const [verified, verify] = useState(false)
  const ready = note.trim().length >= 5 && !busy
  const title = submit ? '送交内容复核' : withdraw ? '撤回内部复核' : '内容复核意见'
  const decide = (result) =>
    send('/' + active.id + '/review', { note, result, checks: checks.map(Number) }, states[result])
  return (
    <Card title={title}>
      <p>{data.guide.boundary}</p>
      <p className="quiet">{data.guide.exhibition}</p>
      {submit ? (
        <label className="check">
          <input type="checkbox" checked={verified} onChange={() => verify(!verified)} />
          已核实清单与片内「{data.book.label}」标识
        </label>
      ) : withdraw ? (
        <p className="quiet">撤回后停止本版新增试样。既有记录保留，可由编辑重新送审。</p>
      ) : (
        <Ticks options={asOptions(data.book.review)} value={checks} change={tick} />
      )}
      <Field name={submit ? '送审说明' : withdraw ? '撤回原因' : '审看意见'}>
        <textarea
          rows="3"
          value={note}
          onChange={(e) => change(e.target.value)}
          placeholder="至少五个字，用虚构的演练资料"
          maxLength={160}
        />
      </Field>
      <Role app={app} roles={[submit ? 'editor' : 'publisher']}>
        {submit ? (
          <Btn
            disabled={!ready || !verified}
            onClick={() =>
              send('', { note, verified, declaration: data.book.label }, '已逐版记录，待内容复核')
            }
          >
            提交样片
          </Btn>
        ) : withdraw ? (
          <Btn tone="soft" disabled={!ready} onClick={() => decide('withdrawn')}>
            确认撤回复核
          </Btn>
        ) : (
          <div className="row wrap">
            <Btn
              tone="solid"
              icon={Check}
              disabled={!ready || checks.length !== data.book.review.length}
              onClick={() => decide('approved')}
            >
              通过样片复核
            </Btn>
            <Btn tone="soft" disabled={!ready} onClick={() => decide('revise')}>
              退回样片
            </Btn>
          </div>
        )}
      </Role>
    </Card>
  )
}

function ProofForm({ app, data, active, send, busy, kind, pick }) {
  const goods = data.guide.goods
  const [criteria, tick] = useState([]),
    [internal, verify] = useState(false)
  const [batch, write] = useState(''),
    [note, explain] = useState('')
  const ready = /^S-[A-Z0-9]{2,10}$/.test(batch) && note.trim().length >= 5 && internal && !busy
  const allowed = active?.state === 'approved' && data.verified
  async function post(passed) {
    let ok = await send(
      '/' + active.id + '/proofs',
      { kind, batch, note, internal, checks: criteria.map(Number), passed },
      passed ? '已登记试样演练' : '已记录退修理由',
    )
    if (ok) {
      tick([])
      verify(false)
      write('')
      explain('')
    }
  }
  return (
    <div className="filmColumns">
      <Card title="衍生品试样" tag={<span className="quiet">仅供内审</span>}>
        <Field name="试样品类">
          <Select
            name="试样品类"
            options={Object.fromEntries(Object.entries(goods).map(([k, item]) => [k, item.name]))}
            value={kind}
            onChange={pick}
          />
        </Field>
        <p>{goods[kind].anchor}</p>
        {allowed ? (
          <>
            <Ticks options={asOptions(goods[kind].checks)} value={criteria} change={tick} />
            <Field name="试样批次" hint="S- 后接 2 至 10 位大写字母或数字。改版另编批次。">
              <input
                value={batch}
                maxLength={12}
                placeholder="如 S-A01"
                onChange={(e) => write(e.target.value.toUpperCase())}
              />
            </Field>
            <Field name="试样意见">
              <textarea
                rows={3}
                value={note}
                placeholder="记录演练结果或退修要求"
                maxLength={160}
                onChange={(e) => explain(e.target.value)}
              />
            </Field>
            <label className="check">
              <input type="checkbox" checked={internal} onChange={() => verify(!internal)} />
              仅用于内部试样，未取得生产或销售许可
            </label>
            <Role app={app} roles={['qc']}>
              <div className="row wrap">
                <Btn
                  disabled={!ready || criteria.length !== goods[kind].checks.length}
                  onClick={() => post(true)}
                >
                  登记试样通过
                </Btn>
                <Btn disabled={!ready} tone="soft" onClick={() => post(false)}>
                  登记试样退修
                </Btn>
              </div>
            </Role>
          </>
        ) : (
          <>
            <ol className="flowSteps">
              {goods[kind].checks.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ol>
            <p className="quiet">本版内容复核通过后，质检员可以登记演练结果。</p>
          </>
        )}
      </Card>
      <Card title="本版试样记录">
        {active?.proofs.length ? (
          active.proofs.map((p) => (
            <div className="sourceRow" key={p.id}>
              <b>
                {goods[p.kind].name}　{p.batch}
              </b>
              <small>{p.passed ? '样品演练通过' : '退修'}</small>
              <p>{p.opinion}</p>
              <p>{p.criteria.join(' · ') || '没有通过的检查项'}</p>
            </div>
          ))
        ) : (
          <p className="quiet">还没有试样记录</p>
        )}
        <p className="quiet">本机记录不授予量产、改编、转授权或对外发布的权利。</p>
      </Card>
    </div>
  )
}

function StudioNotes({ app, data, panel }) {
  const [kind, pick] = useState('pendant')
  const { busy, submit } = useAction(app.notify)
  const active = data.reviews.find((row) => row.stamp === data.stamp)
  async function send(suffix, body, msg) {
    return submit(async () => {
      await request('cinema/screenings' + suffix, {
        method: 'POST',
        role: app.role,
        body: { stamp: data.stamp, ...body },
      })
      app.refresh()
      return true
    }, msg)
  }
  if (panel === 'goods')
    return (
      <ProofForm
        key={kind + active?.id + active?.state}
        {...{ app, data, active, send, busy, kind, pick }}
      />
    )
  return (
    <div className="filmColumns">
      {data.verified ? (
        <VerdictForm key={(active?.id || '') + active?.state} {...{ app, data, active, send, busy }} />
      ) : (
        <Notice>资料未通过复验。核对正片、字幕、素材清单与复验文件后再提交。</Notice>
      )}
      <Card title="每版复核记录" tag={<span className="quiet">{data.stamp.slice(0, 12)}</span>}>
        {!data.reviews.length && (
          <p className="quiet">暂无送审记录。编辑确认片内提示和材料后送交，内容复核逐项审看。</p>
        )}
        {data.reviews.map((row) => (
          <details className="more" key={row.id} open={active?.id === row.id}>
            <summary>
              {states[row.state]} · {row.id}
              {row.stamp !== data.stamp ? ' · 旧版本' : ''}
            </summary>
            <History rows={row.history} />
            <p>
              {row.declaration} · 试样记录 {row.proofs.length} 份
            </p>
          </details>
        ))}
      </Card>
    </div>
  )
}

const chapters = {
  cast: '角色设定',
  script: '分镜脚本',
  materials: '创作流程',
  review: '样片复核',
  goods: '衍生试样',
}
export function Cinema({ app }) {
  const { value: data, error } = useData('cinema', app.seq)
  const media = useRef(),
    stage = useRef()
  const [current, select] = useState(0)
  const [panel, set] = useState('cast')
  const [broken, setBroken] = useState(false)
  if (!data) return <Waiting error={error} text="装入分镜…" />
  const { book } = data
  function seek(i, scroll = false) {
    if (!book.shots[i]) return
    select(i)
    const el = media.current
    if (!broken && el) {
      try {
        el.currentTime = (book.shots[i].frame + 0.05) / book.fps
      } catch {
        setBroken(true)
      }
    }
    if (scroll) {
      stage.current.scrollIntoView({ block: 'start' })
      stage.current
        .querySelector('.cuts button:nth-child(' + (i + 1) + ')')
        ?.focus({ preventScroll: true })
    }
  }
  return (
    <>
      <Player {...{ data, media, current, select, seek, broken, setBroken, stage }} />
      <section className="workPage container filmIndex">
        <AreaTabs options={chapters} value={panel} select={set} />
        {panel === 'cast' ? (
          <ContactSheet book={book} />
        ) : panel === 'script' ? (
          <Script {...{ book, seek }} />
        ) : panel === 'materials' ? (
          <Process data={data} />
        ) : (
          <StudioNotes {...{ app, data, panel }} />
        )}
      </section>
    </>
  )
}
