import { describe, expect, it } from 'vitest'
import { goalOf, shownSteps, targetBrief, targetNotes, targetPace } from '../src/plan-targets-format'
import type { MeasuredSet, PlanTarget, PlanTargetPace } from '../src/types'

const set = (weight: number, day: string, repetitions = 5): MeasuredSet => ({
  performed_on: day, workout_id: 'w', set_id: 's', weight_kg: weight, repetitions, load_kg: weight,
})

const group = {
  exercise_id: 'bench', exercise_name: 'Barbell Bench Press', equipment_id: null, equipment_name: null,
  loading_convention: 'total', execution: 'bilateral', load_basis: 'recorded',
} as const

const bench: PlanTarget = {
  module: 'A', line: 0, exercise_id: 'bench', exercise_name: 'Barbell Bench Press', target_load_kg: 100, loading_convention: 'total',
  repetitions: 5, state: 'underway', group, start: set(92.5, '2026-12-07'), reached: null,
  steps: [{ load_kg: 95, done: set(95, '2026-12-14') }, { load_kg: 97.5, done: null }, { load_kg: 100, done: null }],
  next_load_kg: 97.5, ends_early: false, proposed_load_kg: 95, best: set(95, '2026-12-14'), now_lower: false,
  target_by: null, pace: null, goal_id: null,
}

const weekly = (per_week: number, pct_per_week: number) => ({ per_week, pct_per_week, origin: null })
const paced = (pace: Partial<PlanTargetPace>): PlanTarget => ({
  ...bench, target_by: '2027-03-31',
  pace: { state: 'too_little_data', needed: null, recent: null, reasons: [], notes: [], sessions_missing: null, too_rare_days: null, ...pace },
})

describe('steps to a target', () => {
  it('marks the done ones and the next one', () => {
    expect(shownSteps(bench)).toEqual([
      { load: '92.5 kg', state: 'done', note: 'start Dec 7, 2026' },
      { load: '95 kg', state: 'done', note: 'done Dec 14, 2026' },
      { load: '97.5 kg', state: 'next', note: 'next' },
      { load: '100 kg', state: 'open', note: 'not done yet' },
    ])
    expect(targetNotes(bench)).toEqual(['Next step: 97.5 kg. AST proposes 95 kg for now.'])
    expect(targetNotes({ ...bench, proposed_load_kg: 97.5 })).toEqual(['Next step: 97.5 kg. AST proposes it already.'])
    expect(targetBrief(bench)).toBe('Plan target: 100 kg × 5 · next step 97.5 kg')
  })

  it('counts the steps far from the next one', () => {
    const loads = Array.from({ length: 20 }, (_, index) => 52.5 + index * 2.5)
    const long = { ...bench, start: set(50, '2026-12-01'), steps: loads.map((load_kg) => ({ load_kg, done: load_kg <= 70 ? set(load_kg, '2026-12-07') : null })), next_load_kg: 72.5 }
    expect(shownSteps(long).map((step) => 'hidden' in step ? step.hidden : step.load)).toEqual([
      '50 kg', 6, '67.5 kg', '70 kg', '72.5 kg', '75 kg', '77.5 kg', 8, '100 kg',
    ])
  })

  it('says why there are no steps', () => {
    const none = { ...bench, start: null, steps: [], next_load_kg: null }
    expect(targetNotes({ ...none, state: 'no_history', group: null })).toEqual([expect.stringContaining('No completed set yet')])
    expect(targetNotes({ ...none, state: 'done_before', reached: set(110, '2026-12-01', 6) })).toEqual([
      'You had done this before you set the target: 110 kg × 6 on Dec 1, 2026.', 'AST proposes 95 kg for now.',
    ])
    expect(targetNotes({ ...none, state: 'not_comparable', group: { ...group, loading_convention: 'per_hand' } })).toEqual([
      expect.stringContaining('“Total load”, but you log the exercise as “Per hand”'),
    ])
    expect(targetNotes({ ...none, state: 'not_comparable', group: { ...group, loading_convention: 'unknown' } })).toEqual([
      expect.stringContaining('not known'),
    ])
  })

  it('never says that a former result is the level of today', () => {
    const done = { ...bench, start: null, steps: [], next_load_kg: null, reached: set(100, '2026-10-01'), best: set(100, '2026-10-01') }
    for (const state of ['done_before', 'reached'] as const) {
      const [result, today] = targetNotes({ ...done, state, proposed_load_kg: 85, now_lower: true })
      expect(result).toContain('100 kg × 5 on Oct 1, 2026.')
      expect(today).toBe('The result counts, but it is not your level today: your next workout has 85 kg, clearly below it.')
      // A lighter load that is not clearly lower is only named, and one at the target needs no word.
      expect(targetNotes({ ...done, state, proposed_load_kg: 95 })[1]).toBe('AST proposes 95 kg for now.')
      expect(targetNotes({ ...done, state, proposed_load_kg: 100 })).toHaveLength(1)
      expect(targetNotes({ ...done, state, proposed_load_kg: null })).toHaveLength(1)
    }
    expect(targetBrief({ ...done, state: 'reached', now_lower: true })).toBe('Plan target: 100 kg × 5 · done Oct 1, 2026, clearly lower now')
    // On the way to a target the same is said about the best step.
    expect(targetNotes({ ...bench, proposed_load_kg: 82.5, now_lower: true })).toEqual([
      'Next step: 97.5 kg. AST proposes 82.5 kg for now.',
      'Your next workout is clearly below your best result here: 95 kg × 5 on Dec 14, 2026. The done steps stay, but they are not your level today.',
    ])
    // More assistance is the easier way.
    const assisted = { ...done, state: 'reached', loading_convention: 'assistance', target_load_kg: 10, reached: set(10, '2026-10-01') } as const
    expect(targetNotes({ ...assisted, proposed_load_kg: 12.5 })[1]).toBe('AST proposes 12.5 kg assistance for now.')
    expect(targetNotes({ ...assisted, proposed_load_kg: 7.5 })).toHaveLength(1)
  })

  it('names a target between two loads, and loads that end before it', () => {
    const between = { ...bench, target_load_kg: 99 }
    expect(targetNotes(between)[1]).toBe('99 kg is not one of the available loads. 100 kg is the first one that reaches it.')
    const short = { ...bench, target_load_kg: 120, ends_early: true }
    expect(targetNotes(short)[1]).toBe('The loads of this device end at 100 kg.')
  })

  it('writes loads as they are logged', () => {
    const assisted: PlanTarget = {
      ...bench, loading_convention: 'assistance', target_load_kg: 0, start: set(5, '2026-12-01'), proposed_load_kg: 5,
      steps: [{ load_kg: 2.5, done: null }, { load_kg: 0, done: null }], next_load_kg: 2.5,
    }
    expect(shownSteps(assisted).map((step) => 'load' in step && step.load)).toEqual(['5 kg assistance', '2.5 kg assistance', 'no assistance'])
    expect(targetBrief({ ...bench, state: 'reached', reached: set(100, '2026-12-20') })).toBe('Plan target: 100 kg × 5 · done Dec 20, 2026')
  })
})

describe('the pace to the date of a target', () => {
  const both = { needed: weekly(0.584, 0.52), recent: weekly(0.954, 0.85) }

  it('compares the past with the date in one sentence and its facts', () => {
    expect(targetPace(bench)).toBeNull()
    const faster = targetPace(paced({ state: 'faster', ...both }))!
    expect(faster.verdict).toBe('Your recent pace is faster than needed.')
    expect(faster.facts).toHaveLength(1)
    expect(faster.facts[0]).toMatch(/^Needed by Mar 31, 2027: \+0\.58 kg.* Recently: \+0\.95 kg.*\(\+0\.85%\)\.$/)
    expect(targetPace(paced({ state: 'about', ...both }))!.verdict).toBe('Your recent pace is about as needed.')
    const slower = targetPace(paced({ state: 'slower', ...both, notes: [{ code: 'low_confidence_series', params: {} }] }))!
    expect([slower.verdict, slower.facts.length]).toEqual(['Your recent pace is slower than needed.', 2])
  })

  it('says how many sessions are missing', () => {
    const few = paced({ sessions_missing: 1, reasons: [{ code: 'few_sessions', params: { points: 5, required: 6, days: 84 } }] })
    expect(targetPace(few)).toEqual({
      verdict: 'Target date Mar 31, 2027: too little data to compare your pace. At least 1 more session with this exercise needed.', facts: [],
    })
    const stale = targetPace(paced({ sessions_missing: 4, reasons: [{ code: 'no_recent_session', params: { days: 40 } }] }))!
    expect(stale.verdict).toContain('At least 4 more sessions')
    expect(stale.facts).toEqual(['The last session in this range was 40 days ago.'])
    expect(targetPace(paced({ sessions_missing: 2, too_rare_days: 21 }))!.verdict).toContain('about every 21 days. That is too rare')
  })

  it('has an answer when there is nothing to compare', () => {
    expect(targetPace(paced({ state: 'level_there' }))!.verdict).toContain('already high enough')
    expect(targetPace(paced({ state: 'date_passed' }))!.verdict).toBe('The target date Mar 31, 2027 has passed. The steps stay.')
    expect(targetPace(paced({ state: 'date_today' }))!.verdict).toBe('The target date Mar 31, 2027 is today, so no time is left to compare your pace.')
    const reps = targetPace(paced({ state: 'not_measurable', reasons: [{ code: 'reps_above_estimation_range', params: { repetitions: 12, max: 10 } }] }))!
    expect(reps.facts).toEqual(['The target needs 12 reps, and the 1RM can be estimated from up to 10.'])
  })

  it('never speaks of a chance', () => {
    const states = ['faster', 'about', 'slower', 'level_there', 'date_today', 'date_passed', 'too_little_data', 'not_measurable'] as const
    const said = states.map((state) => JSON.stringify(targetPace(paced({ state, ...both, sessions_missing: 3 })))).join(' ')
    expect(said).not.toMatch(/chance|likely|probab|will reach|expected|on track/i)
  })

  it('makes an ordinary goal only from a target with a date that is still ahead', () => {
    const target = paced({ state: 'faster', ...both })
    expect(goalOf(target)).toEqual({
      exercise_id: 'bench', equipment_id: null, loading_convention: 'total', execution: 'bilateral', goal_type: 'load_for_reps',
      target_load_kg: 100, target_repetitions: 5, deadline: '2027-03-31', priority: 2, planned_sessions_per_week: null, notes: null,
    })
    expect(goalOf(bench)).toBeNull()
    expect(goalOf({ ...target, goal_id: 'goal' })).toBeNull()
    expect(goalOf(paced({ state: 'date_passed' }))).toBeNull()
    expect(goalOf(paced({ state: 'date_today' }))).toBeNull()
    expect(goalOf({ ...target, state: 'reached', pace: null })).toBeNull()
    expect(goalOf({ ...target, state: 'no_history', group: null })).toBeNull()
  })
})
