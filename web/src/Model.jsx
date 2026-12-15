import React, { useEffect, useRef, useState } from 'react'
import * as T from 'three'
import { Minus, Plus, RotateCcw, Box, ScanLine, MoveHorizontal, Maximize, Minimize } from 'lucide-react'
import { studio, compose, release } from './objects'
import { Art, Btn } from './ui'
import { Seal } from './Devices'

function screen(el) {
  const renderer = new T.WebGLRenderer({
    canvas: el,
    alpha: true,
    antialias: true,
    powerPreference: 'low-power',
  })
  renderer.setClearColor(0, 0)
  renderer.setPixelRatio(Math.min(Math.max(1.4, window.devicePixelRatio || 1), 1.8))
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 0.74
  renderer.outputColorSpace = T.SRGBColorSpace
  const room = studio(renderer),
    scene = new T.Scene()
  scene.environment = room.texture
  const camera = new T.PerspectiveCamera(31, 1, 0.1, 28)
  const key = new T.DirectionalLight(0xfff8eb, 1.67)
  key.position.set(-3.6, 5.7, 5.1)
  scene.add(key)
  const fill = new T.DirectionalLight(0xcceaff, 0.57)
  fill.position.set(4.9, -1.9, 3.15)
  scene.add(fill)
  const rim = new T.DirectionalLight(0xffd593, 1.87)
  rim.position.set(2, 2, -1.21)
  scene.add(rim)
  let model,
    frame = 0,
    kind,
    zoom = 1,
    lastWidth = -1,
    lastHeight = -1
  function render() {
    frame = 0
    if (!model || el.clientWidth === 0 || el.clientHeight === 0) return
    const w = el.clientWidth,
      h = el.clientHeight
    if (w !== lastWidth || h !== lastHeight) {
      renderer.setSize(w, h, false)
      lastWidth = w
      lastHeight = h
    }
    camera.aspect = w / h
    camera.position.z = (kind === 'case' ? 8.08 : 6.15) / zoom / Math.min(1, camera.aspect)
    if (camera.aspect < 1.08) camera.position.z *= 1.08
    camera.updateProjectionMatrix()
    renderer.render(scene, camera)
    el.dataset.drawn = 'yes'
  }
  function paint() {
    if (!frame) frame = requestAnimationFrame(render)
  }
  function reset() {
    if (!model) return
    zoom = 1
    if (kind === 'case') {
      model.rotation.set(-0.736, -0.093, -0.513, 'YXZ')
      model.position.set(0.008, 0.136, 0)
    } else {
      model.rotation.set(-0.116, -0.394, -0.116, 'YXZ')
      model.position.set(0.065, -0.096, 0)
    }
    paint()
  }
  const observer = new ResizeObserver(paint)
  observer.observe(el)
  return {
    update(idea, measures) {
      const first = kind !== idea.kind
      const next = compose(idea, measures)
      if (model) {
        next.position.copy(model.position)
        next.rotation.copy(model.rotation)
        scene.remove(model)
        release(model)
      }
      model = next
      scene.add(model)
      kind = idea.kind
      if (first) reset()
      paint()
    },
    rotate(x, y) {
      if (!model) return
      model.rotation.y += x / 125
      model.rotation.x = Math.max(-1.58, Math.min(1.58, model.rotation.x + y / 138))
      paint()
    },
    zoom(v) {
      zoom = Math.max(0.69, Math.min(1.84, zoom + v))
      paint()
    },
    reset,
    paint,
    destroy() {
      observer.disconnect()
      if (frame) cancelAnimationFrame(frame)
      if (model) release(model)
      room.dispose()
      renderer.dispose()
    },
  }
}

export function Model({ visual, measures, product }) {
  const frame = useRef(null)
  const [enlarged, expand] = useState(false)
  useEffect(() => {
    const sync = () => expand(document.fullscreenElement === frame.current)
    document.addEventListener('fullscreenchange', sync)
    return () => document.removeEventListener('fullscreenchange', sync)
  }, [])
  const fullscreen = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await frame.current?.requestFullscreen()
    } catch {
      canvas.current?.focus()
    }
  }
  const canvas = useRef(null),
    display = useRef(null),
    drag = useRef(null)
  const [flat, setFlat] = useState(false),
    [fallback, setFallback] = useState(false)
  useEffect(() => {
    const el = canvas.current
    function unavailable() {
      setFallback(true)
    }
    el.addEventListener('webglcontextlost', unavailable)
    try {
      if (!el.getContext('webgl2', { alpha: true, antialias: true, powerPreference: 'low-power' }))
        unavailable()
      else display.current = screen(el)
    } catch {
      unavailable()
    }
    return () => {
      el.removeEventListener('webglcontextlost', unavailable)
      display.current?.destroy()
      display.current = null
    }
  }, [])
  useEffect(() => {
    if (visual && !fallback) display.current?.update(visual, measures)
  }, [visual, measures, fallback])
  const art = flat || fallback
  const rotate = (e) => {
    const prev = drag.current
    if (!prev || prev.id !== e.pointerId) return
    display.current?.rotate(e.clientX - prev.x, e.clientY - prev.y)
    drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId }
  }
  function key(e) {
    const change = { ArrowLeft: [-19, 0], ArrowRight: [19, 0], ArrowDown: [0, 19], ArrowUp: [0, -19] }[
      e.key
    ]
    if (change) {
      e.preventDefault()
      display.current?.rotate(...change)
    }
    if (e.key === 'Home') display.current?.reset()
  }
  return (
    <figure ref={frame} className={'display ' + (art ? 'is-flat ' : '') + visual.kind}>
      <div className="inscription">
        <h1 aria-label={visual.name} key={visual.name}>
          {visual.name.split(' · ')[0]}
        </h1>
        <p>
          {visual.name.split(' · ')[1]}
          <i />
          {product.name}
        </p>
        <Seal />
      </div>
      <div className="frameText">
        <span>{product.caption}</span>
        <span className="mm">
          {product.size} {measures.span} <small>mm</small>
        </span>
      </div>
      <canvas
        ref={canvas}
        aria-label="材质预览，拖动或用方向键旋转，Home 复位"
        tabIndex={art ? -1 : 0}
        aria-hidden={art}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          drag.current = { x: e.clientX, y: e.clientY, id: e.pointerId }
        }}
        onPointerMove={rotate}
        onPointerUp={() => (drag.current = null)}
        onLostPointerCapture={() => (drag.current = null)}
        onPointerCancel={() => (drag.current = null)}
        onKeyDown={key}
      />
      {art && (
        <div className="projection">
          <Art visual={visual} alt={visual.name} />
        </div>
      )}
      <figcaption className="figActions">
        <div>
          {fallback ? (
            <span>设备使用平面预览</span>
          ) : (
            <Btn tone="glass" icon={art ? Box : ScanLine} onClick={() => setFlat(!flat)}>
              {art ? '立体预览' : '纹样平面图'}
            </Btn>
          )}
        </div>
        {!art && (
          <span className="rotateHint">
            <MoveHorizontal size={17} aria-hidden /> 拖动旋转
          </span>
        )}
        <div className="zoom">
          {!art && (
            <>
              <Btn tone="glyph" title="缩小" icon={Minus} onClick={() => display.current.zoom(-0.115)} />
              <Btn tone="glyph" title="放大" icon={Plus} onClick={() => display.current.zoom(0.115)} />
              <Btn tone="glyph" title="复位" icon={RotateCcw} onClick={() => display.current.reset()} />
            </>
          )}
          {document.fullscreenEnabled && (
            <Btn
              tone="glyph"
              title={enlarged ? '退出全屏' : '全屏预览'}
              icon={enlarged ? Minimize : Maximize}
              onClick={fullscreen}
            />
          )}
        </div>
      </figcaption>
    </figure>
  )
}
