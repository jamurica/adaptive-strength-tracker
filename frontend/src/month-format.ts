import { differenceText, formatNumber } from './analytics-format'
import { distanceText, durationText } from './cardio-format'
import { formatDate, fromDateKey } from './dates'
import { locale, messages } from './messages'
import { headlineRecords } from './records-format'
import type { AnalysisPeriod, CardioKind, CardioTotals, Difference, MonthSummaryData, PersonalRecord } from './types'

const copy = messages.month
const percentFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 1, signDisplay: 'exceptZero' })

/** How many lines fit on one printed page together with everything else. */
export const PRINTED_EXERCISES = 10
export const SHOWN_CHANGES = 5
/** The lines that fit into a printed column in the usual size of the text, and in the smaller one. */
const USUAL_LINES = 46
const SMALLER_LINES = 56

/** "December 2026" for `2026-12`. */
export function monthName(month: string): string {
  return formatDate(`${month}-01`, { month: 'long', year: 'numeric' })
}

export function shiftedMonth(month: string, amount: number): string {
  const [year, number] = month.split('-').map(Number)
  const index = year * 12 + number - 1 + amount
  return `${String(Math.floor(index / 12)).padStart(4, '0')}-${String(index % 12 + 1).padStart(2, '0')}`
}

/** Every month from the first with an entry to the present one, the newest first. The shown one is always there. */
export function monthChoices({ first_month: first, latest_month: latest, month }: MonthSummaryData): string[] {
  const start = first !== null && first < month ? first : month
  const months = []
  for (let item = latest; item >= start; item = shiftedMonth(item, -1)) months.push(item)
  return months
}

/** The heading of a column: the month, or the days of an unfinished one ("Dec 1 – 12, 2026"). */
export function periodName(period: AnalysisPeriod, finished: boolean): string {
  if (finished) return formatDate(period.start, { month: 'long', year: 'numeric' })
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium' }).formatRange(fromDateKey(period.start), fromDateKey(period.end))
}

/** The same for a narrow column: "Dec 2026". Only finished months have a table with it. */
export function shortMonth(period: AnalysisPeriod): string {
  return formatDate(period.start, { month: 'short', year: 'numeric' })
}

export function changeText(difference: Difference | null): string {
  return difference === null ? messages.analytics.none : differenceText(difference, 'count')
}

export function percentText(value: number): string {
  return copy.percent(percentFormat.format(value))
}

export function spreadText(value: number): string {
  return copy.percent(formatNumber(value))
}

function rank(record: PersonalRecord): number {
  return record.metric === 'reps_at_weight' ? record.at_weight_kg ?? 0 : record.value
}

/**
 * The measured records of one exercise: first the heaviest load, or without one the record with the
 * heaviest weight, then the others. Estimates stand in a table of their own, because an estimated
 * record can be smaller than the usual spread.
 */
export function measuredRecords(records: PersonalRecord[]): PersonalRecord[] {
  const measured = headlineRecords(records).filter((record) => record.kind === 'measured')
  const main = measured.find((record) => record.metric === 'weight')
    ?? [...measured].sort((a, b) => rank(b) - rank(a))[0]
  return main ? [main, ...measured.filter((record) => record !== main)] : []
}

/** "4 entries · 1 h 30 min · 3.75 km", and what the sums leave out. */
export function cardioTotalsText(totals: CardioTotals, kind: CardioKind): string {
  if (totals.entries === 0) return messages.analytics.none
  return [
    messages.cardio.entries(totals.entries),
    totals.duration_s > 0 && durationText(totals.duration_s),
    totals.distance_m > 0 && distanceText(totals.distance_m, kind),
    totals.duration_s > 0 && totals.without_duration > 0 && copy.withoutTime(totals.without_duration),
    totals.distance_m > 0 && totals.without_distance > 0 && copy.withoutDistance(totals.without_distance),
  ].filter(Boolean).join(' · ')
}

/** Why there are no changes, or null when the two months are compared. */
export function noComparisonText(data: MonthSummaryData): string | null {
  if (data.comparable) return null
  const month = monthName(data.month)
  const before = monthName(shiftedMonth(data.month, -1))
  if (!data.finished) return copy.unfinished(month, before)
  return copy.nothingToCompare(data.workouts.current === 0 ? month : before)
}

/** The month that the first workout cuts short, or null when both are whole. */
export function logStartText({ log_starts_on: day }: MonthSummaryData): string | null {
  return day === null ? null : copy.logStarts(formatDate(day), monthName(day.slice(0, 7)))
}

/** Which exercises are not in the table of changes, and why. */
export function otherEstimates(estimates: NonNullable<MonthSummaryData['estimates']>): string[] {
  return ([
    [Math.max(0, estimates.changes.length - SHOWN_CHANGES), copy.others.more],
    [estimates.within_spread, copy.others.within],
    [estimates.body_mass_only, copy.others.bodyMass],
    [estimates.few_sessions, copy.others.few],
    [estimates.spread_unknown, copy.others.unknown],
  ] as const).filter(([value]) => value > 0).map(([value, text]) => text(value))
}

/** The class for a smaller printed text, when a column would not fit on the page. */
export function printSize(data: MonthSummaryData) {
  const { plan, records, estimates, cardio } = data
  const left = 16 + data.muscles.length + (plan ? plan.modules.length + 5 : 0)
    + (data.lighter_weeks.length + data.previous_lighter_weeks.length > 0 ? 4 : 0)
  const right = 3 * Math.min(records.length, PRINTED_EXERCISES) + 3 * Math.min(estimates?.changes.length ?? 0, SHOWN_CHANGES)
    + (estimates ? 9 : 0) + (cardio.length > 0 ? 2 + 2 * cardio.length : 0) + 3
  const lines = Math.max(left, right)
  if (lines <= USUAL_LINES) return ''
  return lines <= SMALLER_LINES ? 'month-long' : 'month-longer'
}
