import React, { useRef, useState } from 'react'
import { X, Download, ArrowRight, ChevronLeft } from 'lucide-react'
import { Art } from '../web/src/ui'
import { characterize } from '../web/src/reference'
import { generate, craft, clean } from './craft.cjs'
import { measure } from './measure.cjs'
import './sketch.css'

const examples = ['六瓣竹叶，青绿圆弧', '朱红莲花，细金丝', '十二瓣云纹，靛蓝折线']
const finishNames = { lace: '细金丝', soft: '圆弧', facet: '折线' }

export function rework(data, row, site, values) {
  const style = row.visual
  for (let n = style.petals - 1; n >= 4; n--) {
    const trial = craft({ ...style, petals: n })
    if (measure(data, trial, values, site).at(-1).ok) return { ...row, ...trial }
  }
  return null
}
export function Sketch({ windowRef, data, current, site, values, apply }) {
  const [text, describe] = useState(examples[0])
  const [ref, remember] = useState(null),
    [allow, confirm] = useState(false)
  const [warning, alert] = useState(''),
    [working, busy] = useState(false)
  const [drafts, present] = useState(null)
  const ticket = useRef(0)
  const refBox = useRef(null)
  const reset = () => {
    alert('')
    present(null)
  }
  const close = () => {
    ticket.current++
    remember(null)
    confirm(false)
    busy(false)
    present(null)
    alert('')
    describe('')
    if (refBox.current) refBox.current.open = false
  }
  async function image(e) {
    const input = e.currentTarget,
      file = input.files?.[0]
    input.value = ''
    if (!file) return
    reset()
    remember(null)
    if (!allow) {
      alert('请先确认参考图使用范围。')
      return
    }
    const t = ++ticket.current
    busy(true)
    try {
      const features = await characterize(file)
      if (t === ticket.current) remember({ ...features, permission: true })
    } catch (err) {
      if (t === ticket.current) alert(err.message)
    } finally {
      if (t === ticket.current) busy(false)
    }
  }
  async function draw() {
    reset()
    const t = ++ticket.current
    busy(true)
    try {
      const prompt = clean(text)
      const series = await Promise.all(
        [0, 1, 2].map(async (variant) => {
          const sample = await generate({
            kind: current.kind,
            prompt,
            variant,
            reference: allow ? ref : null,
          })
          return { ...sample, id: current.id, workshop: site, measure: values }
        }),
      )
      if (t === ticket.current) present(series)
    } catch (err) {
      if (t === ticket.current) alert(err.message)
    } finally {
      if (t === ticket.current) busy(false)
    }
  }
  const base = drafts?.[0].visual
  return (
    <dialog className="sketch" ref={windowRef} aria-labelledby="designName" onClose={close}>
      <div className="sketchHead">
        <div>
          <small>
            {data.products[current.kind].name}　/　{values.span} mm　/　{site}
          </small>
          <h2 id="designName">画一组新纹样</h2>
        </div>
        <button aria-label="关闭画稿" onClick={() => windowRef.current.close()}>
          <X size={21} />
        </button>
      </div>
      <p>
        试试莲花、海潮、羽毛、星芒、云纹或竹叶。加上配色、线条和瓣数，看看哪一款更适合当前工位。
      </p>
      <label className="drawField">
        图样描述
        <input
          autoComplete="off"
          spellCheck="false"
          maxLength={130}
          placeholder="如：四瓣莲花，朱红色"
          value={text}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.nativeEvent.isComposing && !working) draw()
          }}
          onChange={(e) => {
            reset()
            describe(e.target.value)
          }}
          disabled={working}
        />
      </label>
      <div className="suggested">
        {examples.map((title, i) => (
          <button
            disabled={working}
            key={title}
            onClick={() => {
              reset()
              describe(title)
            }}
          >
            {['青竹', '红莲', '密云'][i]}
          </button>
        ))}
      </div>
      <details className="imageOption" ref={refBox}>
        <summary>{ref ? '已取参考色与结构' : '用自有图片试一试'}</summary>
        <p>
          读取色彩、对称度、明暗和边缘。仅限有权使用的合成图样。不要选择含人物、文字资料或客户信息的图片。
        </p>
        <label>
          <input
            type="checkbox"
            checked={allow}
            disabled={working}
            onChange={(e) => {
              reset()
              confirm(e.target.checked)
              remember(null)
            }}
          />
          我有权将这张图用于设计参考
        </label>
        {allow && (
          <input
            type="file"
            accept="image/png,image/webp,image/jpeg"
            aria-label="载入自有参考图"
            disabled={working}
            onChange={image}
          />
        )}
        {ref && (
          <div className="swatch">
            <i style={{ background: 'rgb(' + ref.rgb.join(',') + ')' }} />
            已提取 6 个数值
            <button
              disabled={working}
              onClick={() => {
                reset()
                remember(null)
                confirm(false)
              }}
            >
              移除参考图
            </button>
          </div>
        )}
      </details>
      <button className="drawNow" disabled={working} onClick={draw}>
        {working ? '正在计算…' : '生成三款并核对工艺'}
        <ArrowRight size={18} />
      </button>
      {warning && <p role="alert">{warning}</p>}
      {drafts && (
        <div className="trySet" aria-live="polite">
          <strong>
            {base.name}　/　{finishNames[base.finish]}
          </strong>
          <p>
            {base.matched || ref ? '' : '未识别主题，采用默认潮纹。'}
            {base.tones || ref ? '' : '未指定配色，使用海松青。'}点一款看立体试样及全部判据。
          </p>
          <div className="threeMotifs">
            {drafts.map((r, i) => {
              const rows = measure(data, r, values, site)
              const count = rows.filter((t) => !t.ok).length
              return (
                <button
                  key={i}
                  aria-label={'试做第 ' + (i + 1) + ' 款'}
                  onClick={() => {
                    apply(drafts, i)
                    windowRef.current.close()
                  }}
                >
                  <Art visual={r.visual} alt="" />
                  <b>{r.visual.petals} 瓣</b>
                  <small>纹距 {rows.at(-1).value.toFixed(3)}</small>
                  <span className={count ? 'limited' : ''}>
                    {count ? count + ' 项受限' : '可送审'}
                  </span>
                </button>
              )
            })}
          </div>
        </div>
      )}
      <small className="onDevice">
        文字和图片只在本页处理，关闭即清除输入。单位为毫米。试稿仍需工艺师复核。
      </small>
    </dialog>
  )
}

export function Series({ series, onPick, restore }) {
  const current = series.chosen
  return (
    <div className="strip ownStrip" aria-label="我的试稿">
      <button className="pickOld" onClick={restore}>
        <ChevronLeft size={16} />
        试样册
      </button>
      {series.rows.map((s, i) => (
        <button
          key={i}
          aria-label={'切换新稿 ' + (i + 1)}
          aria-pressed={s === current}
          onClick={() => onPick(s)}
        >
          <Art visual={s.visual} alt="" />
          <span>{s.visual.petals} 瓣</span>
        </button>
      ))}
      <a
        href={'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(current.visual.svg)}
        download="isle-pattern.svg"
        aria-label="下载试稿 SVG"
      >
        <Download size={17} />
        存图
      </a>
    </div>
  )
}
