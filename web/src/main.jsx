import React, { useState, useEffect, useRef } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { createRoot } from 'react-dom/client'
import { Seal } from './Devices'
import { Bench, Review, Equipment, initial } from './Bench'
import { Toast, Waiting, request, Select } from './ui'
import { Library } from './Library'
import { Production } from './Production'
import './theme.css'
import './shop.css'
import './desk.css'
import { Desk } from './Desk'

import './studio.css'
import './archive.css'
import { Cinema } from './Cinema'
import './cinema.css'
import { Festival } from './Festival'
import './festival.css'
const pages = {
  studio: ['创意工作台', Bench],
  library: ['纹样库', Library],
  review: ['工艺复核', Review],
  production: ['制造订单', Production],
  desk: ['企业服务', Desk],
  cinema: ['海上剧场', Cinema],
  festival: ['共创赛事', Festival],
  rules: ['工位规则', Equipment],
}
function read() {
  const k = location.hash.slice(1)
  return Object.hasOwn(pages, k) ? k : 'studio'
}
function Navigation({ page, clear }) {
  const nav = useRef(null)
  const [edges, setEdges] = useState(0)
  function sync() {
    const el = nav.current
    const end = el.scrollWidth - el.clientWidth
    setEdges((el.scrollLeft > 1 ? 1 : 0) | (el.scrollLeft < end - 1 ? 2 : 0))
  }
  function move(step) {
    const el = nav.current
    el.scrollLeft += step * Math.max(100, el.clientWidth - 88)
    sync()
  }
  function show(link) {
    const el = nav.current
    const x = link.offsetLeft - el.scrollLeft
    if (x < 38) el.scrollLeft = link.offsetLeft - 38
    else if (x + link.offsetWidth > el.clientWidth - 38)
      el.scrollLeft = link.offsetLeft + link.offsetWidth - el.clientWidth + 38
    sync()
  }
  useEffect(() => {
    const el = nav.current
    const fit = () => show(el.querySelector('[aria-current]'))
    fit()
    const observer = new ResizeObserver(fit)
    observer.observe(el)
    return () => observer.disconnect()
  }, [page])
  return (
    <div className="navFlow">
      <button
        type="button"
        hidden={!(edges & 1)}
        className="railPrev"
        aria-label="上一组栏目"
        onClick={() => move(-1)}
      >
        <ChevronLeft size={16} aria-hidden />
      </button>
      <nav ref={nav} aria-label="工作区" onScroll={sync}>
        {Object.entries(pages).map(([k, [name]]) => (
          <a
            key={k}
            onClick={clear}
            onFocus={(event) => show(event.currentTarget)}
            aria-current={page === k ? 'page' : undefined}
            href={'#' + k}
          >
            {name}
          </a>
        ))}
      </nav>
      <button
        type="button"
        hidden={!(edges & 2)}
        className="railNext"
        aria-label="下一组栏目"
        onClick={() => move(1)}
      >
        <ChevronRight size={16} aria-hidden />
      </button>
    </div>
  )
}
function Workspace({ initialCatalog }) {
  const [catalog, setCatalog] = useState(initialCatalog)
  const [role, setRole] = useState('designer')
  const [page, switchPage] = useState(read)
  const [seq, setSeq] = useState(0)
  const [focus, select] = useState({})
  const [msg, setMsg] = useState(null)
  const [draft, setDraft] = useState(() => initial(initialCatalog))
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
          <a className="brand" href="#studio" aria-label="屿造首页" onClick={() => setMsg(null)}>
            <Seal />
            <span>屿造</span>
          </a>
          <Navigation page={page} clear={() => setMsg(null)} />
          <div className="identity">
            <span>演练身份</span>
            <Select name="演练身份" options={catalog.people} value={role} onChange={setRole} />
          </div>
        </div>
      </header>
      <main
        className={
          page === 'studio' ? 'studioPage' : page === 'cinema' ? 'filmPage' : 'container workPage'
        }
        data-screen={page}
      >
        <Current app={app} />
      </main>
      <footer className="container">
        <span>屿造 · 本地演练</span>
        <span>虚构工位与合成样本，仅供评估。请勿填写个人资料。</span>
        <a href="/dist/THIRD-PARTY.txt" target="_blank" rel="noreferrer">
          依赖许可 ↗
        </a>
        <a href="/assets/studio/OFL.txt" target="_blank" rel="noreferrer">
          字库许可 ↗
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
