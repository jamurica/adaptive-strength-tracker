import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import {
  changeLines, isWarning, itemOutcomeText, moduleTitle, nextWorkoutPath, noChoice, planNoteText, plannedAim, plannedLine, planOutcomeText,
  planReasonText, saveInput, shownNotes, similarText, sizeOption, withChoice, withCurrentProfile,
} from '../src/planning-format'
import type { PlanItem, WorkoutProposal } from '../src/types'

const item: PlanItem = {
  id: null,
  group: {
    exercise_id: 'bench', exercise_name: 'Barbell Bench Press', equipment_id: null, equipment_name: null,
    loading_convention: 'total', execution: 'bilateral', load_basis: 'recorded',
  },
  place: 'chest',
  sets: 3, rep_low: 5, rep_high: 8, target_reps: 6, target_rir: 2, load_kg: 82.5, needs_own_load: false, warm_ups: [],
  reasons: [], substitutes: [], replaced: [], avoided: false, outcome: null, trained_instead: null, plan: null, ordinary: null,
}
const proposal: WorkoutProposal = {
  id: null, status: null, as_of: '2026-12-24', version: 'ast-plan-v4', profile: 'hybrid', gym: null,
  size: {
    exercises: 6, sets: 3, sessions_per_week: 2.5, workouts: 8, exercises_chosen: true, sets_chosen: false,
    exercises_from_settings: false, sets_from_settings: false, sets_from_profile: false,
  },
  items: [item], notes: [], regions: [], decision_reason: null, created_at: null, decided_at: null, outcome: null, plan: null,
  lighter: null,
}
const reason = (code: string, params: Record<string, string | number | boolean | null> = {}) => ({ code, params })

describe('choices', () => {
  it('asks the server for its defaults until something is chosen', () => {
    expect(nextWorkoutPath(noChoice)).toBe('/planning/next-workout')
    expect(nextWorkoutPath({ ...noChoice, asOf: '2026-12-24', gym: 'any', exercises: 5, sets: 3 }))
      .toBe('/planning/next-workout?as_of=2026-12-24&gym=any&exercises=5&sets=3')
  })

  it('keeps asking for the profile in use after another choice', () => {
    const chosen = withChoice(noChoice, proposal, { currentProfile: true })
    expect(nextWorkoutPath({ ...noChoice, currentProfile: true })).toBe('/planning/next-workout?profile=current')
    expect(withChoice(chosen, proposal, { sets: 2 }).currentProfile).toBe(true)
  })

  it('proposes with the profile in use for the same day, but not for a day that has passed', () => {
    const asOf = (today: string) => withCurrentProfile(noChoice, proposal, today).asOf
    expect([asOf('2026-12-23'), asOf('2026-12-24'), asOf('2026-12-25')]).toEqual(['2026-12-24', '2026-12-24', null])
  })

  it('keeps the shown gym and size when one of them changes', () => {
    expect(withChoice(noChoice, proposal, { sets: 4 })).toEqual({ ...noChoice, gym: 'any', exercises: 6, sets: 4 })
    const atGym = { ...proposal, gym: { id: 'g', name: 'Synthetic gym' } }
    expect(withChoice(noChoice, atGym, { exercises: null })).toEqual({ ...noChoice, gym: 'g' })
  })

  it('leaves the gym and size to the waiting proposal when only the date changes', () => {
    expect(withChoice(noChoice, proposal, { asOf: '2026-12-26' })).toEqual({ ...noChoice, asOf: '2026-12-26' })
  })

  it('saves what the page shows', () => {
    expect(saveInput(proposal, true)).toEqual({
      as_of: '2026-12-24', gym_id: null, exercises: 6, sets: null, expected: ['bench'], accept: true,
    })
  })
})

describe('a module of an own plan', () => {
  const module = {
    plan_id: 'p', plan_name: 'Three days', revision: 1, module: 'B', module_name: 'Leg day', then: 'C', then_name: null,
  }
  const shown: WorkoutProposal = { ...proposal, plan: module, size: { ...proposal.size, exercises_chosen: false } }

  it('stays when another control changes', () => {
    expect(nextWorkoutPath({ ...noChoice, module: 'B' })).toBe('/planning/next-workout?module=B')
    expect(nextWorkoutPath({ ...noChoice, plan: 'off' })).toBe('/planning/next-workout?plan=off')
    expect(withChoice(noChoice, shown, { gym: 'g' }, true)).toEqual({ ...noChoice, gym: 'g', module: 'B' })
    expect(withChoice(noChoice, shown, { asOf: '2026-12-26' }, true)).toEqual({ ...noChoice, asOf: '2026-12-26', module: 'B' })
    // So does a workout without the plan.
    expect(withChoice(noChoice, proposal, { sets: 4 }, true)).toMatchObject({ plan: 'off', module: null, sets: 4 })
    expect(withCurrentProfile(noChoice, shown, '2026-12-24', true)).toMatchObject({ module: 'B', currentProfile: true })
  })

  it('is saved as the module, and another workout without one', () => {
    expect(saveInput(shown, false)).toMatchObject({ module: 'B', exercises: null, sets: null })
    expect('module' in saveInput(proposal, false)).toBe(false)
  })

  it('is named by its letter and its name', () => {
    expect([moduleTitle('B', 'Leg day'), moduleTitle('C', null)]).toEqual(['B Leg day', 'C'])
  })

  it('shows recorded results of a similar exercise without warm-ups', () => {
    const set = { status: 'completed' as const, repetitions: 5, rir: null, muscular_failure: null }
    const result = { group: item.group, performed_on: '2026-12-14', sets: [
      { ...set, set_type: 'warm_up' as const, weight_kg: 45 }, { ...set, set_type: 'working' as const, weight_kg: 92.5 },
    ] }
    expect(similarText(result)).toBe('Barbell Bench Press: 92.5 kg × 5 (Dec 14, 2026)')
    expect(similarText({ ...result, sets: result.sets.slice(0, 1) })).toContain('1 other set')
  })

  const inPlan: PlanItem = {
    ...item, plan: { planned_id: 'squat', planned_name: 'Barbell Back Squat', muscle: null, swapped: false, similar: [] },
  }
  it.each([
    [reason('plan_discomfort', { exercise_id: 'bench', discomfort: 3, days_since: 2 }), 'Discomfort 3 of 5, recorded 2 days before. Decide whether to train this exercise.'],
    [reason('plan_discomfort', { exercise_id: 'squat', discomfort: 3, days_since: 0 }), 'Barbell Back Squat: discomfort 3 of 5, recorded on that day. Decide whether to train it.'],
    [reason('plan_not_here'), 'This gym does not have it, and no similar exercise is available.'],
    [reason('plan_instead', { exercise_id: 'squat', why: 'gym' }), 'This gym does not have Barbell Back Squat. Your plan stays as it is.'],
    [reason('plan_instead', { exercise_id: 'squat', why: 'discomfort' }), 'Another exercise for this muscle, because of discomfort with Barbell Back Squat.'],
    [reason('plan_instead', { exercise_id: 'squat', why: 'swapped' }), 'Only for this workout, instead of Barbell Back Squat.'],
    [reason('plan_trained_recently', { region: 'chest', days_since: 1 }), 'Chest: also trained the day before.'],
    [reason('plan_trained_recently', { region: 'chest', days_since: 0 }), 'Chest: also trained on that day.'],
    [reason('plan_sets_kept', { sets: 4, suggested: 2 }), '4 sets from your plan. After your last sessions AST would do 2.'],
    [reason('plan_careful_start', { region: 'calves', days_since: 36, target_rir: 3 }), 'Calves: last trained 36 days ago, so leave RIR 3.'],
    [reason('plan_muscle_kept', { muscle: 'back' }), 'Your plan asks for back. The same exercise as last time.'],
    [reason('plan_muscle_chosen', { muscle: 'back' }), 'Your plan asks for back. AST chose this exercise and will keep it.'],
    [reason('plan_start_load', { load_kg: 14 }), 'The start load from your plan. You have not logged this exercise yet.'],
    [reason('plan_second_session', { days_since: 3 }), 'Worked out from the first session, 3 days ago. The usual rules begin with the next one.'],
    [reason('plan_second_session', { days_since: 3, far_load_kg: 4, far_share: 0.33, far_low: 8, far_repetitions: 17, far_estimated: true }),
      'Worked out from the first session, 3 days ago. The usual rules begin with the next one. The next load, 4 kg, is 33% heavier, and AST estimates fewer than 8 reps with it. The load rises once every set has 17 reps.'],
  ])('explains %o', (value, expected) => {
    expect(planReasonText(value, inPlan)).toBe(expected)
  })

  it('keeps warnings apart from explanations', () => {
    expect(['plan_discomfort', 'plan_not_here', 'plan_instead'].map((code) => isWarning(reason(code)))).toEqual([true, true, false])
    expect(planNoteText(reason('plan_muscle_empty', { muscle: 'adductors' })))
      .toBe('Your plan asks for adductors, but the library has no exercise for it.')
  })
})

describe('where the size comes from', () => {
  const size = { ...proposal.size, exercises_chosen: false }

  it('names the usual size, the own default, the profile and a choice', () => {
    const option = (change: Partial<typeof size>, part: 'exercises' | 'sets') => (
      sizeOption({ size: { ...size, ...change }, profile: 'strength' }, part)
    )
    expect(option({}, 'exercises')).toBe('Usual (6)')
    expect(option({ exercises_from_settings: true }, 'exercises')).toBe('Your default (6)')
    expect(option({ sets_from_profile: true }, 'sets')).toBe('Strength (3)')
    expect(option({ sets_from_profile: true }, 'exercises')).toBe('Usual (6)')
    expect(sizeOption(proposal, 'exercises')).toBe('Usual')
  })

  it('does not call a given size the default for a short history', () => {
    const notes = [reason('default_size'), reason('no_substitute', { exercises: 1 })]
    const codes = (change: Partial<typeof size>) => (
      shownNotes({ ...proposal, notes, size: { ...size, ...change } }).map((note) => note.code)
    )
    expect(codes({ exercises_from_settings: true })).toEqual(['default_size', 'no_substitute'])
    expect(codes({ exercises_from_settings: true, sets_from_settings: true })).toEqual(['no_substitute'])
    expect(codes({ exercises_from_settings: true, sets_chosen: true })).toEqual(['no_substitute'])
    expect(codes({ exercises_from_settings: true, sets_from_profile: true })).toEqual(['no_substitute'])
  })
})

describe('targets', () => {
  it('shows the load of the convention and the aim', () => {
    expect(plannedLine(item)).toBe('3 sets × 5–8 reps · 82.5 kg')
    expect(plannedAim(item)).toBe('Aim 6 reps per set · RIR 2')
  })

  it('never shows a missing load as body weight', () => {
    const started = { ...item, load_kg: null, needs_own_load: true, target_reps: null, target_rir: 3 }
    expect(plannedLine(started)).toBe('3 sets × 5–8 reps · no load given: choose one that leaves RIR 3')
    // On paper and in a summary the same is said briefly.
    expect(plannedLine(started, true)).toBe('3 sets × 5–8 reps · your own load, RIR 3')
    expect(plannedAim(started)).toBeNull()
    // The repetitions go on above the range while the next load is too far away.
    expect(plannedLine({ ...item, target_reps: 9, above_range: true })).toBe('3 sets × 9 reps · 82.5 kg')
    // After discomfort the aim repeats what was done, and the range stays in sight.
    expect(plannedLine({ ...item, target_reps: 9, above_range: false })).toBe('3 sets × 5–8 reps · 82.5 kg')
    const bodyweight = { ...item, load_kg: null, group: { ...item.group, loading_convention: 'bodyweight' as const } }
    expect(plannedLine(bodyweight)).toBe('3 sets × 5–8 reps · bodyweight')
  })
})

describe('explanations', () => {
  it.each([
    [reason('direct_rotation', { region: 'triceps', days_since: 9 }), 'Turn of the triceps: last direct work 9 days ago. Arms and shoulders take turns.'],
    [reason('direct_rotation', { region: 'biceps', days_since: null }), 'Turn of the biceps: no direct work logged yet.'],
    [reason('region_untrained', { region: 'quadriceps', days_since: 35 }), 'Quadriceps: last trained 35 days ago.'],
    [reason('careful_start', { sets: 2, target_rir: 3 }), 'A careful start: 2 sets at RIR 3.'],
    [reason('below_target', { region: 'upper_back', weekly_sets: 2.25, weekly_target: 6.1 }), 'Upper back: 2.3 sets a week, below its share of 6.1.'],
    [reason('v03_target', { action: 'increase_load' }), 'Target from your last sessions: add load.'],
    [reason('v03_target', { action: 'increase_load', large_step: 0.17 }),
      'Target from your last sessions: add load. This is 17% more at once, so you may manage fewer reps at first.'],
    [reason('v03_target', { action: 'increase_reps', far_load_kg: 15, far_share: 0.5, far_low: 8, far_repetitions: 20, far_estimated: true }),
      'Target from your last sessions: add repetitions. The next load, 15 kg, is 50% heavier, and AST estimates fewer than 8 reps with it. The load rises once every set has 20 reps.'],
    [reason('plan_line_start', { performed_on: '2026-12-03' }),
      'Your plan has this exercise in more than one rep range. This one starts from your last session for its range, on Dec 3, 2026, and not from the newest one.'],
    [reason('no_target_yet', { action: 'insufficient_data', sessions: 1 }), '1 session logged so far, so there is no load target yet.'],
    [reason('no_target_yet', { action: 'insufficient_data', sessions: 2, why: 'no_repetitions' }), 'No set at your last working load had a repetition, so there is no load target.'],
    [reason('v03_target', { action: 'decrease_load', zeros_from_kg: 100, zeros_to_kg: 97.5 }),
      'Target from your last sessions: lower load. No set of the last two sessions had a repetition, so the load is one step easier: 97.5 kg instead of 100 kg.'],
    [reason('spread', { region: 'lats', weekly_sets: 9, weekly_target: 5 }), 'Lats: 9 sets a week, at or above its share of 5; it completes the workout.'],
    [reason('no_history'), 'You have not logged this exercise yet, so its target is only a range and RIR.'],
    [reason('no_history_here'), 'You logged this exercise only on equipment of another gym, so its target here is only a range and RIR.'],
    [reason('new_code'), 'Rule new_code.'],
  ])('explains %o', (value, expected) => {
    expect(planReasonText(value)).toBe(expected)
  })

  it('names the next load as the group records it, and nothing about it in a lighter week', () => {
    const far = reason('v03_target', { action: 'increase_reps', far_load_kg: 6, far_share: 0.5, far_low: 12, far_repetitions: 20, far_estimated: false })
    const raise = { ...item, group: { ...item.group, loading_convention: 'per_hand' as const } }
    expect(planReasonText(far, raise)).toContain(
      'The next load, 6 kg per hand, is 50% heavier, and AST estimates fewer than 12 reps with it. The load rises once every set has 20 reps, whatever the estimate says then.',
    )
    // Held after a gap, the step no longer waits, and the page still says why the repetitions are so many.
    const held = reason('v03_target', { action: 'hold_after_gap' })
    expect(planReasonText(held, { ...raise, above_range: true })).toContain('More reps than your range, because the next load is far heavier.')
    expect(planReasonText(held, raise)).not.toContain('More reps than your range')
    const ordinary = { sets: 3, target_reps: 13, target_rir: 2, load_kg: 4 }
    expect(planReasonText(far, { ...raise, ordinary })).toBe('Target from your last sessions: add repetitions.')
    expect(planReasonText(far, { ...raise, ordinary, above_range: true }))
      .toBe('Target from your last sessions: add repetitions. More reps than your range, because the next load is far heavier.')
  })

  it('says why a place is empty and what was left out', () => {
    expect(planNoteText(reason('place_unfilled', { place: 'back', why: 'trained_recently' })))
      .toBe('No exercise for “Back” (trained the day before or that day), so the place went to the largest need.')
    expect(planNoteText(reason('fewer_exercises', { exercises: 4, wanted: 5 })))
      .toBe('Only 4 of 5 exercises fit the limits of one workout.')
    expect(planNoteText(reason('left_out_repeated', { exercises: 1 })))
      .toBe('1 exercise left out for variety after two workouts in a row.')
  })

  it('lists added and removed exercises only', () => {
    const change = { exercise_id: 'x', exercise_name: 'Leg Press' }
    expect(changeLines([])).toEqual([])
    expect(changeLines([{ ...change, change: 'kept', why: null }])).toEqual([messages.planning.regenerated.same])
    expect(changeLines([
      { ...change, change: 'added', why: null },
      { ...change, exercise_name: 'Lat Pulldown', change: 'removed', why: 'repeated' },
      { ...change, exercise_name: 'Machine Row', change: 'removed', why: 'only_substitute' },
    ])).toEqual([
      'New: Leg Press.', 'Gone: Lat Pulldown (in both of your last two workouts).',
      'Gone: Machine Row (offered only as a substitute).',
    ])
  })
})

it('describes the workout that followed a proposal', () => {
  const outcome = {
    workout_id: 'w', workout_title: 'Upper A', performed_on: '2026-12-24', trained: 3, substituted: 1, not_trained: 1,
    added: ['Pull-Up'],
  }
  expect(planOutcomeText(outcome))
    .toBe('Dec 24, 2026 · Upper A: 3 trained, 1 substituted, 1 not trained. Also trained: Pull-Up.')
  expect(itemOutcomeText(item)).toBeNull()
  expect(itemOutcomeText({ ...item, outcome: 'substituted', trained_instead: 'Push-Up' })).toBe('Substituted: Push-Up')
})
