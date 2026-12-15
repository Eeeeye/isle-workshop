import React, { useState } from 'react'
import { ArrowRight, ArrowUpRight, Download, Check, Minus } from 'lucide-react'
import book from '../docs/reader/proof.json'
import './records.css'

const { work, desks } = book
const languages = { zh: '中文', en: 'English', ja: '日本語' }
const sectors = Object.values(Object.fromEntries(desks.map((d) => [d.key, d])))
const fixed = (n) => n.toFixed(3)
const total = work.filter((r) => r.edit).length
const checklist = [
  [
    '0',
    '可运行源码',
    '从公开仓库启动工作站',
    '查看应用、配置、测试及制作脚本。另开独立卷执行整套试验。',
    'README.md',
  ],
  [
    '1',
    '四条主流程',
    '在纹样库找“莲塘初露”',
    '创作送审，由工艺师复核。预售门槛与下单量都填 2，成团后可派工。',
    'docs/m2.md',
  ],
  [
    '2',
    '素材许可',
    '删掉用途或授权来源',
    '应拒绝入库。把字段补齐后须复核，撤回后不得再次使用。',
    'tests/test_rights.py',
  ],
  [
    '3',
    '工艺判定',
    '试做 16 mm 密纹吊坠',
    'J-08 的纹距少了 0.220 mm。尺寸不变，换成四瓣疏纹后应可送审。',
    'tools/proofbook.py',
  ],
  [
    '4',
    '订单与分成',
    '验算 389.07 元的定制单',
    '生产 307.36 元、服务 38.91 元、设计 42.80 元。另查退修、争议、退款与旧号作废。',
    'tools/commerce.py',
  ],
  [
    '5',
    '企业服务',
    '在两份企业档案问打样时间',
    '珠宝 8 天、木作 12 天。核对知识卡、分派小组及填妥的一企一档。',
    'docs/fde-wood.md',
  ],
  [
    '6',
    '三语站点与询盘',
    '木作英文站咨询 12 件试样',
    '检查搜索摘要、语言互链、同意和撤回。凭回执核对业务人员的跟进记录。',
    'docs/m3.md',
  ],
  [
    '7',
    '角色与授权',
    '查看第 09 镜的两枚印章',
    '第 26 秒展开信。查角色三视图、四类实物规范及样片撤回。',
    'docs/m4.md',
  ],
  [
    '8',
    '自动化验证',
    '在根目录执行 ./verify.sh',
    '检查核心规则、业务接口和两套浏览器。成功时输出 Isle verification complete。',
    'verify.sh',
  ],
  [
    '9',
    '部署与接口',
    '执行 tools.readiness 只读检查',
    '对照运行时接口定义与源码，核对 45 条路径、样片摘要和三语目录。',
    'docs/baseline.txt',
  ],
  [
    '10',
    '内容边界',
    '复核素材来源与标识',
    '使用合成资料。核对传统母题与场所名称的非独占条款，未审片不得试样。',
    'docs/license-form.md',
  ],
  [
    'D',
    '共创赛事',
    '试走 C-03 获奖后的流程',
    '样品确认后再办商业许可、核定数量。工厂确认后，第一件编号能追溯原稿。',
    'docs/festival.md',
  ],
]
function Bench({ data }) {
  const [id, pick] = useState('J-03')
  const r = work.find((x) => x.id === id)
  const station = data.shops[r.workshop]
  return (
    <div className="paperBody">
      <div className="recordSide">
        <h3>从原稿到可送审</h3>
        <p>
          {work.length} 件原稿均与预期相符。其中 {total}{' '}
          件原稿受限。改稿后用原工位复测，核对每一处改动。
        </p>
        {['J', 'W'].map((mark, i) => (
          <div className="folioStrip" key={mark}>
            <strong>{i ? '硬木香盒' : '金饰吊坠'}</strong>
            <div>
              {work
                .filter((t) => t.id.startsWith(mark))
                .map((t) => (
                  <button
                    type="button"
                    aria-pressed={id === t.id}
                    aria-label={'核对 ' + t.id}
                    onClick={() => pick(t.id)}
                    key={t.id}
                  >
                    {t.edit ? <Minus size={14} /> : <Check size={14} />} {t.id}
                  </button>
                ))}
            </div>
          </div>
        ))}
        <small className="indexHint">
          <Minus size={13} /> 原稿受限 <Check size={13} /> 可送审
        </small>
      </div>
      <article className="readSlip" aria-live="polite">
        <small>
          {r.id}　/　{station.name}　{r.workshop}
        </small>
        <h3>{r.title}</h3>
        <p>
          图样　{r.prompt}　 ·　{r.measure.span} mm
        </p>
        {r.issues.length ? (
          <>
            <table aria-label="受限项复测">
              <thead>
                <tr>
                  <th>判据 mm</th>
                  <th>原稿</th>
                  <th>工位要求</th>
                  <th>复测值</th>
                </tr>
              </thead>
              <tbody>
                {r.issues.map((v) => (
                  <tr key={v.id}>
                    <th>{v.label}</th>
                    <td className="badDim">{fixed(v.value)}</td>
                    <td>
                      {v.symbol} {fixed(v.bound)}
                    </td>
                    <td>{fixed(v.retest)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p>
              {r.issues.map((x) => x.reason).join('。')}。
              {r.edit?.prompt ? '改用“' + r.edit.prompt + '”，保留原来的尺寸。' : ''}
            </p>
          </>
        ) : (
          <p className="clearSlip">
            原稿七项均满足工位要求。相邻纹距 {fixed(r.spacing)} mm。无需更改。
          </p>
        )}
        <strong>
          {r.after ? '复测后　' : ''}
          {r.after || r.decision}
        </strong>
        {r.id === book.calibration.id && (
          <details className="oldSheet">
            <summary>换模后，旧稿还能放行吗？</summary>
            <p>
              工艺师按 {fixed(book.calibration.original)} mm 下限复核通过。主管将门槛调到{' '}
              {fixed(book.calibration.new)} mm
              后，沿用旧审核被拒绝。历史判据保留，按新下限改稿仍须另审。
            </p>
          </details>
        )}
        <div className="slipLinks">
          <a href={'#' + r.id}>
            试做 {r.id}
            <ArrowRight size={15} />
          </a>
          <a download href="reader/workshop.xlsx">
            <Download size={15} />
            工艺核验册
          </a>
        </div>
      </article>
    </div>
  )
}
function Trade({ source }) {
  const [sector, pick] = useState('wood'),
    [lang, language] = useState('zh'),
    [large, toggle] = useState(false)
  const pair = desks.filter((t) => t.key === sector && t.lang === lang)
  const d = pair[+large]
  return (
    <div className="paperBody">
      <div className="recordSide">
        <h3>一笔询盘交给谁</h3>
        <p>选行业和语言，比较相邻两笔询盘。数量跨过批量复核起点后，留给小组的时间会变。</p>
        <label>
          企业档案
          <select aria-label="核验行业" value={sector} onChange={(e) => pick(e.target.value)}>
            {sectors.map((t) => (
              <option key={t.key} value={t.key}>
                {t.sector}　{t.sku}
              </option>
            ))}
          </select>
        </label>
        <div className="recordOptions" aria-label="知识卡语言">
          {Object.entries(languages).map(([k, name]) => (
            <button
              type="button"
              key={k}
              lang={k}
              onClick={() => language(k)}
              aria-pressed={lang === k}
            >
              {name}
            </button>
          ))}
        </div>
        <div className="recordOptions" aria-label="试样数量">
          {pair.map((t, i) => (
            <button
              key={t.quantity}
              onClick={() => toggle(Boolean(i))}
              type="button"
              aria-pressed={i === +large}
            >
              {t.quantity} 件
            </button>
          ))}
        </div>
        <small>{desks.length} 次隔离演练。这里展示已复跑的记录，不采集访客信息。</small>
      </div>
      <article className="readSlip crmSlip" aria-live="polite">
        <small>
          {d.sku}　/　批量复核起点 {d.threshold} 件
        </small>
        <h3>{d.product}</h3>
        <div className="ownerSlip">
          <b>
            {d.priority}　{d.owner}
          </b>
          <strong>{d.limit} 小时内</strong>
        </div>
        <div className="replyText" lang={d.lang}>
          <strong>{d.question}</strong>
          <p>{d.quote}</p>
        </div>
        <small>
          {d.card}　v{d.version}　·　{d.stamp}
        </small>
        <ol>
          {d.stages.map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ol>
        <p>
          未同意时拒收（{d.consent_missing}）。撤回后清空正文，再交同一请求也不会恢复（
          {d.replay_after_withdrawal}）。
        </p>
        <div className="slipLinks">
          <a href={source + 'docs/fde.md'} target="_blank" rel="noreferrer">
            驻企手册
            <ArrowUpRight size={15} />
          </a>
          <a href={source + 'docs/fde-wood.md'} target="_blank" rel="noreferrer">
            木作样档
            <ArrowUpRight size={15} />
          </a>
        </div>
      </article>
    </div>
  )
}
function Ledger({ source }) {
  const [marks, mark] = useState([])
  const save = () => {
    const lines = [
      '屿造　试用核对单',
      '手动标记仅供个人走查。现场还需工艺、业务和授权人员复核。',
      '本次勾选 ' + marks.length + ' / ' + checklist.length,
      '',
    ]
    for (const [k, title, input, expected, path] of checklist) {
      lines.push(
        (marks.includes(k) ? '已核对' : '待核对') + '　' + k + '　' + title,
        input,
        expected,
        source + path,
        '',
      )
    }
    const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'isle-checklist.txt'
    document.body.append(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 30000)
  }

  const toggle = (k) => mark((m) => (m.includes(k) ? m.filter((x) => x !== k) : [...m, k]))
  return (
    <div className="proofList">
      <div className="proofInfo">
        <p>勾选已亲手复核的项目。刷新会清空勾选，可先保存到本机。</p>
        <span aria-live="polite">
          已核对 {marks.length} / {checklist.length}
        </span>
        <button className="exportTicks" type="button" onClick={save}>
          <Download size={16} />
          保存核对单
        </button>
      </div>
      {checklist.map(([k, title, input, expected, path]) => (
        <div key={k} className="proofItem">
          <label>
            <input type="checkbox" checked={marks.includes(k)} onChange={() => toggle(k)} />
            <span>{k}</span>
            {title}
          </label>
          <div>
            <strong>{input}</strong>
            <p>{expected}</p>
          </div>
          <a
            href={source + path}
            target="_blank"
            rel="noreferrer"
            aria-label={'查看' + title + '依据'}
          >
            查依据 <ArrowUpRight size={15} />
          </a>
        </div>
      ))}
    </div>
  )
}
const checkpoints = [
  [
    'ae59f1e3e7c36057f67b6d5d5758aa89e698ef34',
    '工艺与工作台',
    '工艺师',
    '用一枚吊坠和一只木盒，找出无法制作的原因，改稿后重新评估。',
    '18 个概念，含 10 个受限判例。检查文字、参考图、材质预览和规则修改。',
    '两家工位的设备上限、材料下限、留样与复核岗位。',
  ],
  [
    'e81b10d599366b2434cf73cd57f5d19a81fb4dbc',
    '许可与柔性制造',
    '生产主管',
    '核对一次拒绝入库，再从定制工艺单查到生产、服务和设计三笔分账。',
    '389.07 元模拟订单，复验、争议、退款与限量编号均有记录。',
    '纹样用途、凭证、质量标准、交期、退款办法和结算比例。',
  ],
  [
    '79b691729dcf1fbadbdebe4f767fc9159cf30d91',
    '外贸与客户跟进',
    '业务主管',
    '分别用英文问木作和珠宝打样，核对引用资料、服务时限与跟进人。',
    '同一套服务切换 6 个行业，检查 18 页站点和 72 张知识卡。',
    '产品档案、翻译、批量起点、分派小组和数据保留约定。',
  ],
  [
    '3c99d1299ef3453b23bb3ef478cccb3bb5185d79',
    '角色内容与共创季',
    '内容与授权岗',
    '播放首集，按第九镜查角色资产。复核匿名稿进入试样和独立许可的先后次序。',
    '36 秒短剧和 11 个镜头，另有四份参赛演练稿与一套双语执行包。',
    '内容来源、发布范围、评委回避、试样标准和限量许可。',
  ],
]
function Phases({ source }) {
  const tree = source.replace('/blob/main/', '/tree/')
  return (
    <div className="phases">
      <p>
        四期均可单独取出复跑。先核对合成样例，再由对应岗位校准。缺少现场依据的项目保留原值并标为待确认。
      </p>
      {checkpoints.map(([sha, title, role, task, result, needed], i) => (
        <article key={sha}>
          <div>
            <small>
              M{i + 1}　/　{role}
            </small>
            <h3>{title}</h3>
            <a target="_blank" rel="noreferrer" href={tree + sha}>
              版本 {sha.slice(0, 7)}
              <ArrowUpRight size={15} />
            </a>
          </div>
          <div>
            <b>{task}</b>
            <p>{result}</p>
          </div>
          <div>
            <strong>现场待确认</strong>
            <p>{needed}</p>
          </div>
        </article>
      ))}
      <div className="slipLinks">
        <a href={source + 'docs/results.md'} target="_blank" rel="noreferrer">
          独立复跑方法
          <ArrowUpRight size={15} />
        </a>
        <a href={source + 'docs/handover.md'} target="_blank" rel="noreferrer">
          交验与差异登记表
          <ArrowUpRight size={15} />
        </a>
      </div>
    </div>
  )
}

export function Records({ source, data }) {
  const [tab, show] = useState(0)
  return (
    <section id="verify" className="bookSection proofs">
      <div className="proofTitle">
        <h2>验收记录</h2>
        <a className="takeaway" href="reader/review.zip" download>
          <Download size={17} />
          下载复核包
        </a>
      </div>
      <div className="proofNav" role="group" aria-label="复核方式">
        {['工艺改稿', '企业询盘', '逐项清单', '分期交验'].map((s, i) => (
          <button type="button" aria-pressed={i === tab} onClick={() => show(i)} key={s}>
            {s}
          </button>
        ))}
      </div>
      <div hidden={tab !== 0}>
        <Bench data={data} />
      </div>
      <div hidden={tab !== 1}>
        <Trade source={source} />
      </div>
      <div hidden={tab !== 2}>
        <Ledger source={source} />
      </div>
      <div hidden={tab !== 3}>
        <Phases source={source} />
      </div>
      <div className="proofFoot">
        <p>复核包内有 11 份资料，含试算表、判例、询盘、驻企样档和赛事手册。全部使用合成资料。</p>
        <a href="#local">
          本机复跑
          <ArrowRight size={15} />
        </a>
      </div>
    </section>
  )
}
