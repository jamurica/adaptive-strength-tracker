import { formatNumber } from './analytics-format'
import { messages } from './messages'
import type { CardioKind, CardioPace } from './types'

const copy = messages.cardio

/** 25 min, 5 min 20 s, 1 h 5 min 30 s: only the parts that are there. */
export function durationText(seconds: number): string {
  const parts = [
    [Math.floor(seconds / 3600), copy.units.hours], [Math.floor(seconds / 60) % 60, copy.units.minutes], [seconds % 60, copy.units.seconds],
  ] as const
  return parts.filter(([value]) => value > 0).map(([value, unit]) => `${value} ${unit}`).join(' ') || `0 ${copy.units.minutes}`
}

/** Metres in the pool and below a kilometre, else kilometres. */
export function distanceText(metres: number, kind: CardioKind | null): string {
  return kind === 'pool' || metres < 1000 ? `${metres} ${copy.units.metres}` : `${formatNumber(metres / 1000)} ${copy.units.kilometres}`
}

export function paceText(pace: CardioPace): string {
  if (pace.unit === 'km_per_hour') return copy.pace.km_per_hour(formatNumber(pace.value))
  const minutes = Math.floor(pace.value / 60)
  return copy.pace[pace.unit](`${minutes}:${String(pace.value % 60).padStart(2, '0')}`)
}

/** "25 min · 600 m · 4:10 min/100 m", without what is not known. */
export function valuesText(entry: { duration_s: number | null; distance_m: number | null; pace: CardioPace | null }, kind: CardioKind | null): string {
  return [
    entry.duration_s !== null && durationText(entry.duration_s),
    entry.distance_m !== null && distanceText(entry.distance_m, kind),
    entry.pace && paceText(entry.pace),
  ].filter(Boolean).join(' · ')
}

/** What the fields of an entry hold while they are typed. The pool has metres, the others kilometres. */
export interface CardioDraft {
  hours: string
  minutes: string
  seconds: string
  distance: string
}

export function cardioDraft(durationS: number | null, distanceM: number | null, kind: CardioKind | null): CardioDraft {
  const part = (value: number) => durationS === null || value === 0 ? '' : String(value)
  return {
    hours: part(Math.floor((durationS ?? 0) / 3600)),
    minutes: part(Math.floor((durationS ?? 0) / 60) % 60),
    seconds: part((durationS ?? 0) % 60),
    distance: distanceM === null ? '' : String(kind === 'pool' ? distanceM : distanceM / 1000),
  }
}

/** The values of the fields. An empty time or distance, and one of zero, is none. */
export function draftValues(draft: CardioDraft, kind: CardioKind | null): { duration_s: number | null; distance_m: number | null } {
  const duration = Math.round(Number(draft.hours) * 3600 + Number(draft.minutes) * 60 + Number(draft.seconds))
  const distance = Math.round(Number(draft.distance) * (kind === 'pool' ? 1 : 1000))
  return { duration_s: duration > 0 ? duration : null, distance_m: distance > 0 ? distance : null }
}
