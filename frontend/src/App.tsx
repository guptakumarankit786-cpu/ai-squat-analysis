import { useEffect, useState } from 'react'

// Phase 0 placeholder: confirms the frontend can reach the backend.
export default function App() {
  const [health, setHealth] = useState<string>('checking…')

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((d) => setHealth(JSON.stringify(d)))
      .catch((e) => setHealth(`backend unreachable: ${e}`))
  }, [])

  return (
    <main className="min-h-screen bg-slate-50 text-slate-900 flex items-center justify-center p-8">
      <div className="max-w-lg w-full rounded-2xl bg-white shadow p-8 space-y-3">
        <h1 className="text-2xl font-semibold">Squat Check</h1>
        <p className="text-slate-600">Scaffold is running. Backend health:</p>
        <pre className="text-sm bg-slate-100 rounded p-3 overflow-x-auto">{health}</pre>
      </div>
    </main>
  )
}
