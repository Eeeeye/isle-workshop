import React, { useState, useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  UserRound,
  Store,
  Feather,
  ClipboardCheck,
  SlidersHorizontal,
  Shapes,
  PackageCheck,
} from 'lucide-react'
import { Bench, Review, Equipment, initial } from './Bench'
import { Toast, Waiting, request, Select } from './ui'
import { Library } from './Library'
import { Production } from './Production'
import './theme.css'
import './shop.css'
import './desk.css'
import { Desk } from './Desk'

const pages = {
  studio: ['创意工作台', Bench, Feather],
  library: ['纹样库', Library, Shapes],
  review: ['工艺复核', Review, ClipboardCheck],
  production: ['制造订单', Production, PackageCheck],
  desk: ['企业服务', Desk, Store],
  rules: ['工位规则', Equipment, SlidersHorizontal],
}
function Seal() {
  return (
    <svg aria-hidden width="38" height="38" viewBox="0 0 48 48" fill="none">
      <path
        d="M24 1.6C34 3 45 13 46.4 24 45 35 34 45 24 46.4 14 45 3 35 1.6 24 3 13 14 3 24 1.6Z"
        fill="currentColor"
      />
      <g stroke="#f2dfb9" strokeWidth="1.45" strokeLinecap="round" strokeLinejoin="round">
        {[0, 90, 180, 270].map((a) => (
          <path
            key={a}
            transform={'rotate(' + a + ' 24 24)'}
            d="M24 8 C20 13 19.5 15.5 24 22 C28.5 15.5 28 13 24 8Z M26.5 21.5 Q28 13 35 13 Q35 20 26.5 21.5Z"
          />
        ))}
      </g>
    </svg>
  )
}
function read() {
  const k = location.hash.slice(1)
  return Object.hasOwn(pages, k) ? k : 'studio'
}
function Workspace({ initialCatalog }) {
  const [catalog, setCatalog] = useState(initialCatalog)
  const [role, setRole] = useState('designer')
  const [page, switchPage] = useState(read)
  const [seq, setSeq] = useState(0)
  const [focus, select] = useState({})
  const [msg, setMsg] = useState(null)
  const [draft, setDraft] = useState(() => initial(initialCatalog))
  const nav = useRef(null)
  function notify(text, ok = true) {
    setMsg({ text, ok })
  }
  function refresh() {
    setSeq((s) => s + 1)
  }
  useEffect(() => {
    if (!seq) return
    const c = new AbortController()
    request('catalog', { signal: c.signal })
      .then(setCatalog)
      .catch((e) => {
        if (!c.signal.aborted) notify(e.message, false)
      })
    return () => c.abort()
  }, [seq])
  useEffect(() => {
    if (!msg) return
    const id = setTimeout(() => setMsg(null), 4800)
    return () => clearTimeout(id)
  }, [msg])
  useEffect(() => {
    function handle() {
      switchPage(read())
      refresh()
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', handle)
    return () => window.removeEventListener('hashchange', handle)
  }, [])
  useEffect(() => {
    const current = nav.current.querySelector('[aria-current]')
    if (current && nav.current.scrollWidth > nav.current.clientWidth)
      nav.current.scrollLeft = current.offsetLeft - nav.current.offsetLeft - 12
    document.title = pages[page][0] + ' · 屿造'
  }, [page])
  function go(key, next = {}) {
    if (key !== page) setMsg(null)
    select((prev) => ({ ...prev, ...next }))
    switchPage(key)
    if (location.hash !== '#' + key) location.hash = key
    else refresh()
    window.scrollTo({ top: 0 })
  }
  const Current = pages[page][1]
  const app = {
    page,
    go,
    focus,
    select,
    catalog,
    refresh,
    seq,
    notify,
    role,
    setRole,
    draft,
    setDraft,
    showDesign: (id) => go('review', { design: id }),
  }
  return (
    <>
      <header className="top">
        <div className="container topInner">
          <a className="brand" href="#studio" aria-label="屿造首页">
            <Seal />
            <span>
              屿造<small>ISLE ATELIER</small>
            </span>
          </a>
          <nav ref={nav} aria-label="工作区">
            {Object.entries(pages).map(([k, [name, , Icon]]) => (
              <a key={k} aria-current={page === k ? 'page' : undefined} href={'#' + k}>
                <Icon size={16} aria-hidden />
                {name}
              </a>
            ))}
          </nav>
          <div className="smallNav">
            <label>
              工作区
              <Select
                name="工作区导航"
                options={Object.entries(pages).map(([k, v]) => [k, v[0]])}
                value={page}
                onChange={(key) => go(key)}
              />
            </label>
          </div>
          <div className="identity">
            <UserRound size={16} aria-hidden />
            <Select name="演练身份" options={catalog.people} value={role} onChange={setRole} />
          </div>
        </div>
      </header>
      <main className="container">
        <Current app={app} />
      </main>
      <footer className="container">
        <span>屿造 · 本地演练</span>
        <span>虚构工位与合成样本，仅供评估。请勿填写个人资料。</span>
        <a href="/dist/THIRD-PARTY.txt" target="_blank" rel="noreferrer">
          依赖许可 ↗
        </a>
        <a href="/openapi.json" target="_blank" rel="noreferrer">
          接口清单 ↗
        </a>
      </footer>
      <Toast msg={msg} clear={() => setMsg(null)} />
    </>
  )
}
function Root() {
  const [data, setData] = useState({})
  useEffect(() => {
    request('catalog')
      .then((catalog) => setData({ catalog }))
      .catch((error) => setData({ error }))
  }, [])
  return data.catalog ? <Workspace initialCatalog={data.catalog} /> : <Waiting error={data.error} />
}
createRoot(document.getElementById('root')).render(<Root />)
