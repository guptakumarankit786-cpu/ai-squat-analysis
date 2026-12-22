import type { Frames, JobStatus, Report, SkillResponse, UserInputs } from './types'

/** `?demo=1` serves a stored sample from /demo/ so the UI works without the backend. */
export const DEMO_JOB_ID = 'demo'
/** Static build with no backend (`npm run build:demo`, hosted on Vercel): always the sample, no uploads. */
export const isDemoOnly = import.meta.env.MODE === 'demo'
export const isDemoMode = isDemoOnly || new URLSearchParams(window.location.search).get('demo') === '1'
const isDemoJob = (id: string) => isDemoMode && id === DEMO_JOB_ID

export class ApiError extends Error {
  readonly status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

/** Pull the backend's `{"detail": ...}` message out of an error response. */
async function errorFrom(res: Response): Promise<ApiError> {
  let msg = `Something went wrong on the server (error ${res.status}). Please try again.`
  try {
    const body: unknown = await res.json()
    const detail = (body as { detail?: unknown }).detail
    if (typeof detail === 'string') msg = detail
    else if (Array.isArray(detail)) msg = 'Some of your answers were not accepted. Please check them and try again.'
  } catch {
    /* not JSON */
  }
  return new ApiError(msg, res.status)
}

async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, { signal })
  } catch (e) {
    if ((e as Error).name === 'AbortError') throw e
    throw new ApiError("Can't reach the analysis server. Check your connection and try again.", 0)
  }
  if (!res.ok) throw await errorFrom(res)
  return (await res.json()) as T
}

const jobUrl = (id: string) => `/api/jobs/${encodeURIComponent(id)}`

export function getStatus(id: string, signal?: AbortSignal): Promise<JobStatus> {
  if (isDemoJob(id)) return Promise.resolve({ state: 'done', stage: 'done', progress: 1, error: null })
  return getJson<JobStatus>(jobUrl(id), signal)
}

export function getReport(id: string, signal?: AbortSignal): Promise<Report> {
  return getJson<Report>(isDemoJob(id) ? '/demo/report.json' : `${jobUrl(id)}/report`, signal)
}

export function getFrames(id: string, signal?: AbortSignal): Promise<Frames> {
  return getJson<Frames>(isDemoJob(id) ? '/demo/frames.json' : `${jobUrl(id)}/frames`, signal)
}

export function videoUrl(id: string): string {
  return isDemoJob(id) ? '/demo/video.mp4' : `${jobUrl(id)}/video`
}

export function getSkill(signal?: AbortSignal): Promise<SkillResponse> {
  return getJson<SkillResponse>(isDemoMode ? '/demo/skill.json' : '/api/skill', signal)
}

export const canReassess = (id: string) => !isDemoJob(id)

export async function reassess(id: string, inputs: UserInputs): Promise<Report> {
  let res: Response
  try {
    res = await fetch(`${jobUrl(id)}/reassess`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(inputs),
    })
  } catch {
    throw new ApiError("Can't reach the analysis server. Check your connection and try again.", 0)
  }
  if (!res.ok) throw await errorFrom(res)
  return (await res.json()) as Report
}

export interface UploadHandle {
  promise: Promise<string>
  abort: () => void
}

/** XMLHttpRequest (not fetch) so we get upload progress events. Resolves with the job id. */
export function uploadVideo(
  file: File,
  inputs: UserInputs,
  onProgress: (fraction: number) => void,
): UploadHandle {
  const xhr = new XMLHttpRequest()
  const promise = new Promise<string>((resolve, reject) => {
    const form = new FormData()
    form.append('file', file)
    if (inputs.plates_kg != null) form.append('plates_kg', String(inputs.plates_kg))
    if (inputs.bar_position) form.append('bar_position', inputs.bar_position)

    xhr.open('POST', '/api/jobs')
    xhr.responseType = 'json'
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress(e.loaded / e.total)
    }
    xhr.onload = () => {
      const body = xhr.response as { job_id?: string; detail?: unknown } | null
      if (xhr.status >= 200 && xhr.status < 300 && body?.job_id) {
        resolve(body.job_id)
      } else {
        const detail = typeof body?.detail === 'string' ? body.detail : `Upload failed (${xhr.status}). Please try again.`
        reject(new ApiError(detail, xhr.status))
      }
    }
    xhr.onerror = () => reject(new ApiError("Upload failed: can't reach the analysis server. Check your connection and try again.", 0))
    xhr.onabort = () => reject(new ApiError('Upload cancelled.', 0))
    xhr.send(form)
  })
  return { promise, abort: () => xhr.abort() }
}

/** Remember the clip length per job so the processing screen can estimate time. */
export function rememberDuration(jobId: string, seconds: number): void {
  try {
    sessionStorage.setItem(`duration:${jobId}`, String(seconds))
  } catch {
    /* storage unavailable */
  }
}

export function recallDuration(jobId: string): number | null {
  try {
    const v = sessionStorage.getItem(`duration:${jobId}`)
    return v ? Number(v) : null
  } catch {
    return null
  }
}
