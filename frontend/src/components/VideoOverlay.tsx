import { useEffect, useRef, useState, type RefObject } from 'react'
import type { Frames, Joint, PointStatus } from '../types'

const CHAIN: [Joint, Joint][] = [
  ['ear', 'shoulder'],
  ['shoulder', 'hip'],
  ['hip', 'knee'],
  ['knee', 'ankle'],
  ['ankle', 'heel'],
  ['heel', 'toe'],
]
const JOINT_DOTS: Joint[] = ['ear', 'shoulder', 'hip', 'knee', 'ankle', 'heel', 'toe']

const SKELETON = '#facc15' // yellow-400: visible on most gym backgrounds
const BAR = '#22d3ee' // cyan-400
const MIDFOOT = '#f472b6' // pink-400
const OUTLINE = 'rgba(0,0,0,0.75)'

function frameAt(frames: Frames, t: number): number {
  const n = frames.bar.x.length
  return Math.max(0, Math.min(n - 1, Math.round(t * frames.fps)))
}

function pt(frames: Frames, j: Joint, f: number): { x: number; y: number; s: PointStatus } | null {
  const p = frames.points[j]
  if (!p) return null
  const x = p.x[f]
  const y = p.y[f]
  const s = p.status[f]
  if (x == null || y == null || s === 'missing') return null
  return { x, y, s }
}

/** Stroke a path twice (dark outline, then colour) so it reads on light and dark video. */
function stroke(ctx: CanvasRenderingContext2D, color: string, width: number, dashed: boolean, alpha: number) {
  ctx.setLineDash(dashed ? [width * 2.2, width * 1.8] : [])
  ctx.globalAlpha = alpha
  ctx.strokeStyle = OUTLINE
  ctx.lineWidth = width + 2.5
  ctx.stroke()
  ctx.strokeStyle = color
  ctx.lineWidth = width
  ctx.stroke()
  ctx.globalAlpha = 1
  ctx.setLineDash([])
}

function draw(canvas: HTMLCanvasElement, video: HTMLVideoElement, frames: Frames) {
  const dpr = window.devicePixelRatio || 1
  const cw = canvas.clientWidth
  const ch = canvas.clientHeight
  if (canvas.width !== Math.round(cw * dpr) || canvas.height !== Math.round(ch * dpr)) {
    canvas.width = Math.round(cw * dpr)
    canvas.height = Math.round(ch * dpr)
  }
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.clearRect(0, 0, canvas.width, canvas.height)

  // Map video pixels -> displayed pixels, honouring object-contain letterboxing.
  const vw = frames.width
  const vh = frames.height
  const scale = Math.min(cw / vw, ch / vh)
  const ox = (cw - vw * scale) / 2
  const oy = (ch - vh * scale) / 2
  ctx.setTransform(dpr * scale, 0, 0, dpr * scale, dpr * ox, dpr * oy)
  const px = 1 / scale // one CSS pixel in video units
  const lw = 3 * px

  const f = frameAt(frames, video.currentTime)
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'

  // Bar path: whole path faint, broken at missing frames.
  const bar = frames.bar
  ctx.beginPath()
  let open = false
  for (let i = 0; i < bar.x.length; i++) {
    const x = bar.x[i]
    const y = bar.y[i]
    if (x == null || y == null || bar.status[i] === 'missing') {
      open = false
      continue
    }
    if (open) ctx.lineTo(x, y)
    else ctx.moveTo(x, y)
    open = true
  }
  stroke(ctx, BAR, 2 * px, false, 0.45)

  // Midfoot vertical line.
  const heel = pt(frames, 'heel', f)
  const toe = pt(frames, 'toe', f)
  if (heel && toe) {
    const mx = (heel.x + toe.x) / 2
    ctx.beginPath()
    ctx.moveTo(mx, 0)
    ctx.lineTo(mx, vh)
    const estimated = heel.s !== 'observed' || toe.s !== 'observed'
    stroke(ctx, MIDFOOT, 2 * px, true, estimated ? 0.5 : 0.9)
  }

  // Skeleton.
  for (const [a, b] of CHAIN) {
    const p = pt(frames, a, f)
    const q = pt(frames, b, f)
    if (!p || !q) continue
    const estimated = p.s !== 'observed' || q.s !== 'observed'
    ctx.beginPath()
    ctx.moveTo(p.x, p.y)
    ctx.lineTo(q.x, q.y)
    stroke(ctx, SKELETON, lw, estimated, estimated ? 0.55 : 1)
  }
  for (const j of JOINT_DOTS) {
    const p = pt(frames, j, f)
    if (!p) continue
    ctx.beginPath()
    ctx.arc(p.x, p.y, 4.5 * px, 0, Math.PI * 2)
    ctx.globalAlpha = p.s === 'observed' ? 1 : 0.6
    ctx.fillStyle = p.s === 'observed' ? SKELETON : 'rgba(0,0,0,0.4)'
    ctx.fill()
    ctx.lineWidth = 1.5 * px
    ctx.strokeStyle = p.s === 'observed' ? OUTLINE : SKELETON
    ctx.stroke()
    ctx.globalAlpha = 1
  }

  // Current bar position: filled when tracked, hollow when estimated / proxy.
  const bx = bar.x[f]
  const by = bar.y[f]
  const bs = bar.status[f]
  if (bx != null && by != null && bs !== 'missing') {
    ctx.beginPath()
    ctx.arc(bx, by, 8 * px, 0, Math.PI * 2)
    ctx.lineWidth = 3 * px
    ctx.strokeStyle = OUTLINE
    ctx.stroke()
    if (bs === 'tracked') {
      ctx.fillStyle = BAR
      ctx.fill()
    } else {
      ctx.setLineDash([3 * px, 3 * px])
      ctx.strokeStyle = BAR
      ctx.lineWidth = 2.5 * px
      ctx.stroke()
      ctx.setLineDash([])
    }
  }
}

interface Props {
  src: string
  frames: Frames | null
  videoRef: RefObject<HTMLVideoElement | null>
  onTime?: (t: number) => void
}

export function VideoOverlay({ src, frames, videoRef, onTime }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [showOverlay, setShowOverlay] = useState(true)
  const [videoError, setVideoError] = useState(false)

  useEffect(() => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas || !frames || !showOverlay) return
    let raf = 0
    let lastKey = ''
    const tick = () => {
      const key = `${video.currentTime}|${canvas.clientWidth}x${canvas.clientHeight}`
      if (key !== lastKey) {
        lastKey = key
        draw(canvas, video, frames)
      }
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(raf)
      canvas.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height)
    }
  }, [frames, showOverlay, videoRef])

  const step = (dir: 1 | -1) => {
    const v = videoRef.current
    if (!v || !frames) return
    v.pause()
    v.currentTime = Math.max(0, (frameAt(frames, v.currentTime) + dir) / frames.fps)
  }

  return (
    <div className="space-y-2">
      <div className="relative mx-auto w-fit max-w-full overflow-hidden rounded-xl bg-black">
        <video
          ref={videoRef}
          src={src}
          controls
          playsInline
          preload="auto"
          onTimeUpdate={(e) => onTime?.(e.currentTarget.currentTime)}
          onSeeked={(e) => onTime?.(e.currentTarget.currentTime)}
          onError={() => setVideoError(true)}
          className="block max-h-[70vh] w-auto max-w-full"
          aria-label="Your squat video"
        />
        <canvas
          ref={canvasRef}
          aria-hidden="true"
          className={`pointer-events-none absolute inset-0 h-full w-full ${showOverlay ? '' : 'hidden'}`}
        />
      </div>
      {videoError && (
        <p role="alert" className="text-sm text-red-800">
          The video couldn't be loaded. The written feedback below is still valid.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
        <label className="inline-flex cursor-pointer items-center gap-2">
          <input type="checkbox" checked={showOverlay} onChange={(e) => setShowOverlay(e.target.checked)} className="h-4 w-4" />
          Show tracking overlay
        </label>
        <span className="inline-flex gap-1">
          <button type="button" onClick={() => step(-1)} className="min-h-11 rounded border border-slate-300 bg-white px-3 py-2 hover:bg-slate-50">
            ◀ Previous frame
          </button>
          <button type="button" onClick={() => step(1)} className="min-h-11 rounded border border-slate-300 bg-white px-3 py-2 hover:bg-slate-50">
            Next frame ▶
          </button>
        </span>
      </div>
      {showOverlay && frames && <OverlayLegend />}
    </div>
  )
}

function OverlayLegend() {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-700" aria-label="Overlay key">
      <li className="inline-flex items-center gap-1.5">
        <svg aria-hidden="true" width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="#000" strokeWidth="5" /><line x1="1" y1="4" x2="25" y2="4" stroke={SKELETON} strokeWidth="3" /></svg>
        Body, clearly visible
      </li>
      <li className="inline-flex items-center gap-1.5">
        <svg aria-hidden="true" width="26" height="8" opacity="0.6"><line x1="1" y1="4" x2="25" y2="4" stroke={SKELETON} strokeWidth="3" strokeDasharray="6 4" /></svg>
        Body, estimated (partly hidden)
      </li>
      <li className="inline-flex items-center gap-1.5">
        <svg aria-hidden="true" width="14" height="14"><circle cx="7" cy="7" r="5" fill={BAR} stroke="#000" strokeWidth="1.5" /></svg>
        Bar (faint line = its full path)
      </li>
      <li className="inline-flex items-center gap-1.5">
        <svg aria-hidden="true" width="10" height="16"><line x1="5" y1="1" x2="5" y2="15" stroke={MIDFOOT} strokeWidth="2" strokeDasharray="4 3" /></svg>
        Midfoot
      </li>
    </ul>
  )
}
