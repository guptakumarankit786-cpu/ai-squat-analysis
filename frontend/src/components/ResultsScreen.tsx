import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { canReassess, getFrames, getReport, reassess, videoUrl } from '../api'
import { pages, seconds } from '../format'
import type { BarPosition, Finding, Frames, Report } from '../types'
import { FindingCard } from './FindingCard'
import { VideoOverlay } from './VideoOverlay'
import { ErrorNote, Spinner, Tag } from './ui'

const findingKey = (f: Finding) => `${f.rep}-${f.criterion}`

const ADVICE_LABEL: Record<string, string> = {
  hold: 'Hold this weight for now',
  add: 'The rule allows adding weight',
  increase: 'The rule allows adding weight',
  cannot_advise: "Can't advise on weight from this video",
}

export function ResultsScreen({ jobId }: { jobId: string }) {
  const [report, setReport] = useState<Report | null>(null)
  const [frames, setFrames] = useState<Frames | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [framesError, setFramesError] = useState(false)
  const [repIdx, setRepIdx] = useState(0)
  const [activeKey, setActiveKey] = useState<string | null>(null)
  const videoRef = useRef<HTMLVideoElement>(null)

  useEffect(() => {
    const ctrl = new AbortController()
    getReport(jobId, ctrl.signal)
      .then(setReport)
      .catch((e: Error) => e.name !== 'AbortError' && setError(e.message))
    getFrames(jobId, ctrl.signal)
      .then(setFrames)
      .catch((e: Error) => e.name !== 'AbortError' && setFramesError(true))
    return () => ctrl.abort()
  }, [jobId])

  const seek = useCallback((t: number, key?: string) => {
    const v = videoRef.current
    if (!v) return
    v.pause()
    v.currentTime = t
    if (key) setActiveKey(key)
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    v.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' })
  }, [])

  if (error) {
    return (
      <ErrorNote>
        <h1 className="text-lg font-semibold">We couldn't load the results</h1>
        <p className="mt-1">{error}</p>
      </ErrorNote>
    )
  }
  if (!report) return <Spinner label="Loading results…" />

  const reps = report.reps
  const repPos = Math.max(0, Math.min(repIdx, reps.length - 1))
  const rep = reps[repPos]
  const { counts } = report.summary

  return (
    <div className="space-y-6">
      <header className="space-y-3">
        <h1 className="text-2xl font-semibold tracking-tight">Your squat feedback</h1>
        <p className="text-lg text-slate-800">{report.summary.headline}</p>
        <ul className="flex flex-wrap gap-2 text-sm" aria-label="Totals across all reps">
          <li><Tag tone="slate">✓ {counts.meets} meet the standard</Tag></li>
          <li><Tag tone="slate">✗ {counts.does_not_meet} don't meet the standard</Tag></li>
          <li><Tag tone="slate">? {counts.cannot_assess} can't be judged from this video</Tag></li>
        </ul>
        {!report.validation.passed && (
          <div role="alert" className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
            <p className="font-semibold">This report failed some of the app's own consistency checks, so treat it with extra caution.</p>
            <ul className="mt-1 list-disc pl-5">
              {report.validation.errors.map((e) => (
                <li key={e}>{e}</li>
              ))}
            </ul>
          </div>
        )}
        {report.progression && (
          <section aria-labelledby="prog-h" className="rounded-xl border border-slate-200 bg-white p-4">
            <h2 id="prog-h" className="font-semibold">
              Should you add weight? {ADVICE_LABEL[report.progression.advice] && <span className="font-normal text-slate-700">· {ADVICE_LABEL[report.progression.advice]}</span>}
            </h2>
            <p className="mt-1 text-slate-800">
              <span className="font-medium">Based on the coaching document's rules: </span>
              {report.progression.text}
            </p>
            <p className="mt-1 text-sm text-slate-600">
              This applies the document's progression rules to what the app could measure. The decision is yours.
            </p>
          </section>
        )}
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
        <div className="lg:sticky lg:top-4 lg:self-start">
          <VideoOverlay src={videoUrl(jobId)} frames={frames} videoRef={videoRef} />
          {framesError && (
            <p className="mt-2 text-sm text-amber-800">The tracking overlay couldn't be loaded; the video and feedback are unaffected.</p>
          )}
        </div>

        <div className="space-y-4">
          {reps.length > 0 ? (
            <>
              <RepTabs count={reps.length} current={repPos} onChange={setRepIdx} labels={reps.map((r) => `Rep ${r.rep}`)} />
              <div role="tabpanel" id={`rep-panel-${repPos + 1}`} aria-labelledby={`rep-tab-${repPos + 1}`} className="space-y-3">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-slate-700">
                  <span>
                    {seconds(rep.start_s)} to {seconds(rep.end_s)}
                    {!rep.complete && ' · incomplete rep'}
                  </span>
                  <button type="button" onClick={() => seek(rep.bottom_s)} className="text-blue-800 underline">
                    Show the bottom of this rep ({seconds(rep.bottom_s, 2)})
                  </button>
                </div>
                <GateNote gate={rep.gate} />
                {rep.findings.map((f) => (
                  <FindingCard key={findingKey(f)} finding={f} active={activeKey === findingKey(f)} onSeek={(t) => seek(t, findingKey(f))} />
                ))}
              </div>
            </>
          ) : (
            <NoReps candidates={report.rejected_rep_candidates} />
          )}
        </div>
      </div>

      {report.not_assessable_side_view.length > 0 && (
        <section aria-labelledby="na-h" className="rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
          <h2 id="na-h" className="font-semibold">
            What a side view can't show
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            The coaching document covers these too, but they can't be judged from this camera angle. Ask a coach or film from
            the front to check them.
          </p>
          <ul className="mt-3 divide-y divide-slate-100">
            {report.not_assessable_side_view.map((n) => (
              <li key={n.name} className="py-2">
                <span className="font-medium">{n.name}</span>
                <span className="text-slate-600">: {n.why}</span>{' '}
                <span className="text-xs text-slate-500">(Coaching document {pages(n.pages)})</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <InputsPanel jobId={jobId} report={report} onReport={setReport} />

      <p className="text-xs text-slate-500">
        Rules version {report.skill_version}
        {report.generated_at && <> · checked {new Date(report.generated_at).toLocaleString()}</>} ·{' '}
        <a href="#/rules" className="underline">
          See all the rules the app applies
        </a>
      </p>
    </div>
  )
}

function RepTabs({ count, current, onChange, labels }: { count: number; current: number; onChange: (i: number) => void; labels: string[] }) {
  const refs = useRef<(HTMLButtonElement | null)[]>([])
  const focus = (i: number) => {
    const n = (i + count) % count
    onChange(n)
    refs.current[n]?.focus()
  }
  return (
    <div role="tablist" aria-label="Reps" className="flex gap-1 overflow-x-auto border-b border-slate-200">
      {labels.map((label, i) => (
        <button
          key={label}
          ref={(el) => {
            refs.current[i] = el
          }}
          role="tab"
          id={`rep-tab-${i + 1}`}
          aria-selected={i === current}
          aria-controls={`rep-panel-${i + 1}`}
          tabIndex={i === current ? 0 : -1}
          onClick={() => onChange(i)}
          onKeyDown={(e) => {
            if (e.key === 'ArrowRight') focus(i + 1)
            else if (e.key === 'ArrowLeft') focus(i - 1)
          }}
          className={`-mb-px whitespace-nowrap border-b-2 px-4 py-2 font-medium ${
            i === current ? 'border-blue-700 text-blue-800' : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  )
}

function describeUnknown(x: unknown): string | null {
  if (x == null) return null
  if (typeof x === 'string') return x
  if (typeof x === 'object') {
    const o = x as Record<string, unknown>
    for (const k of ['reason', 'message', 'text', 'why']) if (typeof o[k] === 'string') return o[k] as string
    if (Array.isArray(o.reasons)) return o.reasons.filter((r) => typeof r === 'string').join(' ')
  }
  return JSON.stringify(x)
}

function GateNote({ gate }: { gate: unknown }) {
  const text = describeUnknown(gate)
  if (!text) return null
  return (
    <p className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
      <span className="font-semibold">Note on this rep: </span>
      {text}
    </p>
  )
}

function NoReps({ candidates }: { candidates: unknown[] }) {
  return (
    <section aria-labelledby="norep-h" className="rounded-xl border border-amber-300 bg-amber-50 p-4">
      <h2 id="norep-h" className="font-semibold text-amber-950">
        No complete reps could be checked
      </h2>
      <p className="mt-1 text-amber-950">
        The app couldn't find a rep it could measure reliably, so it isn't giving feedback rather than guessing. Try filming
        again following the tips on the upload page.
      </p>
      {candidates.length > 0 && (
        <>
          <h3 className="mt-3 font-medium text-amber-950">Movements the app looked at and why it skipped them</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-amber-950">
            {candidates.map((c, i) => {
              const o = (c ?? {}) as Record<string, unknown>
              const range =
                typeof o.start_s === 'number' && typeof o.end_s === 'number' ? `${seconds(o.start_s)} to ${seconds(o.end_s)}: ` : ''
              // Candidates have no stable id; index is fine because this list never reorders.
              return <li key={i}>{range}{describeUnknown(c)}</li>
            })}
          </ul>
        </>
      )}
      <a href="#/" className="mt-3 inline-block font-medium text-amber-950 underline">
        Upload another video
      </a>
    </section>
  )
}

function InputsPanel({ jobId, report, onReport }: { jobId: string; report: Report; onReport: (r: Report) => void }) {
  const platesId = useId()
  const barId = useId()
  const initial = report.user_inputs ?? { plates_kg: null, bar_position: null }
  const [plates, setPlates] = useState(initial.plates_kg == null ? '' : String(initial.plates_kg))
  const [bar, setBar] = useState<BarPosition | ''>(initial.bar_position ?? '')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const enabled = canReassess(jobId)

  const platesNum = plates.trim() === '' ? null : Number(plates)
  const invalid = platesNum != null && (!Number.isFinite(platesNum) || platesNum < 0 || platesNum > 1000)

  async function run(e: React.FormEvent) {
    e.preventDefault()
    if (invalid) return
    setBusy(true)
    setMsg(null)
    try {
      const r = await reassess(jobId, { plates_kg: platesNum, bar_position: bar === '' ? null : bar })
      onReport(r)
      setMsg({ ok: true, text: `Re-checked with rules version ${r.skill_version}. The feedback above is updated.` })
    } catch (err) {
      setMsg({ ok: false, text: (err as Error).message })
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={run} aria-labelledby="inputs-h" className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 sm:p-5">
      <h2 id="inputs-h" className="font-semibold">
        Your answers
      </h2>
      <p className="text-sm text-slate-600">
        Change your answers or pick up updated rules without re-uploading. The video isn't processed again.
      </p>
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <label htmlFor={platesId} className="block text-sm font-medium">
            Plates added, total kg
          </label>
          <input
            id={platesId}
            type="number"
            inputMode="decimal"
            min={0}
            max={1000}
            step="0.5"
            value={plates}
            placeholder="Not given"
            onChange={(e) => setPlates(e.target.value)}
            aria-invalid={invalid || undefined}
            className="mt-1 w-32 rounded-md border border-slate-400 px-3 py-2"
          />
        </div>
        <div>
          <label htmlFor={barId} className="block text-sm font-medium">
            Bar position
          </label>
          <select
            id={barId}
            value={bar}
            onChange={(e) => setBar(e.target.value as BarPosition | '')}
            className="mt-1 rounded-md border border-slate-400 bg-white px-3 py-2"
          >
            <option value="">Not given</option>
            <option value="low">Low on the back</option>
            <option value="high">High on the traps</option>
            <option value="unsure">Not sure</option>
          </select>
        </div>
        <button
          type="submit"
          disabled={!enabled || busy || invalid}
          className="rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-400"
        >
          {busy ? 'Re-checking…' : 'Re-check with current rules'}
        </button>
      </div>
      {invalid && <p className="text-sm text-red-700">Enter a number between 0 and 1000, or leave it blank.</p>}
      {!enabled && <p className="text-sm text-slate-600">Re-checking isn't available for the sample analysis.</p>}
      <div aria-live="polite">
        {msg && <p className={`text-sm ${msg.ok ? 'text-emerald-800' : 'text-red-700'}`}>{msg.text}</p>}
      </div>
    </form>
  )
}
