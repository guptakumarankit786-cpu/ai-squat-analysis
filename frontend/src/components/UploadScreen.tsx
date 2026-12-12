import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { rememberDuration, uploadVideo, type UploadHandle } from '../api'
import type { BarPosition } from '../types'
import { navigate } from '../useHashRoute'
import { ProgressBar } from './ui'

const MAX_MB = 100
const MAX_SECONDS = 60
const ALLOWED_EXT = ['.mp4', '.mov', '.webm', '.m4v']

// Mirrors criteria.json video_requirements.text_for_ui, split into scannable steps.
const FILMING_TIPS = [
  'Film from the side, with the camera at hip height and square to you.',
  'Keep your whole body and the end of the bar (at least the near plate) in the frame.',
  'Prop the phone up so the camera stays still, and film in good light.',
  'MP4, MOV or WebM, up to 60 seconds and 100 MB.',
]

interface Checked {
  file: File
  duration: number | null
  warning: string | null
}

/** Read a video's duration with a hidden <video>. Resolves null if the browser can't decode it. */
function readDuration(file: File): Promise<number | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const v = document.createElement('video')
    v.preload = 'metadata'
    v.muted = true
    const done = (d: number | null) => {
      URL.revokeObjectURL(url)
      v.removeAttribute('src')
      resolve(d)
    }
    const timer = window.setTimeout(() => done(null), 8000)
    v.onloadedmetadata = () => {
      window.clearTimeout(timer)
      done(Number.isFinite(v.duration) ? v.duration : null)
    }
    v.onerror = () => {
      window.clearTimeout(timer)
      done(null)
    }
    v.src = url
  })
}

async function checkFile(file: File): Promise<Checked | string> {
  const name = file.name.toLowerCase()
  const okExt = ALLOWED_EXT.some((e) => name.endsWith(e))
  const okType = file.type === '' || file.type.startsWith('video/')
  if (!okExt || !okType) return "This file type isn't supported. Choose an MP4, MOV or WebM video."
  if (file.size === 0) return 'This file is empty. Choose another video.'
  if (file.size > MAX_MB * 1024 * 1024)
    return `This video is ${(file.size / 1024 / 1024).toFixed(0)} MB. The limit is ${MAX_MB} MB, so trim or compress it first.`
  const duration = await readDuration(file)
  if (duration != null && duration > MAX_SECONDS + 0.5)
    return `This video is ${Math.round(duration)} seconds long. The limit is ${MAX_SECONDS} seconds, so trim it to just your set.`
  return {
    file,
    duration,
    warning:
      duration == null
        ? "Your browser can't preview this file, so we couldn't check its length here. The server will check it after upload."
        : null,
  }
}

export function UploadScreen() {
  const inputId = useId()
  const platesId = useId()
  const fileInput = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [checking, setChecking] = useState(false)
  const [checked, setChecked] = useState<Checked | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [plates, setPlates] = useState('')
  const [barPosition, setBarPosition] = useState<BarPosition | null>(null)
  const [uploadProgress, setUploadProgress] = useState<number | null>(null)
  const uploadRef = useRef<UploadHandle | null>(null)

  useEffect(() => () => uploadRef.current?.abort(), [])

  const accept = useCallback(async (file: File | undefined) => {
    if (!file) return
    setError(null)
    setChecked(null)
    setChecking(true)
    const res = await checkFile(file)
    setChecking(false)
    if (typeof res === 'string') setError(res)
    else setChecked(res)
  }, [])

  const platesNum = plates.trim() === '' ? null : Number(plates)
  const platesInvalid = platesNum != null && (!Number.isFinite(platesNum) || platesNum < 0 || platesNum > 1000)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!checked || platesInvalid) return
    setError(null)
    setUploadProgress(0)
    const handle = uploadVideo(checked.file, { plates_kg: platesNum, bar_position: barPosition }, setUploadProgress)
    uploadRef.current = handle
    try {
      const jobId = await handle.promise
      if (checked.duration != null) rememberDuration(jobId, checked.duration)
      navigate(`#/job/${encodeURIComponent(jobId)}`)
    } catch (err) {
      setError((err as Error).message)
      setUploadProgress(null)
    } finally {
      uploadRef.current = null
    }
  }

  const uploading = uploadProgress != null

  return (
    <form onSubmit={submit} className="space-y-6" noValidate>
      <div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Check your squat against the coaching document</h1>
        <p className="mt-2 text-slate-600">
          Upload a side-view video of a barbell squat set. You'll get feedback on each rep, with page references to the
          coaching document, and a clear note wherever the video can't show enough to judge.
        </p>
      </div>

      <section aria-labelledby="tips-h" className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
        <h2 id="tips-h" className="font-semibold">
          How to film
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-700">
          {FILMING_TIPS.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="video-h" className="space-y-2">
        <h2 id="video-h" className="font-semibold">
          1. Choose your video
        </h2>
        <label
          htmlFor={inputId}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            void accept(e.dataTransfer.files[0])
          }}
          className={`flex cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed p-8 text-center transition-colors focus-within:ring-2 focus-within:ring-blue-600 focus-within:ring-offset-2 ${
            dragging ? 'border-blue-600 bg-blue-50' : 'border-slate-300 bg-white hover:border-slate-400'
          }`}
        >
          <svg aria-hidden="true" viewBox="0 0 24 24" className="h-8 w-8 text-slate-500" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 16V4m0 0-4 4m4-4 4 4M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="font-medium text-blue-700 underline underline-offset-2">Choose a video</span>
          <span className="text-sm text-slate-600">or drag it here</span>
          <input
            ref={fileInput}
            id={inputId}
            type="file"
            accept="video/mp4,video/quicktime,video/webm,.mp4,.mov,.webm,.m4v"
            className="sr-only"
            disabled={uploading}
            onChange={(e) => void accept(e.target.files?.[0])}
          />
        </label>
        <div aria-live="polite" className="text-sm">
          {checking && <p className="text-slate-600">Checking your video…</p>}
          {checked && (
            <p className="text-slate-800">
              <span className="font-medium">{checked.file.name}</span> · {(checked.file.size / 1024 / 1024).toFixed(1)} MB
              {checked.duration != null && <> · {checked.duration.toFixed(0)} seconds</>}
            </p>
          )}
          {checked?.warning && <p className="mt-1 text-amber-800">{checked.warning}</p>}
        </div>
      </section>

      <fieldset className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
        <legend className="px-1 font-semibold">2. About this set (optional)</legend>
        <p className="text-sm text-slate-600">
          Skip these if you're not sure. They change how certain the feedback is and how it's worded, never the pass/fail
          rules.
        </p>
        <div>
          <label htmlFor={platesId} className="block font-medium">
            Plates added, total kg
          </label>
          <p id={`${platesId}-hint`} className="text-sm text-slate-600">
            Both sides together, not counting the bar. For example, two 10 kg plates = 20.
          </p>
          <input
            id={platesId}
            type="number"
            inputMode="decimal"
            min={0}
            max={1000}
            step="0.5"
            value={plates}
            onChange={(e) => setPlates(e.target.value)}
            aria-describedby={`${platesId}-hint${platesInvalid ? ` ${platesId}-err` : ''}`}
            aria-invalid={platesInvalid || undefined}
            className="mt-1 w-32 rounded-md border border-slate-400 px-3 py-2"
            placeholder="e.g. 40"
          />
          {platesInvalid && (
            <p id={`${platesId}-err`} className="mt-1 text-sm text-red-700">
              Enter a number between 0 and 1000, or leave it blank.
            </p>
          )}
        </div>
        <fieldset>
          <legend className="font-medium">Where does the bar sit on your back?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {(
              [
                ['low', 'Low, below the top of the shoulder blades'],
                ['high', 'High, on top of the traps'],
                ['unsure', 'Not sure'],
              ] as const
            ).map(([value, label]) => (
              <label
                key={value}
                className="flex cursor-pointer items-center gap-2 rounded-md border border-slate-300 px-3 py-2 has-[:checked]:border-blue-700 has-[:checked]:bg-blue-50"
              >
                <input
                  type="radio"
                  name="bar_position"
                  value={value}
                  checked={barPosition === value}
                  onChange={() => setBarPosition(value)}
                />
                {label}
              </label>
            ))}
          </div>
          {barPosition && (
            <button type="button" className="mt-2 text-sm text-blue-700 underline" onClick={() => setBarPosition(null)}>
              Clear answer
            </button>
          )}
        </fieldset>
      </fieldset>

      {error && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-red-800">
          {error}
        </p>
      )}

      {uploading ? (
        <div className="space-y-2">
          <ProgressBar value={uploadProgress} label="Uploading video" />
          <p className="text-sm text-slate-600">Uploading… {Math.round((uploadProgress ?? 0) * 100)}%</p>
          <button type="button" onClick={() => uploadRef.current?.abort()} className="text-sm text-blue-700 underline">
            Cancel upload
          </button>
        </div>
      ) : (
        <button
          type="submit"
          disabled={!checked || platesInvalid || checking}
          className="w-full rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400 sm:w-auto"
        >
          Analyse my squat
        </button>
      )}
      <p className="text-xs text-slate-500">
        Your video is sent to this app's server for analysis. Feedback is an automated estimate, not a coach's judgement.
      </p>
    </form>
  )
}
