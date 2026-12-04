import { describe, expect, it } from 'vitest'
import { calendarDays, dateKey, fromDateKey, shiftMonth } from '../src/dates'

describe('training calendar', () => {
  it('retains the local calendar day when converting API dates', () => {
    expect(dateKey(fromDateKey('2026-03-29'))).toBe('2026-03-29')
    expect(dateKey(fromDateKey('0004-02-29'))).toBe('0004-02-29')
  })

  it('aligns the calendar to Monday and shows leap day', () => {
    const february = shiftMonth(fromDateKey('2024-01-31'), 1)
    const days = calendarDays(february)
    expect(days.slice(0, 3)).toEqual([null, null, null])
    expect(dateKey(days[3]!)).toBe('2024-02-01')
    expect(dateKey(days.at(-1)!)).toBe('2024-02-29')
  })
})
