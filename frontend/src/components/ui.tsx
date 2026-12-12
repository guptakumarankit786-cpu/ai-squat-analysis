import { Component, type ErrorInfo, type ReactNode } from 'react'
import type { Result, UncertaintyLevel } from '../types'

export function ProgressBar({ value, label }: { value: number | null; label: string }) {
  const pct = value == null ? null : Math.max(0, Math.min(1, value)) * 100
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={pct == null ? undefined : Math.round(pct)}
      className="h-3 w-full overflow-hidden rounded-full bg-slate-200"
    >
      <div
        className={`h-full rounded-full bg-blue-700 transition-[width] duration-500 ${pct == null ? 'w-1/3 animate-pulse motion-reduce:animate-none' : ''}`}
        style={pct == null ? undefined : { width: `${pct}%` }}
      />
    </div>
  )
}

const RESULT_META: Record<Result, { label: string; cls: string; icon: ReactNode }> = {
  meets: {
    label: 'Meets the standard',
    cls: 'bg-emerald-50 text-emerald-900 border-emerald-300',
    icon: <path d="M5 12.5 10 17l9-10" strokeLinecap="round" strokeLinejoin="round" />,
  },
  does_not_meet: {
    label: "Doesn't meet the standard",
    cls: 'bg-red-50 text-red-900 border-red-300',
    icon: <path d="M6 6l12 12M18 6 6 18" strokeLinecap="round" />,
  },
  cannot_assess: {
    label: "Can't judge from this video",
    cls: 'bg-slate-100 text-slate-800 border-slate-300',
    icon: (
      <>
        <path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6" strokeLinecap="round" />
        <circle cx="12" cy="17.5" r="0.6" fill="currentColor" />
      </>
    ),
  },
}

export function ResultBadge({ result }: { result: Result }) {
  const m = RESULT_META[result] ?? RESULT_META.cannot_assess
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-medium ${m.cls}`}>
      <svg aria-hidden="true" viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.4">
        {m.icon}
      </svg>
      {m.label}
    </span>
  )
}

const UNCERTAINTY_CLS: Record<UncertaintyLevel, string> = {
  low: 'text-emerald-800',
  medium: 'text-amber-800',
  high: 'text-red-800',
}

export function UncertaintyText({ level }: { level: UncertaintyLevel }) {
  const bars = level === 'low' ? 1 : level === 'medium' ? 2 : 3
  return (
    <span className={`inline-flex items-center gap-1.5 font-medium ${UNCERTAINTY_CLS[level] ?? ''}`}>
      <span aria-hidden="true" className="inline-flex items-end gap-0.5">
        {[1, 2, 3].map((i) => (
          <span key={i} className={`w-1 rounded-sm ${i <= bars ? 'bg-current' : 'bg-slate-300'}`} style={{ height: 4 + i * 3 }} />
        ))}
      </span>
      {level.charAt(0).toUpperCase() + level.slice(1)} uncertainty
    </span>
  )
}

export function Tag({ children, tone = 'slate' }: { children: ReactNode; tone?: 'slate' | 'amber' | 'blue' }) {
  const cls = {
    slate: 'bg-slate-100 text-slate-700 border-slate-300',
    amber: 'bg-amber-50 text-amber-900 border-amber-300',
    blue: 'bg-blue-50 text-blue-900 border-blue-300',
  }[tone]
  return <span className={`inline-block rounded border px-1.5 py-0.5 text-xs font-medium ${cls}`}>{children}</span>
}

export function Spinner({ label }: { label: string }) {
  return (
    <p role="status" className="flex items-center gap-2 text-slate-600">
      <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5 animate-spin motion-reduce:animate-none">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" />
        <path d="M21 12a9 9 0 0 0-9-9" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      </svg>
      {label}
    </p>
  )
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <div role="alert" className="rounded-lg border border-red-300 bg-red-50 p-4 text-red-900">
      {children}
    </div>
  )
}

interface EBState {
  error: Error | null
}

export class ErrorBoundary extends Component<{ children: ReactNode }, EBState> {
  state: EBState = { error: null }

  static getDerivedStateFromError(error: Error): EBState {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <ErrorNote>
          <p className="font-semibold">This page couldn't be displayed.</p>
          <p className="mt-1 text-sm">{this.state.error.message}</p>
          <a href="#/" onClick={() => this.setState({ error: null })} className="mt-2 inline-block text-sm underline">
            Start again
          </a>
        </ErrorNote>
      )
    }
    return this.props.children
  }
}
