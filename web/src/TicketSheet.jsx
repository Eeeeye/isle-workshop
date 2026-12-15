import React, { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { Printer, X, FileText } from 'lucide-react'
import { Art, Btn, day } from './ui'
import { Seal } from './Devices'
import './ticket.css'

const two = (n) => String(n).padStart(2, '0')
function WorkPaper({ row, catalog, production }) {
  const t = row.ticket
  const product = catalog.products[t.kind]
  const last = row.checks.at(-1)
  const proof =
    t.snapshot === row.snapshot && t.stamp === row.frozen.design.style.stamp && t.order === row.id
  const test = (key) =>
    !last ? '待检' : last.failed.includes(key) ? '未通过' : last.passed.includes(key) ? '已核对' : '待检'
  const meta = [
    ['订单编号', row.id],
    ['委托工位', row.frozen.agreed.workshop.name + ' · ' + t.shop + ' v' + t.revision],
    ['开单日期', day(t.issued)],
    ['最迟交付', t.due],
    ['图样编号', t.drawing],
    ['派单记录', row.assigned_to ? '已派往 ' + row.assigned_to : '尚未派发'],
  ]
  return (
    <article className="workPaper">
      <div className="slipHead">
        <div className="sealPrint">
          <Seal />
          屿造
        </div>
        <h2 id="workSheetTitle">工 艺 流 转 单</h2>
        <div className="slipAside">
          <b>演练样单</b>
          <span>现场核对联</span>
        </div>
      </div>
      <div className="slipNo">
        <span>工艺单编号　{t.id}</span>
        <span>
          订单第 {row.rev} 版　·　{production.states[row.status]}
        </span>
      </div>
      {!proof && <p role="alert">当前快照与工艺单信息不一致，请核查</p>}
      <div className="slipTitle">
        <Art visual={row.image} alt={row.frozen.title + '平面稿'} />
        <div>
          <h3>{row.frozen.title}</h3>
          <p>
            {row.quantity} 件　·　{production.modes[row.frozen.mode].label}
          </p>
          <p>图样指纹　{t.stamp}</p>
        </div>
      </div>
      <dl className="slipGrid">
        {meta.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <div className="sheetBand">
        <h3>壹　图样尺寸</h3>
        <span>单位 mm　图示无比例</span>
      </div>
      <dl className="slipDims">
        {product.specs.map((m) => (
          <div key={m.key}>
            <dt>{m.label}</dt>
            <dd>{t.measurement_mm[m.key]}</dd>
          </div>
        ))}
      </dl>
      <div className="sheetBand">
        <h3>贰　工序与成品要求</h3>
      </div>
      <ol className="slipSteps">
        {t.operations.map((v, i) => (
          <li key={i}>
            <span>{two(i + 1)}</span>
            {v}
          </li>
        ))}
      </ol>
      <p className="slipQuality">{t.grade}</p>
      <div className="sheetBand">
        <h3>叁　品控留档</h3>
        <span>
          {last ? '最近第 ' + row.checks.length + ' 轮　' + day(last.recorded) : '尚无检验记录'}
        </span>
      </div>
      <table>
        <thead>
          <tr>
            <th>项</th>
            <th>检查内容</th>
            <th>系统记录</th>
            <th>复测手记</th>
          </tr>
        </thead>
        <tbody>
          {t.checklist.map(([k, v], i) => (
            <tr key={k}>
              <td>{two(i + 1)}</td>
              <td>{v}</td>
              <td className={test(k) === '未通过' ? 'inkFail' : ''}>{test(k)}</td>
              <td />
            </tr>
          ))}
        </tbody>
      </table>
      <div className="slipSign">
        <span>工位核对</span>
        <span>品控复验</span>
        <span>交接日期</span>
      </div>
      <div className="slipEnd">
        <b>模拟工艺单，仅供核对。请勿据此生产或发货。</b>
        <span>快照　{t.snapshot}</span>
      </div>
    </article>
  )
}

// The preview contains only the current ticket. No ledger or customer messages.
export function TicketSheet({ row, app, production }) {
  const modal = useRef(),
    [open, show] = useState(false)
  useEffect(() => {
    if (open) modal.current.showModal()
  }, [open])
  if (!row.ticket) return null
  return (
    <>
      <button className="printSlip" type="button" aria-haspopup="dialog" onClick={() => show(true)}>
        <FileText size={16} aria-hidden />
        预览工艺单
      </button>
      {open &&
        createPortal(
          <dialog
            onClose={() => show(false)}
            ref={modal}
            className="sheetModal"
            aria-labelledby="workSheetTitle"
          >
            <div className="sheetTools">
              <span>A4 · 竖版</span>
              <Btn onClick={() => window.print()} icon={Printer}>
                打印样单
              </Btn>
              <button onClick={() => modal.current.close()} type="button" aria-label="关闭工艺单预览">
                <X size={21} />
              </button>
            </div>
            <WorkPaper row={row} catalog={app.catalog} production={production} />
          </dialog>,
          document.body,
        )}
    </>
  )
}
