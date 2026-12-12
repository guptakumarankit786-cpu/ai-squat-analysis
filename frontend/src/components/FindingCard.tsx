import { isAppAssumption, measurementLabel, measurementValue, pages, provenanceText, seconds } from '../format'
import type { Finding } from '../types'
import { ResultBadge, Tag, UncertaintyText } from './ui'

interface Props {
  finding: Finding
  active: boolean
  onSeek: (t: number) => void
}

export function FindingCard({ finding: f, active, onSeek }: Props) {
  const m = f.measurement
  const canSeek = f.time_s != null
  const seek = () => {
    if (f.time_s != null) onSeek(f.time_s)
  }

  return (
    <article
      aria-labelledby={`f-${f.rep}-${f.criterion}`}
      onClick={(e) => {
        // Whole card seeks on click; nested controls keep their own behaviour.
        if ((e.target as HTMLElement).closest('button, a, summary, details')) return
        seek()
      }}
      className={`rounded-xl border bg-white p-4 shadow-sm transition-colors ${canSeek ? 'cursor-pointer hover:border-slate-400' : ''} ${
        active ? 'border-blue-600 ring-2 ring-blue-600/30' : 'border-slate-200'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <ResultBadge result={f.result} />
        <span className="text-xs text-slate-500">Rule {f.criterion}</span>
      </div>
      <h3 id={`f-${f.rep}-${f.criterion}`} className="mt-2 font-semibold leading-snug">
        {f.name}
      </h3>

      <p className="mt-2 text-slate-800">{f.explanation}</p>

      {m && m.value != null && (
        <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 rounded-lg bg-slate-50 p-3 text-sm">
          <dt className="text-slate-600">Measured</dt>
          <dd>
            <span className="font-medium">{measurementLabel(m)}:</span> {measurementValue(m)}
            {m.max_over_rep && (
              <span className="text-slate-600">
                {' '}
                (largest during the rep: {measurementValue({ ...m, value: m.max_over_rep.value })} at{' '}
                {seconds(m.max_over_rep.time_s, 2)})
              </span>
            )}
            {m.note && <span className="block text-slate-600">{m.note}</span>}
            {provenanceText(m.provenance) && <span className="block text-slate-600">{provenanceText(m.provenance)}</span>}
          </dd>
          {f.threshold && (
            <>
              <dt className="text-slate-600">Standard used</dt>
              <dd>
                {f.threshold.text}{' '}
                {isAppAssumption(f.threshold.origin) ? (
                  <Tag tone="amber">App assumption: the document gives no exact number</Tag>
                ) : (
                  <Tag tone="blue">From the document</Tag>
                )}
              </dd>
            </>
          )}
        </dl>
      )}
      {(!m || m.value == null) && f.threshold && (
        <p className="mt-3 text-sm">
          <span className="text-slate-600">Standard used:</span> {f.threshold.text}{' '}
          {isAppAssumption(f.threshold.origin) && <Tag tone="amber">App assumption</Tag>}
        </p>
      )}

      {f.feedback && (
        <div className="mt-3 rounded-lg border-l-4 border-blue-700 bg-blue-50 p-3">
          <p className="text-sm font-semibold text-blue-900">Coaching cue</p>
          <p className="mt-0.5 text-slate-900">{f.feedback.cue}</p>
          <p className="mt-1 text-xs text-slate-600">Coaching document {pages(f.feedback.cue_pages)}</p>
        </div>
      )}

      {f.source_quote_short && (
        <p className="mt-3 text-sm text-slate-600">
          The standard: <q className="italic">{f.source_quote_short}</q> (Coaching document {pages(f.source_pages)})
        </p>
      )}

      <details className="group mt-3 text-sm">
        <summary className="cursor-pointer select-none rounded py-1 marker:text-slate-500">
          <UncertaintyText level={f.uncertainty.level} />
          <span className="text-slate-600"> · show reasons</span>
        </summary>
        {f.uncertainty.reasons.length > 0 ? (
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-slate-700">
            {f.uncertainty.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-slate-700">No specific concerns were flagged.</p>
        )}
      </details>

      {canSeek && (
        <button
          type="button"
          onClick={seek}
          className="mt-3 inline-flex items-center gap-1 rounded-md border border-slate-300 min-h-11 px-3 py-2 text-sm font-medium text-blue-800 hover:bg-slate-50"
        >
          <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor">
            <path d="M8 5v14l11-7z" />
          </svg>
          Show in video at {seconds(f.time_s, 2)}
          <span className="sr-only">, {f.name}</span>
        </button>
      )}
    </article>
  )
}
