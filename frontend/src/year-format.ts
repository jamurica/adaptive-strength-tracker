import { addDays, dateKey, formatDate, fromDateKey } from './dates'
import { messages } from './messages'
import type { YearData, YearDay } from './types'

const copy = messages.year

/** The colour says only how many counted sets a day has. The limits are the same in every year. */
export const setLevels = [
  { from: 1, to: 9 }, { from: 10, to: 14 }, { from: 15, to: 19 }, { from: 20, to: null },
]

/** 0: a workout without a counted set. Null: no workout. */
export function levelOf(day: YearDay | undefined): number | null {
  if (!day || day.workouts === 0) return null
  return setLevels.filter(({ from }) => day.sets >= from).length
}

export const levelText = ({ from, to }: (typeof setLevels)[number]) => to === null ? copy.orMore(from) : copy.between(from, to)

/** Monday is 0. */
export const weekdayOf = (day: string) => (fromDateKey(day).getDay() + 6) % 7

export interface YearCell {
  day: string
  /** The column of the week in a wide calendar and its row in a narrow one, from 1. */
  week: number
  weekday: number
  /** After today. Nothing can be there yet. */
  later: boolean
  lighter: boolean
  data: YearDay | undefined
}

/** One cell for each day, in weeks from Monday. The first and the last week have only the days of this year. */
export function yearCells(data: YearData): YearCell[] {
  const first = `${String(data.year).padStart(4, '0')}-01-01`
  const before = weekdayOf(first)
  const found = new Map(data.days.map((item) => [item.day, item]))
  const cells: YearCell[] = []
  for (let index = 0, day = first; day.slice(0, 4) === first.slice(0, 4) && index < 366; index += 1, day = addDays(day, 1)) {
    cells.push({
      day,
      week: Math.floor((before + index) / 7) + 1,
      weekday: (before + index) % 7,
      later: day > data.until,
      lighter: data.lighter_weeks.some((week) => week.starts_on <= day && day <= week.ends_on),
      data: found.get(day),
    })
  }
  return cells
}

/** The week in which each month begins, for its name. */
export function monthPlaces(cells: YearCell[]): { month: string; week: number }[] {
  return cells.filter(({ day }) => day.endsWith('-01')).map(({ day, week }) => ({ month: formatDate(day, { month: 'short' }), week }))
}

/** "Tuesday, December 1, 2026: 2 workouts, 24 sets · 1 cardio entry · lighter week" */
export function dayText({ day, data, lighter }: YearCell): string {
  const facts = [
    data && data.workouts > 0 && copy.workoutSets(data.workouts, data.sets),
    data && data.cardio > 0 && copy.cardioEntries(data.cardio),
    !data && copy.nothing,
    lighter && copy.lighterDay,
  ].filter(Boolean)
  return `${formatDate(day, { dateStyle: 'full' })}: ${facts.join(' · ')}`
}

/** The nearest years with a workout or cardio, before and after the shown one. */
export function neighbourYears({ year, years }: Pick<YearData, 'year' | 'years'>): { before: number | null; after: number | null } {
  return { before: years.filter((item) => item < year).at(-1) ?? null, after: years.find((item) => item > year) ?? null }
}

/** The day that a key leads to, or null for another key. `across` is the step to the right: 7 in a wide calendar. */
export function dayAfterKey(key: string, day: string, across: number, first: string, last: string): string | null {
  const down = across === 7 ? 1 : 7
  const steps: Record<string, number> = { ArrowRight: across, ArrowLeft: -across, ArrowDown: down, ArrowUp: -down }
  if (key === 'Home') return first
  if (key === 'End') return last
  if (!(key in steps)) return null
  const next = addDays(day, steps[key])
  return next < first || next > last ? day : next
}

export const today = () => dateKey(new Date())
