import { describe, expect, it } from 'vitest'
import {
  cardioTotalsText, logStartText, measuredRecords, monthChoices, monthName, noComparisonText, otherEstimates, percentText,
  periodName, printSize, shiftedMonth, spreadText,
} from '../src/month-format'
import type { MonthSummaryData, PersonalRecord, RecordMetric } from '../src/types'

const count = (previous: number, current: number) => ({ previous, current, difference: null })

function summary(changes: Partial<MonthSummaryData> = {}): MonthSummaryData {
  return {
    month: '2026-12', latest_month: '2027-02', first_month: '2026-11', finished: true, comparable: true, log_starts_on: null,
    workouts: count(8, 9), ...changes,
  } as MonthSummaryData
}

function record(metric: RecordMetric, value: number, at: Partial<PersonalRecord> = {}): PersonalRecord {
  return {
    metric, value, kind: metric.endsWith('e1rm') ? 'estimated' : 'measured', unit: metric === 'reps_at_weight' ? 'reps' : 'kg',
    at_weight_kg: null, at_repetitions: null, performed_on: '2026-12-10',
    previous: { value: value - 1, performed_on: '2026-11-10', body_mass_kg: null }, improvement: 1,
    improvement_from_body_mass_only: false, holders: [], ...at,
  }
}

describe('months', () => {
  it('goes over the turn of a year in both directions', () => {
    expect(shiftedMonth('2026-12', 1)).toBe('2027-01')
    expect(shiftedMonth('2027-01', -1)).toBe('2026-12')
    expect(shiftedMonth('2026-05', -17)).toBe('2024-12')
    expect(monthName('2026-12')).toBe('December 2026')
  })

  it('offers every month since the first entry, and always the one that is shown', () => {
    expect(monthChoices(summary())).toEqual(['2027-02', '2027-01', '2026-12', '2026-11'])
    expect(monthChoices(summary({ first_month: null }))).toEqual(['2027-02', '2027-01', '2026-12'])
    expect(monthChoices(summary({ month: '2026-10' })).at(-1)).toBe('2026-10')
  })

  it('names an unfinished month by its days', () => {
    const period = { start: '2026-12-01', end: '2026-12-12', days: 12 }
    expect(periodName(period, true)).toBe('December 2026')
    expect(periodName(period, false).replace(/\s/g, ' ')).toBe('Dec 1 – 12, 2026')
  })
})

describe('why there are no changes', () => {
  it('says nothing for two whole months with workouts', () => {
    expect(noComparisonText(summary())).toBeNull()
  })

  it('names the unfinished month, or the one without a workout', () => {
    expect(noComparisonText(summary({ comparable: false, finished: false })))
      .toBe('December 2026 is not over. It stands beside the same days of November 2026, without changes: they are shown when the month is over.')
    expect(noComparisonText(summary({ comparable: false, workouts: count(0, 9) }))).toContain('November 2026 has no workout')
    expect(noComparisonText(summary({ comparable: false, workouts: count(9, 0) }))).toContain('December 2026 has no workout')
  })

  it('says which month the first workout cuts short', () => {
    expect(logStartText(summary())).toBeNull()
    expect(logStartText(summary({ log_starts_on: '2026-11-20' }))).toBe('The log starts on Nov 20, 2026, so November 2026 is not a whole month.')
  })
})

describe('records of a month', () => {
  it('starts with the heaviest load and leaves estimates out', () => {
    const found = measuredRecords([
      record('raw_e1rm', 130), record('weight_at_reps', 95, { at_repetitions: 8 }), record('weight', 105),
      record('weight_at_reps', 105, { at_repetitions: 1 }), record('set_volume', 800),
    ])
    expect(found.map((item) => [item.metric, item.value])).toEqual([['weight', 105], ['weight_at_reps', 95]])
  })

  it('takes the record with the heaviest weight when no load is one', () => {
    const found = measuredRecords([
      record('weight_at_reps', 80, { at_repetitions: 10 }), record('reps_at_weight', 6, { at_weight_kg: 85 }),
      record('reps_at_weight', 12, { at_weight_kg: 60 }),
    ])
    expect(found[0].at_weight_kg).toBe(85)
    expect(found).toHaveLength(3)
    expect(measuredRecords([record('raw_e1rm', 130)])).toEqual([])
  })
})

describe('texts', () => {
  it('adds up cardio and says what the sums leave out', () => {
    expect(cardioTotalsText({ entries: 0, duration_s: 0, distance_m: 0, without_duration: 0, without_distance: 0 }, 'run')).toBe('—')
    expect(cardioTotalsText({ entries: 3, duration_s: 5400, distance_m: 5000, without_duration: 0, without_distance: 1 }, 'run'))
      .toBe('3 entries · 1 h 30 min · 5 km · 1 without a distance')
    // Without any time in the sums there is nothing to complete.
    expect(cardioTotalsText({ entries: 1, duration_s: 0, distance_m: 600, without_duration: 1, without_distance: 0 }, 'pool'))
      .toBe('1 entry · 600 m')
  })

  it('shows a change with its sign and a spread without one', () => {
    expect([percentText(7.4), percentText(-10), spreadText(2)]).toEqual(['+7.4%', '-10%', '2%'])
  })

  it('counts the exercises that are not in the table', () => {
    const none = { changes: [], within_spread: 0, body_mass_only: 0, few_sessions: 0, spread_unknown: 0 }
    expect(otherEstimates(none)).toEqual([])
    const changes = Array.from({ length: 7 }, () => ({})) as NonNullable<MonthSummaryData['estimates']>['changes']
    expect(otherEstimates({ ...none, changes, within_spread: 1 })).toEqual([
      '2 more exercises changed by more than the usual spread.', '1 exercise stayed within the usual spread.',
    ])
  })
})

describe('the printed page', () => {
  it('needs a smaller text only for a long month', () => {
    const short = summary({ muscles: [], plan: null, records: [], estimates: null, cardio: [], lighter_weeks: [], previous_lighter_weeks: [] })
    const many = <T,>(length: number) => Array.from({ length }, () => ({})) as T[]
    const withRecords = (length: number, exercise_name: string, equipment_name: string | null = null) => Array.from({ length }, () => ({
      group: { exercise_name, equipment_name, loading_convention: 'total', execution: 'bilateral' }, records: [record('weight', 100)],
    })) as unknown as MonthSummaryData['records']
    expect(printSize(short)).toBe('')
    expect(printSize({ ...short, muscles: many(20) })).toBe('')
    expect(printSize({ ...short, records: withRecords(40, 'Leg Press') })).toBe('')
    expect(printSize({ ...short, muscles: many(31) })).toBe('month-long')
    expect(printSize({ ...short, records: withRecords(10, 'Leg Press'), cardio: many(12) })).toBe('month-longer')
    // An estimate alone is no line on the page, and a long name takes more of them.
    expect(printSize({ ...short, records: withRecords(10, 'Leg Press').map((item) => ({ ...item, records: [record('raw_e1rm', 130)] })) })).toBe('')
    expect(printSize({ ...short, records: withRecords(10, 'Synthetic press '.repeat(5), 'Synthetic station '.repeat(5)) })).toBe('month-long')
    expect(printSize({ ...short, records: withRecords(10, 'Synthetic press '.repeat(5), 'Synthetic station '.repeat(5)), cardio: many(25) })).toBe('month-longest')
  })
})
