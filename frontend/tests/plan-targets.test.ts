import { describe, expect, it } from 'vitest'
import { shownSteps, targetBrief, targetNotes } from '../src/plan-targets-format'
import type { MeasuredSet, PlanTarget } from '../src/types'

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
  next_load_kg: 97.5, ends_early: false, proposed_load_kg: 95,
}

describe('steps to a target', () => {
  it('marks the done ones and the next one', () => {
    expect(shownSteps(bench)).toEqual([
      { load: '92.5 kg', state: 'done', note: 'start' },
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
      'You had done this before you set the target: 110 kg × 6 on Dec 1, 2026.',
    ])
    expect(targetNotes({ ...none, state: 'not_comparable', group: { ...group, loading_convention: 'per_hand' } })).toEqual([
      expect.stringContaining('“Total load”, but you log the exercise as “Per hand”'),
    ])
    expect(targetNotes({ ...none, state: 'not_comparable', group: { ...group, loading_convention: 'unknown' } })).toEqual([
      expect.stringContaining('not known'),
    ])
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
