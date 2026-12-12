import { useEffect, useState } from 'react'
import { getSkill } from '../api'
import { isAppAssumption, pages } from '../format'
import type { Criterion, SkillResponse } from '../types'
import { ErrorNote, Spinner, Tag } from './ui'

const ASSESSABLE: Record<string, string> = {
  true: 'Judged from a side view',
  partial: 'Partly judged from a side view',
  low_confidence: 'Indicator only (low confidence)',
  false: 'Not judged from a side view',
}

function assumptionRows(a: Record<string, unknown> | undefined): [string, string][] {
  if (!a) return []
  return Object.entries(a)
    .filter(([k]) => k !== 'origin')
    .map(([k, v]) => [k.replace(/_/g, ' '), typeof v === 'string' ? v : JSON.stringify(v)])
}

function CriterionCard({ c }: { c: Criterion }) {
  const origin = typeof c.assumptions?.origin === 'string' ? c.assumptions.origin : undefined
  const rows = assumptionRows(c.assumptions)
  return (
    <article aria-labelledby={`rule-${c.id}`} className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-xs text-white">{c.id}</span>
        <Tag>{ASSESSABLE[String(c.side_view_assessable)] ?? String(c.side_view_assessable)}</Tag>
      </div>
      <h2 id={`rule-${c.id}`} className="mt-2 font-semibold">
        {c.name}
      </h2>
      {c.source_quote_short && (
        <p className="mt-1 text-slate-700">
          <q className="italic">{c.source_quote_short}</q> (Coaching document {pages(c.source_pages)})
        </p>
      )}
      <dl className="mt-3 space-y-2 text-sm">
        {c.doc_threshold && (
          <div>
            <dt className="font-medium">What the document says</dt>
            <dd className="text-slate-700">{c.doc_threshold}</dd>
          </div>
        )}
        {c.measurement && (
          <div>
            <dt className="font-medium">What the app measures</dt>
            <dd className="text-slate-700">{c.measurement}</dd>
          </div>
        )}
        {c.proxy_caveat && (
          <div>
            <dt className="font-medium">Limitation</dt>
            <dd className="text-slate-700">{c.proxy_caveat}</dd>
          </div>
        )}
        {c.decision_logic && (
          <div>
            <dt className="font-medium">How it decides</dt>
            <dd className="text-slate-700">{c.decision_logic}</dd>
          </div>
        )}
        {rows.length > 0 && (
          <div>
            <dt className="font-medium">
              Numbers used{' '}
              {isAppAssumption(origin) ? <Tag tone="amber">App assumption</Tag> : origin ? <Tag tone="blue">{origin}</Tag> : null}
            </dt>
            <dd>
              <ul className="list-disc pl-5 text-slate-700">
                {rows.map(([k, v]) => (
                  <li key={k}>
                    <span className="text-slate-600">{k}:</span> {v}
                  </li>
                ))}
              </ul>
            </dd>
          </div>
        )}
        {c.cue && (
          <div>
            <dt className="font-medium">Coaching cue</dt>
            <dd className="text-slate-700">
              {c.cue} <span className="text-xs text-slate-500">(Coaching document {pages(c.cue_pages)})</span>
            </dd>
          </div>
        )}
      </dl>
    </article>
  )
}

export function RulesView() {
  const [skill, setSkill] = useState<SkillResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const ctrl = new AbortController()
    getSkill(ctrl.signal)
      .then(setSkill)
      .catch((e: Error) => e.name !== 'AbortError' && setError(e.message))
    return () => ctrl.abort()
  }, [])

  if (error) return <ErrorNote>{error}</ErrorNote>
  if (!skill) return <Spinner label="Loading the rules…" />
  const s = skill.criteria

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">The rules the app applies</h1>
        <p className="mt-2 text-slate-700">
          Every check comes from the coaching document, with page numbers. Where the document doesn't give an exact number,
          the app picks one and labels it <Tag tone="amber">App assumption</Tag>. Rules version {s.version}.
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-2">
        {s.criteria.map((c) => (
          <CriterionCard key={c.id} c={c} />
        ))}
      </div>

      {s.progression_guidance?.rules && (
        <section aria-labelledby="pg-h" className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 id="pg-h" className="font-semibold">
            Adding weight: the document's progression rules
          </h2>
          {s.progression_guidance.purpose && <p className="mt-1 text-sm text-slate-600">{s.progression_guidance.purpose}</p>}
          <ul className="mt-2 space-y-1">
            {s.progression_guidance.rules.map((r) => (
              <li key={r.id}>
                <span className="font-mono text-xs text-slate-500">{r.id}</span> {r.rule}{' '}
                <span className="text-xs text-slate-500">(Coaching document {pages(r.pages)})</span>
                {r.caveat && <span className="block text-sm text-slate-600">{r.caveat}</span>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {s.not_assessable_side_view && (
        <section aria-labelledby="nasv-h" className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 id="nasv-h" className="font-semibold">
            Not checked from a side view
          </h2>
          <ul className="mt-2 space-y-1">
            {s.not_assessable_side_view.map((n) => (
              <li key={n.name}>
                <span className="font-medium">{n.name}</span>: {n.why}{' '}
                <span className="text-xs text-slate-500">(Coaching document {pages(n.pages)})</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <details className="rounded-xl border border-slate-200 bg-white p-4">
        <summary className="cursor-pointer font-semibold">Full rule file (SKILL.md)</summary>
        <pre className="mt-3 max-h-[60vh] overflow-auto whitespace-pre-wrap text-xs text-slate-800">{skill.skill_md}</pre>
      </details>
    </div>
  )
}
