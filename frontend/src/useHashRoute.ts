import { useSyncExternalStore } from 'react'

export type Route = { name: 'upload' } | { name: 'job'; id: string } | { name: 'rules' }

function subscribe(cb: () => void) {
  window.addEventListener('hashchange', cb)
  return () => window.removeEventListener('hashchange', cb)
}

const getHash = () => window.location.hash

export function parseRoute(hash: string): Route {
  const job = /^#\/job\/([^/?#]+)/.exec(hash)
  if (job) return { name: 'job', id: decodeURIComponent(job[1]) }
  if (hash.startsWith('#/rules')) return { name: 'rules' }
  return { name: 'upload' }
}

/** Minimal hash router: `#/`, `#/job/<id>`, `#/rules`. Shareable and reload-safe. */
export function useHashRoute(): Route {
  const hash = useSyncExternalStore(subscribe, getHash)
  return parseRoute(hash)
}

export function navigate(hash: string): void {
  window.location.hash = hash
}
