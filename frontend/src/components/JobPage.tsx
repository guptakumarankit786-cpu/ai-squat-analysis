import { useEffect, useState } from 'react'
import { getStatus, recallDuration } from '../api'
import { minutesLabel, stageLabel } from '../format'
import type { JobStatus } from '../types'
import { ResultsScreen } from './ResultsScreen'
import { ErrorNote, ProgressBar, Spinner } from './ui'

const POLL_MS = 1000
const SLOWDOWN = 7 // analysis takes about 7x the clip length

/** Polls job status until done/failed, then shows results. */
export function JobPage({ jobId }: { jobId: string }) {
  const [status, setStatus] = useState<JobStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const ctrl = new AbortController()
    let timer: number | undefined
    let failures = 0
    // JobPage is remounted per job id (keyed in App), so state starts fresh.

    async function poll() {
      try {
        const s = await getStatus(jobId, ctrl.signal)
        failures = 0
        setError(null)
        setStatus(s)
        if (s.state === 'done' || s.state === 'failed') return
      } catch (e) {
        if ((e as Error).name === 'AbortError') return
        const status = (e as { status?: number }).status
        if (status === 404) {
          setError((e as Error).message)
          return
        }
        failures += 1
        if (failures >= 3) setError((e as Error).message)
      }
      timer = window.setTimeout(poll, POLL_MS)
    }
    void poll()
    return () => {
      ctrl.abort()
      window.clearTimeout(timer)
    }
  }, [jobId])

  if (status?.state === 'done') return <ResultsScreen jobId={jobId} />

  if (status?.state === 'failed') {
    return (
      <ErrorNote>
        <h1 className="text-lg font-semibold">We couldn't analyse this video</h1>
        <p className="mt-1">{status.error ?? 'The analysis stopped unexpectedly.'}</p>
        <a href="#/" className="mt-3 inline-block font-medium underline">
          Try another video
        </a>
      </ErrorNote>
    )
  }

  if (!status && error) {
    return (
      <ErrorNote>
        <h1 className="text-lg font-semibold">We couldn't load this analysis</h1>
        <p className="mt-1">{error}</p>
        <a href="#/" className="mt-3 inline-block font-medium underline">
          Upload a video
        </a>
      </ErrorNote>
    )
  }

  if (!status) return <Spinner label="Loading…" />

  const duration = recallDuration(jobId)
  const queued = status.state === 'queued'
  return (
    <section aria-labelledby="proc-h" className="mx-auto max-w-xl space-y-4 rounded-xl border border-slate-200 bg-white p-5 sm:p-6">
      <h1 id="proc-h" className="text-xl font-semibold">
        {queued ? 'Waiting to start' : 'Analysing your squat'}
      </h1>
      <div aria-live="polite" className="space-y-1">
        <p className="font-medium">{stageLabel(status.stage)}</p>
        {queued && status.queue_position != null && (
          <p className="text-slate-700">
            {status.queue_position <= 1
              ? "You're next in line."
              : `${status.queue_position - 1} ${status.queue_position - 1 === 1 ? 'video is' : 'videos are'} ahead of yours.`}
          </p>
        )}
      </div>
      <ProgressBar value={queued ? null : status.progress} label="Analysis progress" />
      <p className="text-sm text-slate-600">
        {!queued && `${Math.round(status.progress * 100)}% · `}
        {duration != null
          ? `This usually takes ${minutesLabel(duration * SLOWDOWN)} for a ${Math.round(duration)}-second video.`
          : 'This usually takes about 7 times as long as the video itself.'}{' '}
        You can leave this page open; the results will appear here.
      </p>
      {error && <p className="text-sm text-amber-800">Connection problem: {error} Still retrying…</p>}
      <p className="text-sm text-slate-600">
        To come back later, bookmark or copy this page's address.
      </p>
    </section>
  )
}
