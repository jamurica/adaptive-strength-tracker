import type { RegionState } from './body-figure'
import type { BodyRegion } from './body-shapes'
import { formatDate } from './dates'
import { labels, locale, messages } from './messages'
import { formatKg } from './records-format'
import type {
  Difference, EffortSplit, LoadGroup, LoadTotals, MapPeriod, MapRegion, MapRules, MuscleCounts, MuscleVolumeRow,
  SessionBest, SessionPoint, TrainingWeek, VolumeLevel,
} from './types'

const copy = messages.progress
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const signedFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2, signDisplay: 'exceptZero' })
const DAY_MS = 86_400_000

export function formatNumber(value: number): string {
  return numberFormat.format(value)
}

/** The three session bests, in legend order. Load is measured; the two e1RM series are estimated. */
export const strengthSeries = ['best_load', 'best_raw_e1rm', 'best_rir_adjusted_e1rm'] as const
export type StrengthSeries = (typeof strengthSeries)[number]

/** Days since 1970-01-01 for a `YYYY-MM-DD` key. UTC keeps every day the same length, across DST. */
export function dayNumber(key: string): number {
  const [year, month, day] = key.split('-').map(Number)
  // Date.UTC reads the years 0–99 as 1900–1999, so the year is set separately.
  const date = new Date(Date.UTC(2000, month - 1, day))
  date.setUTCFullYear(year, month - 1, day)
  return date.getTime() / DAY_MS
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

// Muscle volume, period comparison and dashboard.

export type VolumeMetric = keyof Pick<MuscleCounts, 'direct_sets' | 'weighted_sets'>

export function shiftDays(key: string, days: number): string {
  return dayKey(dayNumber(key) + days)
}

/** Period B ends on the reference date; A is the same number of days just before B. */
export function presetPeriods(asOf: string, weeks: number) {
  const days = weeks * 7
  const bStart = shiftDays(asOf, -(days - 1))
  const aEnd = shiftDays(bStart, -1)
  return { a_start: shiftDays(aEnd, -(days - 1)), a_end: aEnd, b_start: bStart, b_end: asOf }
}

export function weekLabel(week: TrainingWeek): string {
  return formatDate(week.week_start, { month: 'short', day: 'numeric' })
}

export function weekRange(week: TrainingWeek): string {
  return messages.volume.weekRange(formatDate(week.week_start), formatDate(week.week_end))
}

/** Muscles with a counted set in any week, in the API's display order. */
export function trainedMuscles(rows: MuscleVolumeRow[]): MuscleVolumeRow[] {
  return rows.filter((row) => row.total.direct_sets > 0 || row.total.weighted_sets > 0)
}

/** The comparison groups whose exercise is assigned to the muscle in any role. */
export function loadGroupsFor(groups: LoadGroup[], muscle: string): LoadGroup[] {
  return groups.filter((item) => item.muscles.some((share) => share.muscle === muscle))
}

/** Volume load of one group, or why it is missing. A group without sets has 0 kg. */
export function volumeLoadText(totals: LoadTotals): string {
  return totals.volume_load_kg === null
    ? messages.analytics.noDataWithout(totals.sets_without_load)
    : formatKg(totals.volume_load_kg)
}

export function volumeSummary(row: MuscleVolumeRow, weeks: TrainingWeek[], metric: VolumeMetric): string {
  const values = row.weeks.map((item) => item[metric])
  const label = messages.volume.metrics[metric]
  const text = messages.volume.chartSummary(
    label, row.name, weeks.length, numberFormat.format(Math.min(...values)), numberFormat.format(Math.max(...values)),
  )
  const open = weeks.find((week) => !week.complete)
  return open ? `${text} ${messages.volume.inProgressNote(weekLabel(open))}` : text
}

/**
 * A difference B − A with its sign, "No data" for an unknown volume load, or "Insufficient data" for
 * a best with too few sessions. Never an improvement or a cause.
 */
export function differenceText(difference: Difference, unit: 'kg' | 'count'): string {
  if (difference.status === 'no_data') return messages.analytics.noData
  if (difference.status !== 'ok' || difference.value === null) return messages.analytics.insufficient
  const value = signedFormat.format(difference.value)
  return unit === 'kg' ? messages.records.kg(value) : value
}

/** A value with n, the number of sessions it comes from. */
export function withSessions(value: string, sessions: number): string {
  return messages.analytics.sessions(value, sessions)
}

export function optionalKg(value: number | null | undefined): string {
  return value == null ? messages.analytics.none : formatKg(value)
}

// Muscle map.

/** The levels with the thresholds of the response, lowest first. */
export function mapLegend(rules: MapRules): { level: VolumeLevel; text: string }[] {
  const [from, above] = [formatNumber(rules.moderate_from), formatNumber(rules.high_above)]
  return [
    { level: 'none', text: messages.map.legend.none },
    { level: 'low', text: messages.map.legend.low(from) },
    {
      level: 'moderate',
      text: rules.moderate_from === rules.high_above
        ? messages.map.legend.moderateAt(from)
        : messages.map.legend.moderate(from, above),
    },
    { level: 'high', text: messages.map.legend.high(above) },
  ]
}

export function effortParts(effort: EffortSplit, rules: MapRules): { label: string; sets: number }[] {
  const limit = formatNumber(rules.effort_rir_limit)
  return [
    { label: messages.map.effort.within(limit), sets: effort.within_limit },
    { label: messages.map.effort.above(limit), sets: effort.above_limit },
    { label: messages.map.effort.missing, sets: effort.not_recorded },
  ]
}

/** Accessible name of a region: its value and level in words, never color alone. */
export function regionLabel(row: MapRegion): string {
  return messages.map.regionLabel(
    labels.bodyRegion[row.region], formatNumber(row.weighted_sets_per_week), labels.volumeLevel[row.level].toLowerCase(),
  )
}

export function regionStates(rows: MapRegion[]): Record<BodyRegion, RegionState> {
  return Object.fromEntries(
    rows.map((row) => [row.region, { level: row.level, label: regionLabel(row) }]),
  ) as Record<BodyRegion, RegionState>
}

/** The label of a sum over the period. Over 28 days it says so, next to the values per week. */
export function periodTotal(label: string, period: MapPeriod): string {
  return period.kind === '28' ? messages.map.inPeriod(label, period.days) : label
}

export function mapPeriodText(period: MapPeriod): string {
  const range = messages.map.range(formatDate(period.start), formatDate(period.end))
  return period.kind === '28' ? `${range} ${messages.map.average(period.days / 7)}` : range
}
