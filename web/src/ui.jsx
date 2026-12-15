import React, { useEffect, useRef, useState } from 'react'
import { Check, CircleAlert, ChevronRight, LoaderCircle, X } from 'lucide-react'
export const time = (t) => t?.slice(5, 16).replace('T', ' ') || '—'
export const day = (t) => t?.split('T')[0] || '—'
export const money = (v) => (v / 100).toLocaleString('zh-CN', { style: 'currency', currency: 'CNY' })
export const names = { approved: '复核通过', pending: '待复核', blocked: '不可制作', revise: '待修改' }
export const dateIn = (days) =>
  new Date(Date.now() + days * 86400000 + 28800000).toISOString().slice(0, 10)

export async function request(path, { role = 'designer', method = 'GET', body, signal } = {}) {
  const result = await fetch('/api/' + path, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-Studio-Role': role },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  })
  let data
  try {
    data = await result.json()
  } catch {
    throw new Error('本地接口暂不可用')
  }
  if (!result.ok)
    throw Object.assign(new Error(data.message || '请检查输入'), {
      code: data.code,
      status: result.status,
    })
  return data
}
export function useData(path, seq, role = 'designer') {
  const [data, set] = useState({})
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    request(path, { signal: controller.signal, role })
      .then((value) => set({ path, value }))
      .catch((error) => {
        if (!controller.signal.aborted) set({ error, path })
      })
    return () => controller.abort()
  }, [path, seq, role])
  return data.path === path ? data : {}
}
export function Waiting({ error, text = '载入样本…' }) {
  return (
    <div className="waiting">
      {error ? (
        <Notice>{error.message}</Notice>
      ) : (
        <>
          <LoaderCircle size={20} className="spin" />
          {text}
        </>
      )}
    </div>
  )
}
export function Notice({ ok, children }) {
  if (!children) return null
  const Icon = ok ? Check : CircleAlert
  return (
    <div className={'notice ' + (ok ? 'ok' : '')} role={ok ? 'status' : 'alert'}>
      <Icon size={16} />
      <div>{children}</div>
    </div>
  )
}
export function Btn({ tone = 'solid', icon: Icon, children, go, className = '', ...props }) {
  const Tag = props.href ? 'a' : 'button'
  return (
    <Tag
      className={'btn ' + tone + ' ' + className}
      type={props.href ? undefined : 'button'}
      aria-label={!children ? props.title : undefined}
      {...props}
    >
      {Icon && <Icon size={17} aria-hidden />}
      {children}
      {go && <ChevronRight size={16} />}
    </Tag>
  )
}
export function Art({ visual, alt = '系列图样', ...props }) {
  const svg = typeof visual === 'string' ? visual : visual.svg
  return (
    <img
      alt={alt}
      draggable={false}
      src={'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg)}
      {...props}
    />
  )
}
export function IndexTitle({ kicker, title, children, actions }) {
  return (
    <header className="pageHeading">
      <div>
        <div className="eyebrow">{kicker}</div>
        <h1>{title}</h1>
        {children && <p>{children}</p>}
      </div>
      {actions && <div className="row wrap">{actions}</div>}
    </header>
  )
}
export function Field({ name, hint, children, className = '' }) {
  return (
    <label className={'field ' + className}>
      <span>{name}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  )
}
export function Select({ name, value, options, onChange, ...props }) {
  const rows = Array.isArray(options)
    ? options.map((x) => (Array.isArray(x) ? x : [x.id, x.name]))
    : Object.entries(options)
  return (
    <select value={value ?? ''} aria-label={name} onChange={(e) => onChange(e.target.value)} {...props}>
      {rows.map(([v, label]) => (
        <option key={v} value={v}>
          {label}
        </option>
      ))}
    </select>
  )
}
export function Switch({ value, options, onChange, name }) {
  return (
    <div className="switch" role="group" aria-label={name}>
      {Object.entries(options).map(([k, v]) => (
        <button type="button" aria-pressed={value === k} onClick={() => onChange(k)} key={k}>
          {v}
        </button>
      ))}
    </div>
  )
}
export function Pill({ value, label }) {
  return <span className={'pill ' + value}>{label || names[value] || value}</span>
}
export function Card({ title, tag, children, className = '' }) {
  return (
    <section className={'card ' + className}>
      {title && (
        <div className="cardTitle">
          <h2>{title}</h2>
          {tag}
        </div>
      )}
      {children}
    </section>
  )
}
export function History({ rows }) {
  if (!rows?.length) return <p className="quiet">还没有操作记录</p>
  return (
    <ol className="history">
      {rows.map((row) => (
        <li key={row.seq}>
          <b>{row.event}</b>
          <time dateTime={row.at}>
            {time(row.at)} · {row.role}
          </time>
          {row.data?.note && <p>{row.data.note}</p>}
        </li>
      ))}
    </ol>
  )
}
export function useAction(notify) {
  const [busy, setBusy] = useState(false)
  const lock = useRef(false)
  const [error, setError] = useState('')
  async function submit(fn, success) {
    if (lock.current) return
    setBusy(true)
    lock.current = true
    setError('')
    try {
      const val = await fn()
      if (success) notify(success)
      return val
    } catch (e) {
      setError(e.message)
      notify(e.message, false)
    } finally {
      setBusy(false)
      lock.current = false
    }
  }
  return { busy, submit, error }
}
export function Role({ app, roles, children }) {
  if (roles.includes(app.role)) return children
  const k = roles[0]
  return (
    <Btn tone="soft" onClick={() => app.setRole(k)} go>
      切换到{app.catalog.people[k]}
    </Btn>
  )
}
export function Blank({ title, children, action }) {
  return (
    <div className="blank">
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  )
}
export function Toast({ msg, clear }) {
  if (!msg?.text) return null
  return (
    <div role={msg.ok ? 'status' : 'alert'} className={'toast ' + (msg.ok ? '' : 'bad')}>
      <span>{msg.text}</span>
      <button type="button" onClick={clear} aria-label="关闭消息">
        <X size={17} />
      </button>
    </div>
  )
}

export const token = () => crypto.randomUUID()
export const input = (obj, set, key) => ({
  value: obj[key] ?? '',
  onChange: (e) => set({ ...obj, [key]: e.target.value }),
})
export function Definition({ items }) {
  return (
    <dl className="definition">
      {items.map(([a, b]) => (
        <div key={a}>
          <dt>{a}</dt>
          <dd>{b ?? '—'}</dd>
        </div>
      ))}
    </dl>
  )
}
export function Ticks({ options, value, change }) {
  return (
    <div className="ticks">
      {Object.entries(options).map(([key, title]) => (
        <label className="check" key={key}>
          <input
            type="checkbox"
            checked={value.includes(key)}
            onChange={() =>
              change(value.includes(key) ? value.filter((v) => v !== key) : [...value, key])
            }
          />
          {title}
        </label>
      ))}
    </div>
  )
}
export function AreaTabs({ options, value, select }) {
  return (
    <div className="areaTabs" role="group" aria-label="当前环节">
      {Object.entries(options).map(([k, v]) => (
        <button aria-pressed={k === value} key={k} onClick={() => select(k)}>
          {v}
        </button>
      ))}
    </div>
  )
}
