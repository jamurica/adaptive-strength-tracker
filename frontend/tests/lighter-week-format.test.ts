import { describe, expect, it } from 'vitest'
import { addDays } from '../src/dates'
import { lastDayFrom, nextFirstDay, ordinaryText, weekLine, weekOf, weekSummary } from '../src/lighter-week-format'
import { noteText } from '../src/goals-format'
import { mainReason, reasonText } from '../src/progression-format'
import type { LighterWeek, LighterWeeks, PlanItem } from '../src/types'

const week = (starts_on: string, ends_on: string, state: LighterWeek['state'], workouts = 0): LighterWeek => (
  { id: starts_on, starts_on, ends_on, state, workouts, can_end: state === 'current', keeps_today: false }
)
const past = week('2026-10-05', '2026-10-11', 'past', 2)
const current = week('2026-12-24', '2026-12-30', 'current', 1)
const upcoming = week('2026-12-31', '2027-01-06', 'upcoming')
const list = (...weeks: LighterWeek[]): LighterWeeks => ({ today: '2026-12-27', load_percent: 90, sets_percent: 60, weeks })

describe('the days of a lighter week', () => {
  it('has 7 days, also over the end of a month and a change of the clock', () => {
    expect(lastDayFrom('2026-12-27')).toBe('2027-01-02')
    expect(lastDayFrom('2028-02-26')).toBe('2028-03-03')
    expect([addDays('2026-10-22', 6), addDays('2026-03-28', 1), addDays('2027-01-01', -1)])
      .toEqual(['2026-10-28', '2026-03-29', '2026-12-31'])
  })

  it('finds the week of a day, with its first and last day', () => {
    const weeks = list(current, past)
    expect(weekOf(weeks, '2026-12-24')).toBe(current)
    expect(weekOf(weeks, '2026-12-30')).toBe(current)
    expect([weekOf(weeks, '2026-12-23'), weekOf(weeks, '2026-12-31')]).toEqual([null, null])
  })

  it('offers today, or the day after the last week that has not passed', () => {
    expect(nextFirstDay(list(past))).toBe('2026-12-27')
    expect(nextFirstDay(list(current, past))).toBe('2026-12-31')
    expect(nextFirstDay(list(upcoming, current))).toBe('2027-01-07')
  })

  it('names the week that is on, then the next one ahead', () => {
    expect(weekSummary(list(past))).toBe('Lighter week')
    expect(weekSummary(list(upcoming, current))).toBe('Lighter week until Dec 30, 2026')
    expect(weekSummary(list(week('2027-02-01', '2027-02-07', 'upcoming'), upcoming))).toBe('Lighter week from Dec 31, 2026')
    expect(weekLine(past)).toBe('Oct 5, 2026 – Oct 11, 2026 · 2 workouts')
    expect(weekLine(current)).toBe('Dec 24, 2026 – Dec 30, 2026 · 1 workout')
  })
})

describe('the ordinary target beside the lighter one', () => {
  const item: Pick<PlanItem, 'group' | 'ordinary' | 'load_kg' | 'target_reps'> = {
    group: {
      exercise_id: 'bench', exercise_name: 'Barbell Bench Press', equipment_id: null, equipment_name: null,
      loading_convention: 'total', execution: 'bilateral', load_basis: 'recorded',
    },
    load_kg: 90, target_reps: 6, ordinary: { sets: 4, target_reps: 6, target_rir: 2, load_kg: 100 },
  }

  it('says the sets, the load and the reserve', () => {
    expect(ordinaryText(item)).toBe('On an ordinary day: 4 sets, 100 kg, RIR 2.')
    expect(ordinaryText({ ...item, ordinary: null })).toBeNull()
  })

  it('says when no lighter load exists, and how many repetitions there are otherwise', () => {
    expect(ordinaryText({ ...item, load_kg: 100, target_reps: 5 }))
      .toBe('On an ordinary day: 4 sets, 100 kg, aim 6 reps, RIR 2. There is no lighter load.')
  })

  it('names no load where the ordinary target has none', () => {
    const bodyWeight = { ...item, load_kg: null, target_reps: 8, ordinary: { sets: 3, target_reps: 11, target_rir: 1.5, load_kg: null } }
    expect(ordinaryText(bodyWeight)).toBe('On an ordinary day: 3 sets, aim 11 reps, RIR 1.5.')
    const unknown = { ...item, load_kg: null, target_reps: null, ordinary: { sets: 2, target_reps: null, target_rir: 3, load_kg: null } }
    expect(ordinaryText(unknown)).toBe('On an ordinary day: 2 sets, RIR 3.')
  })
})

describe('sessions of a lighter week that are left out', () => {
  const left = { code: 'lighter_sessions', params: { sessions: 2 } }

  it('are named in the explanation, never as the main reason', () => {
    expect(reasonText(left, 'total')).toBe('2 sessions of a lighter week are left out here, so the target goes on from the ones before them.')
    expect(reasonText({ ...left, params: { sessions: 1 } }, 'total')).toMatch(/^1 session of a lighter week is left out here/)
    const aim = { code: 'add_reps', params: { aim: 7, high: 8, sessions_at_load: 2 } }
    expect(mainReason([left, aim], 'total', 'increase_reps')).toBe(reasonText(aim, 'total'))
    // Also where the action has no reason of its own in the list.
    expect(mainReason([left, { code: 'no_estimate', params: { why: 'high_reps' } }], 'total', 'recalibrate')).toMatch(/^Too many/)
  })

  it('are named on a goal', () => {
    expect(noteText(left)).toBe('2 sessions of lighter weeks are left out of the level, the pace and the chart.')
  })
})
