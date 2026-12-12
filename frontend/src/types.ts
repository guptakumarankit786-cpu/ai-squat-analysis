// Shapes of the backend API responses (see backend/app/main.py and data/dev/common/*.json).

export type JobState = 'uploading' | 'queued' | 'running' | 'done' | 'failed'

export interface JobStatus {
  state: JobState
  stage: string | null
  progress: number
  error: string | null
  queue_position?: number | null
}

export type BarPosition = 'low' | 'high' | 'unsure'

export interface UserInputs {
  plates_kg: number | null
  bar_position: BarPosition | null
}

export type PointStatus = 'observed' | 'estimated' | 'missing'
export type BarStatus = 'tracked' | 'estimated' | 'proxy' | 'missing'

export interface Track<S extends string> {
  x: (number | null)[]
  y: (number | null)[]
  status: S[]
}

export const JOINTS = ['ear', 'shoulder', 'hip', 'knee', 'ankle', 'heel', 'toe', 'nose'] as const
export type Joint = (typeof JOINTS)[number]

export interface Frames {
  fps: number
  width: number
  height: number
  points: Record<Joint, Track<PointStatus>>
  bar: Track<BarStatus>
}

export type Result = 'meets' | 'does_not_meet' | 'cannot_assess'
export type UncertaintyLevel = 'low' | 'medium' | 'high'

export interface Measurement {
  name: string
  value: number | null
  unit: string | null
  provenance?: string
  note?: string
  max_over_rep?: { value: number; frame: number; time_s: number; provenance?: string }
  [key: string]: unknown
}

export interface Threshold {
  text: string
  value?: unknown
  unit?: string | null
  origin: string
}

export interface Finding {
  rep: number
  criterion: string
  name: string
  source_pages: number[]
  source_quote_short?: string
  result: Result
  frame: number | null
  time_s: number | null
  measurement: Measurement | null
  threshold: Threshold | null
  explanation: string
  feedback: { cue: string; cue_pages: number[] } | null
  uncertainty: { level: UncertaintyLevel; reasons: string[] }
}

export interface Rep {
  rep: number
  start_s: number
  bottom_s: number
  end_s: number
  start_frame?: number
  bottom_frame?: number
  end_frame?: number
  complete: boolean
  gate: unknown
  findings: Finding[]
}

export interface NotAssessable {
  name: string
  pages: number[]
  why: string
}

export interface Report {
  assessor?: string
  generated_at?: string
  skill_version: string
  user_inputs?: UserInputs
  summary: {
    headline: string
    counts: { meets: number; does_not_meet: number; cannot_assess: number }
    reps: number
  }
  reps: Rep[]
  rejected_rep_candidates: unknown[]
  progression: { advice: string; text: string; rules?: string[] } | null
  not_assessable_side_view: NotAssessable[]
  validation: { passed: boolean; errors: string[] }
}

export interface Criterion {
  id: string
  name: string
  source_pages: number[]
  source_quote_short?: string
  doc_threshold?: string
  side_view_assessable?: boolean | string
  measurement?: string
  proxy_caveat?: string
  decision_logic?: string
  assumptions?: Record<string, unknown>
  cue?: string
  cue_pages?: number[]
}

export interface SkillResponse {
  criteria: {
    version: string
    source_document?: string
    video_requirements?: { text_for_ui?: string; note?: string }
    criteria: Criterion[]
    progression_guidance?: {
      purpose?: string
      rules?: { id: string; rule: string; pages?: number[]; caveat?: string }[]
      decision_logic?: string
    }
    not_assessable_side_view?: NotAssessable[]
  }
  skill_md: string
}
