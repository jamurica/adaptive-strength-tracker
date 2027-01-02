import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import type { YearData, YearDay } from '../src/types'
import { dayAfterKey, dayText, levelOf, levelText, monthPlaces, neighbourYears, setLevels, weekdayOf, yearCells } from '../src/year-format'

const day = (name: string, workouts: number, sets: number, cardio = 0): YearDay => ({ day: name, workouts, sets, cardio })
const data = (year: number, changes: Partial<YearData> = {}): YearData => ({
  year, until: `${year}-12-31`, years: [year], days: [], totals: { workouts: 0, weeks: 0, sets: 0, cardio: 0 }, months: [], lighter_weeks: [], ...changes,
})
const cell = (found: YearData, name: string) => yearCells(found).find((item) => item.day === name)!

describe('the cells of a year', () => {
  it('are one for each day, in weeks from Monday', () => {
    for (const [year, days, weeks] of [[2026, 365, 53], [2027, 365, 53], [2028, 366, 53], [2012, 366, 54]]) {
      const cells = yearCells(data(year))
      expect([cells.length, cells.at(-1)!.week]).toEqual([days, weeks])
      expect([cells[0].day, cells.at(-1)!.day]).toEqual([`${year}-01-01`, `${year}-12-31`])
      expect(new Set(cells.map(({ day }) => day)).size).toBe(days)
      for (const item of cells) expect(item.weekday).toBe(weekdayOf(item.day))
      for (const [index, item] of cells.slice(1).entries()) expect(item.week - cells[index].week).toBe(item.weekday === 0 ? 1 : 0)
    }
    // January 1, 2027 is a Friday and February 29, 2028 a Tuesday.
    expect([cell(data(2027), '2027-01-01').weekday, cell(data(2028), '2028-02-29').weekday]).toEqual([4, 1])
  })

  it('name each month once, at the week of its first day', () => {
    expect(monthPlaces(yearCells(data(2027))).map(({ month, week }) => `${month} ${week}`).slice(0, 3)).toEqual(['Jan 1', 'Feb 6', 'Mar 10'])
    expect(monthPlaces(yearCells(data(2027)))).toHaveLength(12)
  })

  it('know what is after today and what is in a lighter week', () => {
    const week = { id: 'x', starts_on: '2026-12-29', ends_on: '2027-01-04', state: 'past' as const, workouts: 1, can_end: false, keeps_today: false }
    const cells = yearCells(data(2027, { until: '2027-01-02', lighter_weeks: [week] }))
    expect(cells.filter((item) => !item.later).map((item) => item.day)).toEqual(['2027-01-01', '2027-01-02'])
    expect(cells.filter((item) => item.lighter)).toHaveLength(4)
  })
})

describe('the colour', () => {
  it('follows only the counted sets', () => {
    expect([1, 9, 10, 14, 15, 19, 20, 60].map((sets) => levelOf(day('', 1, sets)))).toEqual([1, 1, 2, 2, 3, 3, 4, 4])
    expect(levelOf(day('', 3, 12, 4))).toBe(levelOf(day('', 1, 12)))
    expect([levelOf(day('', 1, 0)), levelOf(day('', 0, 0, 2)), levelOf(undefined)]).toEqual([0, null, null])
    expect(setLevels.map(levelText)).toEqual(['1–9', '10–14', '15–19', '20 or more'])
  })
})

describe('the words of a day', () => {
  const found = data(2026, { days: [day('2026-12-01', 2, 24, 1), day('2026-12-02', 1, 1), day('2026-12-03', 0, 0, 2)] })
  it('have the date, the sets and the cardio', () => {
    expect(dayText(cell(found, '2026-12-01'))).toBe('Tuesday, December 1, 2026: 2 workouts with 24 counted sets · 1 cardio entry')
    expect(dayText(cell(found, '2026-12-02'))).toBe('Wednesday, December 2, 2026: 1 workout with 1 counted set')
    expect(dayText(cell(found, '2026-12-03'))).toBe('Thursday, December 3, 2026: 2 cardio entries')
    expect(dayText({ ...cell(found, '2026-12-04'), lighter: true })).toBe('Friday, December 4, 2026: nothing logged · day of a lighter week')
  })

  it('count no run, give no reward and blame nobody', () => {
    const words = (value: unknown): string[] => typeof value === 'string' ? [value]
      : typeof value === 'function' ? [String((value as (...values: unknown[]) => unknown)(2, 3))] : Object.values(value as object).flatMap(words)
    expect(words(messages.year).join('\n')).not.toMatch(/streak|in a row|best|record|great|good|bad|miss|lost|only \d|should|goal|keep|progress|consisten/i)
  })
})

describe('the steps', () => {
  it('between years go to the nearest one with something', () => {
    expect(neighbourYears({ year: 2024, years: [2022, 2025, 2026] })).toEqual({ before: 2022, after: 2025 })
    expect(neighbourYears({ year: 2026, years: [2022, 2025, 2026] })).toEqual({ before: 2025, after: null })
    expect(neighbourYears({ year: 2027, years: [] })).toEqual({ before: null, after: null })
  })

  it('of the keys follow the picture, a week as a column or as a row', () => {
    const step = (key: string, across: number, from = '2026-06-10') => dayAfterKey(key, from, across, '2026-01-01', '2026-12-16')
    expect(['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].map((key) => step(key, 7))).toEqual(['2026-06-17', '2026-06-03', '2026-06-11', '2026-06-09'])
    expect(['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].map((key) => step(key, 1))).toEqual(['2026-06-11', '2026-06-09', '2026-06-17', '2026-06-03'])
    expect([step('Home', 7), step('End', 7), step('Tab', 7)]).toEqual(['2026-01-01', '2026-12-16', null])
    expect([step('ArrowRight', 7, '2026-12-14'), step('ArrowUp', 7, '2026-01-01')]).toEqual(['2026-12-14', '2026-01-01'])
  })
})
