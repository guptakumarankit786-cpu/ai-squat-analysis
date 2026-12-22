import { useEffect } from 'react'
import { DEMO_JOB_ID, isDemoMode, isDemoOnly } from './api'
import { JobPage } from './components/JobPage'
import { RulesView } from './components/RulesView'
import { UploadScreen } from './components/UploadScreen'
import { ErrorBoundary } from './components/ui'
import { navigate, useHashRoute } from './useHashRoute'

/** Replaces the upload form on the static demo site, which has no analysis server. */
function DemoOnlyNotice() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">This site shows a sample analysis</h1>
      <p className="text-slate-600">
        The result here was produced by the full app from a real side-view squat video and saved. Analysing a new video
        needs the full app's server, so uploads are not available on this site.
      </p>
      <a href={`#/job/${DEMO_JOB_ID}`} className="inline-block rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white hover:bg-blue-800">
        Open the sample
      </a>
    </div>
  )
}

export default function App() {
  const route = useHashRoute()

  // Demo mode with no route: open the sample result straight away.
  useEffect(() => {
    if (isDemoMode && (window.location.hash === '' || window.location.hash === '#')) navigate(`#/job/${DEMO_JOB_ID}`)
  }, [])

  // Move focus to the new page's heading on navigation, for screen-reader and keyboard users.
  const routeKey = route.name === 'job' ? `job:${route.id}` : route.name
  useEffect(() => {
    document.title = route.name === 'rules' ? 'Rules · Squat Check' : route.name === 'job' ? 'Results · Squat Check' : 'Squat Check'
    document.getElementById('main')?.focus({ preventScroll: true })
  }, [routeKey, route.name])

  const navCls = (active: boolean) =>
    `rounded-md px-3 py-1.5 text-sm font-medium ${active ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-slate-200'}`

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus() }} className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:rounded focus:bg-white focus:p-2">
        Skip to content
      </a>
      <header className="border-b border-slate-200 bg-white">
        <nav aria-label="Main" className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
          <a href="#/" className="text-lg font-bold tracking-tight">
            Squat Check
          </a>
          <div className="flex gap-1">
            <a href="#/" className={navCls(route.name === 'upload')} aria-current={route.name === 'upload' ? 'page' : undefined}>
              {isDemoOnly ? 'About this demo' : 'New analysis'}
            </a>
            <a href="#/rules" className={navCls(route.name === 'rules')} aria-current={route.name === 'rules' ? 'page' : undefined}>
              Rules
            </a>
          </div>
        </nav>
      </header>
      {isDemoMode && (
        <p className="bg-amber-100 px-4 py-2 text-center text-sm text-amber-950">
          {isDemoOnly
            ? 'Sample demo: a stored analysis of one video. Uploads are not available on this site.'
            : 'Demo mode: showing a sample analysis.'}{' '}
          <a href={`#/job/${DEMO_JOB_ID}`} className="font-medium underline">
            Open the sample
          </a>
        </p>
      )}
      <main id="main" tabIndex={-1} className="mx-auto max-w-6xl px-4 py-6 outline-none sm:py-8">
        <ErrorBoundary key={routeKey}>
          {route.name === 'job' ? <JobPage jobId={route.id} /> : route.name === 'rules' ? <RulesView /> : (
            <div className="mx-auto max-w-2xl">
              {isDemoOnly ? <DemoOnlyNotice /> : <UploadScreen />}
            </div>
          )}
        </ErrorBoundary>
      </main>
    </div>
  )
}
