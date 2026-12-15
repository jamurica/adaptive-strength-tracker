import { formatDate } from './dates'
import { locale, messages } from './messages'
import { formatKg } from './records-format'
import type { SessionBest, SessionPoint } from './types'

const copy = messages.progress
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const DAY_MS = 86_400_000

/** The three session bests, in legend order. Load is measured; the two e1RM series are estimated. */
export const strengthSeries = ['best_load', 'best_raw_e1rm', 'best_rir_adjusted_e1rm'] as const
export type StrengthSeries = (typeof strengthSeries)[number]

/** Days since 1970-01-01 for a `YYYY-MM-DD` key. UTC keeps every day the same length, across DST. */
export function dayNumber(key: string): number {
  const [year, month, day] = key.split('-').map(Number)
  return Date.UTC(year, month - 1, day) / DAY_MS
}

export function dayKey(day: number): string {
  return new Date(day * DAY_MS).toISOString().slice(0, 10)
}

/** One chart row per session. A session can lack any of the three values. */
export interface StrengthPoint extends Record<StrengthSeries, number | null> {
  day: number
  session: SessionBest
}

export function strengthPoints(sessions: SessionBest[]): StrengthPoint[] {
  return sessions.map((session) => ({
    day: dayNumber(session.performed_on),
    session,
    best_load: session.best_load?.value_kg ?? null,
    best_raw_e1rm: session.best_raw_e1rm?.value_kg ?? null,
    best_rir_adjusted_e1rm: session.best_rir_adjusted_e1rm?.value_kg ?? null,
  }))
}

/** Series with at least one point. Only these are drawn and listed in the legend. */
export function presentSeries(sessions: SessionBest[]): StrengthSeries[] {
  return strengthSeries.filter((series) => sessions.some((session) => session[series] !== null))
}

/** The time axis spans the sessions; a single training date gets three days on each side. */
export function dayDomain(points: { day: number }[]): [number, number] {
  const days = points.map((point) => point.day)
  const low = Math.min(...days)
  const high = Math.max(...days)
  return low === high ? [low - 3, high + 3] : [low, high]
}

/** Every training date when there are few, otherwise evenly spaced whole days. */
export function dayTicks(points: { day: number }[], maximum = 5): number[] {
  const distinct = [...new Set(points.map((point) => point.day))].sort((a, b) => a - b)
  if (distinct.length <= maximum) return distinct
  const [low, high] = dayDomain(points)
  return Array.from({ length: maximum }, (_, index) => Math.round(low + ((high - low) * index) / (maximum - 1)))
}

/** Short tick labels: month and day within one year, month and year across years. */
export function dayTickFormat(domain: [number, number]): Intl.DateTimeFormatOptions {
  const sameYear = dayKey(domain[0]).slice(0, 4) === dayKey(domain[1]).slice(0, 4)
  return sameYear ? { month: 'short', day: 'numeric' } : { month: 'short', year: 'numeric' }
}

/** The set behind a point: the estimate's load and effective repetitions, or the recorded set. */
export function pointDetail(point: SessionPoint): string | null {
  if (point.estimate) {
    return messages.records.fromSet(
      formatKg(point.estimate.load_kg), numberFormat.format(point.estimate.effective_repetitions),
    )
  }
  if (point.recorded_weight_kg === null || point.repetitions === null) return null
  const weight = formatKg(point.recorded_weight_kg)
  return point.body_mass_kg === null
    ? copy.loadDetail(weight, point.repetitions)
    : copy.effectiveDetail(weight, point.repetitions, formatKg(point.body_mass_kg))
}

/** Epley, Brzycki and model divergence of an estimated point; null for a measured one. */
export function estimateDetail(point: SessionPoint): string | null {
  const estimate = point.estimate
  if (!estimate) return null
  const format = (value: number) => numberFormat.format(value)
  return messages.records.estimateDetail(
    format(estimate.epley_kg), format(estimate.brzycki_kg), format(estimate.model_divergence_kg),
  )
}

/** Text alternative for the chart: the date span and each series' count, lowest and highest value. */
export function strengthSummary(sessions: SessionBest[]): string {
  if (sessions.length === 0) return copy.empty
  const first = formatDate(sessions[0].performed_on)
  const last = formatDate(sessions[sessions.length - 1].performed_on)
  const parts = [copy.summary(sessions.length, first, last)]
  for (const series of presentSeries(sessions)) {
    const values = sessions.flatMap((session) => {
      const point = session[series]
      return point ? [point.value_kg] : []
    })
    parts.push(copy.seriesRange(
      copy.columns[series], values.length, formatKg(Math.min(...values)), formatKg(Math.max(...values)),
    ))
  }
  return parts.join(' ')
}
