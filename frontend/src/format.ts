import type { Measurement } from './types'

/** "p.2, 15, 17" style citation for the coaching document. */
export function pages(p: number[] | undefined): string {
  if (!p || p.length === 0) return ''
  const sorted = [...new Set(p)].sort((a, b) => a - b)
  return `${sorted.length > 1 ? 'pp.' : 'p.'} ${sorted.join(', ')}`
}

export function seconds(t: number | null | undefined, digits = 1): string {
  if (t == null || Number.isNaN(t)) return '–'
  return `${t.toFixed(digits)} s`
}

export function minutesLabel(totalSeconds: number): string {
  if (totalSeconds < 60) return 'under a minute'
  const m = Math.round(totalSeconds / 60)
  return m === 1 ? 'about 1 minute' : `about ${m} minutes`
}

const UNIT_WORDS: Record<string, [singular: string, plural: string]> = {
  femur_lengths: ['thigh length', 'thigh lengths'],
  foot_lengths: ['foot length', 'foot lengths'],
  torso_lengths: ['torso length', 'torso lengths'],
  seconds: ['second', 'seconds'],
}

const MEASUREMENT_LABELS: Record<string, string> = {
  hip_minus_knee_vertical: 'Hip height compared with the knee',
  bar_minus_midfoot_horizontal: 'Bar distance from midfoot',
  bar_horizontal_range: 'Side-to-side bar drift over the rep',
  back_angle_deg: 'Back angle',
  knee_minus_toe_horizontal: 'Knee position compared with the toe',
  heel_rise: 'Heel lift',
  back_angle_change_first_third_deg: 'Change in back angle early in the ascent',
  bottom_dwell_s: 'Time spent at the bottom',
  head_pitch_deg: 'Head angle',
  bar_minus_shoulder_vertical: 'Bar height compared with the shoulder',
}

export function measurementLabel(m: Measurement): string {
  return MEASUREMENT_LABELS[m.name] ?? m.name.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase())
}

/** Value + unit in plain words, e.g. "0.41 foot lengths", "59° from horizontal". */
export function measurementValue(m: Measurement): string {
  if (m.value == null) return 'not measured'
  const v = m.value
  const unit = m.unit ?? ''
  if (unit === 'degrees_from_horizontal') return `${Math.round(v)}° from horizontal`
  if (unit.startsWith('degrees')) return `${Math.round(v)}°`
  if (unit === 'seconds') return `${v.toFixed(2)} seconds`
  const words = UNIT_WORDS[unit]
  const num = Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(2)
  if (words) return `${num} ${Math.abs(v) === 1 ? words[0] : words[1]}`
  return `${num} ${unit.replace(/_/g, ' ')}`.trim()
}

export function provenanceText(p: string | undefined): string | null {
  if (!p) return null
  if (p === 'observed') return 'Measured from clearly visible points.'
  if (p === 'estimated') return 'Estimated: some points were hidden or unclear, so treat this number with caution.'
  return `Source: ${p}.`
}

export const isAppAssumption = (origin: string | undefined) => !!origin && origin.includes('app_assumption')

/** Friendlier wording for backend stage strings; falls back to the raw stage. */
export function stageLabel(stage: string | null | undefined): string {
  if (!stage) return 'Working…'
  const s = stage.toLowerCase()
  if (s === 'uploading') return 'Receiving your video'
  if (s === 'starting') return 'Starting the analysis'
  if (s === 'done') return 'Finished'
  return stage.charAt(0).toUpperCase() + stage.slice(1)
}
