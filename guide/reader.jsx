import React, { useMemo, useState, useRef, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowRight,
  ArrowUpRight,
  ArrowUp,
  Check,
  RotateCcw,
  Download,
  CircleCheck,
  TriangleAlert,
  Play,
  ChevronRight,
  FileCode2,
  ClipboardCheck,
  PenLine,
  Copy,
} from 'lucide-react'
import { Model } from '../web/src/Model'
import { Seal, TypeMark } from '../web/src/Devices'
import { Art } from '../web/src/ui'
import data from '../work/reader.json'
import { measure } from './measure.cjs'
import { Records } from './Records'
import { Sketch, Series, rework } from './Sketch'
import '../web/src/theme.css'
import '../web/src/studio.css'
import './reader.css'

const repo = 'https://github.com/Eeeeye/isle-workshop'
const source = repo + '/blob/main/'
const raw =
  'https://raw.githubusercontent.com/Eeeeye/isle-workshop/c291bbe48965159032d2a351a5cc25916b3b0434/assets/tide/inlet.mp4'
const link = (s) => source + 'docs/' + s + '.md'
const cases = Object.values(data.samples)
const fmt = (x) => String(+x.toFixed(6))
const parts = ['pendant', 'case']
const entry = { pendant: 'J-01', case: 'W-01' }
const initial = () =>
  location.hash.slice(1) in data.samples && /^[JW]-0[1-9]$/.test(location.hash.slice(1))
    ? location.hash.slice(1)
    : 'J-01'
const openTab = { target: '_blank', rel: 'noreferrer' }
function Header({ open }) {
  return (
    <header className="bookTop" id="top">
      <a className="brand" aria-label="屿造，返回页首" href="#top">
        <Seal />
        <span>屿造</span>
      </a>
      <nav aria-label="试样册章节">
        <a href="#top">工艺试做</a>
        <a href="#watch">实测录像</a>
        <a href="#season">赛事资料</a>
        <a href="#verify">验收记录</a>
      </nav>
      <button type="button" className="createStudy" onClick={open} aria-haspopup="dialog">
        <PenLine size={16} />
        自创纹样
      </button>
    </header>
  )
}

function SampleStrip({ r, choose }) {
  const featured =
    r.kind === 'pendant'
      ? ['J-01', 'J-03', 'J-04', 'J-08', 'J-09']
      : ['W-01', 'W-04', 'W-06', 'W-08', 'W-09']
  if (!featured.includes(r.id)) featured[2] = r.id
  return (
    <div className="strip" aria-label="挑选图样">
      <strong>试样册</strong>
      {featured.map((id) => (
        <button
          key={id}
          type="button"
          aria-label={'切换 ' + id}
          aria-pressed={r.id === id}
          onClick={() => choose(id)}
        >
          <Art visual={data.samples[id].visual} alt="" />
          <span>{id}</span>
        </button>
      ))}
    </div>
  )
}
function Sheet({ modal }) {
  const [id, update] = useState(initial)
  const [series, changeSeries] = useState(null)
  const r = series?.chosen || data.samples[id]
  const [values, resize] = useState(r.measure)
  const [site, setSite] = useState(r.workshop)
  const [field, setField] = useState('span')
  const [touched, setTouched] = useState(false)
  const product = data.products[r.kind],
    shop = data.shops[site]
  const spec = product.specs.find((s) => s.key === field)
  const checks = useMemo(() => measure(data, r, values, site), [r, values, site])
  const fails = checks.filter((c) => !c.ok),
    ok = fails.length === 0
  const main = fails[0],
    gap = checks.at(-1)
  const view = values[field]
  const reset = () => {
    resize(r.measure)
    setSite(r.workshop)
    setField('span')
    setTouched(false)
  }
  const choose = (i, continuity = false) => {
    const next = data.samples[i]
    if (!next) return
    changeSeries(null)
    update(i)
    setField('span')
    if (!continuity) {
      resize(next.measure)
      setSite(next.workshop)
      setTouched(false)
    } else {
      setTouched(
        site !== next.workshop ||
          !Object.keys(next.measure).every((k) => next.measure[k] === values[k]),
      )
    }
  }
  useEffect(() => {
    const change = () => {
      if (/^[JW]-0[1-9]$/.test(location.hash.slice(1))) {
        choose(initial())
        window.scrollTo(0, 0)
      }
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  const edit = (key, value) => {
    setTouched(true)
    resize({ ...values, [key]: value })
  }
  const dense = id.endsWith('08'),
    sparse = id.endsWith('09'),
    family = id.slice(0, 2)
  const sparseVersion = useMemo(
    () => (series && main?.id === 'motif_gap' ? rework(data, r, site, values) : null),
    [series, main?.id, r, site, values],
  )
  const pick = (draft) => changeSeries((s) => ({ ...s, chosen: draft }))
  const accept = (rows, i) => {
    setTouched(false)
    setField('span')
    changeSeries({ rows, chosen: rows[i] })
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  const act = () => {
    if (main && main.proposal !== null) {
      setField(main.field)
      edit(main.field, main.proposal)
    } else if (series) {
      if (sparseVersion)
        changeSeries((s) => ({
          chosen: sparseVersion,
          rows: [...s.rows.slice(0, 3), sparseVersion],
        }))
      else if (ok) modal.current.showModal()
      else choose(entry[r.kind])
    } else if (!ok && sparse) {
      reset()
    } else if (!ok || dense) {
      choose(family + '09', true)
    } else {
      choose(family + '08', sparse)
    }
  }
  const action =
    main?.proposal != null
      ? '把' + main.label + '改为 ' + fmt(main.proposal) + ' mm'
      : series
        ? sparseVersion
          ? '保留尺寸，改为 ' + sparseVersion.visual.petals + ' 瓣'
          : ok
            ? '再画一组纹样'
            : '回到标准试样'
        : !ok && sparse
          ? '恢复疏纹样例'
          : !ok || dense
            ? '保留尺寸，试用疏纹'
            : sparse
              ? '保留尺寸，换回密纹'
              : '试做 ' + family + '08 密纹'
  return (
    <section className="trialBook" aria-label="工艺判定" data-id={id}>
      <div className="showpiece">
        <Model visual={r.visual} measures={values} product={product} />
        {series ? (
          <Series series={series} onPick={pick} restore={() => choose(id)} />
        ) : (
          <SampleStrip r={r} choose={choose} />
        )}
        <Sketch
          windowRef={modal}
          data={data}
          current={r}
          site={site}
          values={values}
          apply={accept}
        />
      </div>
      <div className="measurePanel">
        <div className="panelTitle">
          <h2>工艺试做</h2>
          <button className="restart" onClick={reset} aria-label="恢复原始判例" disabled={!touched}>
            <RotateCcw size={14} aria-hidden />
            重置
          </button>
        </div>
        <div className="kindPick">
          {parts.map((k) => (
            <button
              key={k}
              type="button"
              aria-pressed={k === r.kind}
              onClick={() => choose(entry[k])}
            >
              <TypeMark kind={k} />
              {data.products[k].name}
            </button>
          ))}
        </div>
        <div className="chooser">
          <label>
            判例
            <select
              aria-label="工艺判例"
              value={series ? 'my' : id}
              onChange={(e) => choose(e.target.value)}
            >
              {series && (
                <option value="my">
                  新稿　{r.visual.petals} 瓣{r.visual.name.split(' · ')[0]}
                </option>
              )}
              {parts.map((k) => (
                <optgroup label={data.products[k].name} key={k}>
                  {cases
                    .filter((s) => s.kind === k)
                    .map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.id}　{s.title}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
          </label>
          <label>
            工位
            <select
              aria-label="试制工位"
              value={site}
              onChange={(e) => {
                setSite(e.target.value)
                setTouched(true)
              }}
            >
              {Object.values(data.shops)
                .filter((s) => s.kind === r.kind)
                .map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.id}　{s.name}
                  </option>
                ))}
            </select>
          </label>
        </div>
        <div className="readout">
          <div className="gauge">
            <label>
              调节
              <select
                aria-label="调节项目"
                value={field}
                onChange={(e) => setField(e.target.value)}
              >
                {product.specs.map((s) => (
                  <option value={s.key} key={s.key}>
                    {s.label}
                  </option>
                ))}
              </select>
            </label>
            <span>
              <b>{fmt(view)}</b> mm
            </span>
          </div>
          <input
            className="caliper"
            type="range"
            key={r.kind + field}
            min={spec.min}
            max={spec.max}
            step={
              field === 'span'
                ? spec.step
                : Math.abs(view * 100 - Math.round(view * 100)) > 1e-5
                  ? 0.001
                  : 0.01
            }
            value={view}
            onChange={(e) => edit(field, +e.target.value)}
            aria-label={spec.label}
            aria-valuetext={fmt(view) + ' 毫米'}
            style={{ '--done': (100 * (view - spec.min)) / (spec.max - spec.min) + '%' }}
          />
          <div className="endStops">
            <span>{spec.min}</span>
            <span>{spec.max}</span>
          </div>
        </div>
        <div className="reading">
          <div className="checkKey">
            <span>核对项目</span>
            <span>当前值</span>
            <span>工位要求</span>
            <span>结果</span>
          </div>
          {checks.map((q) => (
            <button
              key={q.id}
              type="button"
              className={'testRow' + (!q.ok ? ' alarm' : '')}
              title={'调整' + product.specs.find((s) => s.key === q.field).label}
              onClick={() => setField(q.field)}
            >
              <span>
                <i>{q.stage}</i>
                {q.label}
              </span>
              <span>{fmt(q.value)}</span>
              <span>
                {q.op} {fmt(q.bound)}
              </span>
              <span>
                {q.ok ? (
                  <Check aria-label="符合" size={16} />
                ) : (
                  <TriangleAlert aria-label="受限" size={16} />
                )}
              </span>
            </button>
          ))}
        </div>
        <div className={'rulingText' + (ok ? ' allowed' : ' denied')} aria-live="polite">
          <div>
            {ok ? <CircleCheck size={19} /> : <TriangleAlert size={18} />}
            <b>{ok ? '初判可做，待工艺师复核' : '当前工位不可制作'}</b>
            <span>
              {checks.length - fails.length} / {checks.length}
            </span>
          </div>
          <p>
            {main
              ? main.id === 'motif_gap'
                ? '纹距 ' +
                  fmt(gap.value) +
                  ' mm，低于 ' +
                  fmt(gap.bound) +
                  ' mm 下限。两道刻线间放不下刀路。'
                : main.reason + '。' + main.tip + '。'
              : '相邻纹距 ' +
                fmt(gap.value) +
                ' mm，满足 ' +
                shop.id +
                ' 的 ' +
                fmt(gap.bound) +
                ' mm 下限。'}
          </p>
        </div>
        <button className="tryAgain" onClick={act}>
          <span>{action}</span>
          <ArrowRight size={19} aria-hidden />
        </button>
        <p className="contextLine">
          合成工位，点表中项目调整尺寸。<a href="#verify">看改稿与询盘记录</a>
        </p>
      </div>
    </section>
  )
}

const films = [
  {
    id: 'tour',
    name: '一分钟操作实录',
    poster: 'previews/studio.png',
    src: 'tour.mp4',
    title: '工艺工作站操作实录',
    length: '01:00',
    marks: [
      [0, '改款与配色'],
      [6.75, '纹距判断'],
      [13.75, '许可范围'],
      [17.7, '工艺单与分账'],
      [26.96, '出海询盘'],
      [37.8, '双角色短剧'],
      [45.6, '赛事转入联名'],
    ],
  },
  {
    id: 'episode',
    name: '《雾港来信》首集',
    poster: 'reader/cover.webp',
    src: raw,
    title: '雾港来信 · 第三声',
    length: '00:36',
    marks: [
      [0, '序幕'],
      [3.3, '纸船绕岸'],
      [11, '雾中辨声'],
      [18, '照岚与汀铃'],
      [26, '展开来信'],
      [32.8, '尾声'],
    ],
  },
]
function Watch() {
  const [i, pick] = useState(0),
    [at, mark] = useState(-1),
    [broken, fail] = useState(false)
  const [started, begin] = useState(false)
  const video = useRef(null)
  const current = films[i]
  const switchTo = (j) => {
    if (i === j) return
    video.current?.pause()
    begin(false)
    fail(false)
    pick(j)
    mark(-1)
  }
  const go = (t) => {
    const el = video.current
    if (!el) return
    begin(true)
    const point = () => {
      if (el === video.current) el.currentTime = t
    }
    if (!el.readyState) el.addEventListener('loadedmetadata', point, { once: true })
    else point()
    el.play().catch(() => {
      if (el === video.current && el.error) fail(true)
    })
  }
  return (
    <section id="watch" className="bookSection">
      <div className="intro">
        <h2>从稿纸到工位</h2>
        <div>
          {films.map((f, j) => (
            <button type="button" key={f.id} onClick={() => switchTo(j)} aria-pressed={j === i}>
              {f.name}
            </button>
          ))}
        </div>
      </div>
      <div className="watchGrid">
        <div className={'screenWrap ' + current.id}>
          <video
            controls={started}
            onPlay={() => begin(true)}
            playsInline
            key={i}
            ref={video}
            preload="none"
            aria-label={current.title}
            src={current.src}
            poster={current.poster}
            onTimeUpdate={(e) =>
              mark(current.marks.findLastIndex((m) => m[0] <= e.currentTarget.currentTime + 0.01))
            }
            onError={() => fail(true)}
          >
            {i === 1 ? (
              <track
                src="reader/accessible.vtt"
                label="声音说明 · 中英"
                kind="captions"
                srcLang="zh"
              />
            ) : null}
          </video>
          {!started && !broken && (
            <button
              className="startScene"
              aria-label={'播放' + current.title}
              type="button"
              onClick={() => go(0)}
            >
              <span>
                <Play size={27} fill="currentColor" aria-hidden />
              </span>
            </button>
          )}
        </div>
        <div className="cues">
          <h3>
            {current.title}
            <small>{current.length}</small>
          </h3>
          <p>
            {i === 0
              ? '从试样、授权到返工复验。选一个章节，查看工作站中的实际操作。'
              : '照岚看得远，汀铃听得清。雾港里有一艘不停打转的纸船。虚构故事，合成音画。'}
          </p>
          {broken ? (
            <p role="alert">当前浏览器无法解码，请下载影片后查看。</p>
          ) : (
            current.marks.map(([sec, label], k) => (
              <button
                key={sec}
                type="button"
                onClick={() => go(sec)}
                aria-current={k === at ? 'true' : undefined}
              >
                <span>00:{String(Math.floor(sec)).padStart(2, '0')}</span>
                {label}
                <Play size={13} aria-hidden />
              </button>
            ))
          )}
          <a {...openTab} href={current.src}>
            单独打开影片 <ArrowUpRight size={16} />
          </a>
        </div>
      </div>
    </section>
  )
}

const docs = [
  ['工艺判定', 'm1', '尺寸、设备与初判'],
  ['订单协同', 'm2', '定制、预售和联名'],
  ['企业服务', 'm3', '三语目录与跟进'],
  ['驻企手册', 'fde', '档案、验收与培训'],
  ['内容制作', 'm4', '分镜、复拍与复核'],
  ['逐条验收', 'verification', '操作、预期和用例'],
]
function Steps() {
  const [copied, stamp] = useState('')
  const line = 'docker compose up -d --build --wait workshop'
  const copy = async (code) => {
    try {
      await navigator.clipboard.writeText(code)
      stamp(code)
    } catch {
      stamp('manual')
    }
  }
  return (
    <>
      <section id="season" className="bookSection creative">
        <div>
          <h2>海岸共创季</h2>
          <p>掌心的吊饰，案头的木盒。一件作品，从匿名交件到试样、终评和独立授权，先过哪一关？</p>
          <a className="packet" href="reader/coastal-call.zip" download>
            <Download size={17} />
            下载双语赛事包
          </a>{' '}
          <a {...openTab} href={link('festival')}>
            读执行手册 <ChevronRight size={16} />
          </a>
        </div>
        <div className="paperPair">
          <div>
            <small>01　匿名评议</small>
            <strong>双赛道 · 四份演练稿</strong>
            <p>三位有效评委起评，尺度与工艺占 30%。有异议先复议。</p>
          </div>
          <div>
            <small>02　试制与联名</small>
            <strong>保留样号与图样指纹</strong>
            <p>入选仍需独立许可。工厂确认后，限量编号可回查。</p>
          </div>
        </div>
      </section>
      <Records source={source} data={data} />
      <section id="local" className="bookSection install">
        <div>
          <h2>本机复验</h2>
          <p>
            完整工作站可在本机逐项试做。克隆
            <a {...openTab} href={repo}>
              源码仓库
            </a>
            ，在根目录运行以下命令。需 Docker Compose v2，首次构建联网获取依赖。
          </p>
          {[line, './verify.sh'].map((s, n) => (
            <div className="cmdLine" key={s}>
              <code>{s}</code>
              <button
                type="button"
                aria-label={(n ? '验证' : '启动') + '命令复制'}
                onClick={() => copy(s)}
              >
                {copied === s ? <ClipboardCheck size={17} /> : <Copy size={17} />}
              </button>
            </div>
          ))}
          <p aria-live="polite">
            {copied === 'manual'
              ? '请选中命令自行复制。'
              : copied
                ? '已复制' + (copied === line ? '启动' : '验证') + '命令。'
                : '启动后访问本机 8166 端口。验证脚本使用独立的临时数据。'}
          </p>
          <a {...openTab} href={link('results')}>
            <FileCode2 size={18} />
            版本与实测记录
          </a>
        </div>
        <div className="bound">
          {docs.map(([name, s, desc], j) => (
            <a key={name} {...openTab} href={link(s)}>
              <small>0{j + 1}</small>
              <strong>{name}</strong>
              <span>{desc}</span>
              <ArrowUpRight size={16} />
            </a>
          ))}
        </div>
      </section>
    </>
  )
}

function Guide() {
  const modal = useRef(null)
  useEffect(() => {
    const route = location.hash.slice(1)
    if (['verify', 'local', 'season', 'watch'].includes(route)) {
      document.getElementById(route)?.scrollIntoView({ behavior: 'instant' })
    }
  }, [])
  return (
    <>
      <Header open={() => modal.current.showModal()} />
      <main>
        <Sheet modal={modal} />
        <Watch />
        <Steps />
      </main>
      <footer className="editionFoot">
        <span>屿造　·　工艺工作站试样册</span>
        <div>
          <a {...openTab} href={repo}>
            浏览源码
          </a>
          <a href="reader/THIRD-PARTY.txt">依赖许可</a>
          <a href="reader/OFL.txt">字库许可</a>
          <a href="#top">
            回到页首 <ArrowUp size={14} />
          </a>
        </div>
      </footer>
    </>
  )
}
createRoot(document.getElementById('root')).render(<Guide />)
