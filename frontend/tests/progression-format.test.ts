import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import {
  aboveRangeText, actionTone, aimLine, loadText, mainReason, outcomeLine, reasonText, savedNote, setsText, targetLine, targetSections,
  warmUpText,
} from '../src/progression-format'
import type {
  GroupTarget, LoadingConvention, ProgressionReason, ProgressionSet, ProgressionTarget, RecommendationOutcome,
} from '../src/types'

const target: ProgressionTarget = {
  load_kg: 82.5,
  sets: 3,
  rep_low: 5,
  rep_high: 8,
  target_reps: 5,
  target_rir: 2,
  warm_ups: [{ load_kg: 40, repetitions: 5 }, { load_kg: 57.5, repetitions: 3 }],
}

function reason(code: string, params: ProgressionReason['params'] = {}): ProgressionReason {
  return { code, params }
}

function group(
  name: string, title: string | null, day: string, position: number, changes: Partial<GroupTarget> = {},
): GroupTarget {
  return {
    group: {
      exercise_id: name,
      exercise_name: name,
      equipment_id: null,
      equipment_name: null,
      loading_convention: 'total',
      execution: 'bilateral',
      load_basis: 'recorded',
    },
    action: 'increase_reps',
    target,
    reasons: [],
    rep_range: { low: 5, high: 8, source: 'exercise_default', from_profile: false },
    last_session: {
      workout_id: `${title}-${day}`,
      workout_title: title,
      performed_on: day,
      position,
      working_load_kg: 80,
      discomfort: null,
      sets: [],
    },
    rhythm: {
      gaps: [7], rhythm_days: 7, gap_after_days: 14, break_after_days: 28, active_until_days: 42, days_since_last: 3,
    },
    saved: null,
    stagnation: {
      state: 'not_assessed', reason: 'few_sessions', sessions: 2, noise_band_pct: null, noise_floor_pct: null,
      noise_limit_pct: null, level_now_kg: null, level_before_kg: null, change_pct: null, sessions_since_best: null,
      last_best_on: null, value_low_kg: null, value_high_kg: null, low_confidence: false, resumed_on: null,
      last_session_on: null, break_after_days: null, not_stalled_by: null,
    },
    ...changes,
  }
}

function set(weight: number | null, repetitions: number, changes: Partial<ProgressionSet> = {}): ProgressionSet {
  return { set_type: 'working', status: 'completed', weight_kg: weight, repetitions, rir: null, muscular_failure: null, ...changes }
}

describe('loads and targets', () => {
  it.each<[number | null, LoadingConvention, string]>([
    [82.5, 'total', '82.5 kg'],
    [22, 'per_hand', '22 kg per hand'],
    [40, 'per_side', '40 kg per side'],
    [10, 'added', '+10 kg added'],
    [0, 'added', 'no added load'],
    [25, 'assistance', '25 kg assistance'],
    [0, 'assistance', 'no assistance'],
    [null, 'bodyweight', 'bodyweight'],
    [null, 'total', 'bodyweight'],
  ])('formats %s with the %s convention', (load, convention, text) => {
    expect(loadText(load, convention)).toBe(text)
  })

  it('writes the target, aim and warm-ups', () => {
    expect(targetLine(target, 'total', 'increase_load')).toBe('3 sets × 5–8 reps · 82.5 kg')
    expect(targetLine({ ...target, sets: 1, load_kg: null }, 'bodyweight', 'increase_reps')).toBe('1 set × 5–8 reps · bodyweight')
    // Above the range while the next load is too far away: 8–10 beside an aim of 12 would contradict it.
    expect(targetLine({ ...target, target_reps: 9 }, 'total', 'increase_reps')).toBe('3 sets × 9 reps · 82.5 kg')
    // After discomfort the aim repeats what was done, and the range stays in sight.
    expect(targetLine({ ...target, target_reps: 9 }, 'total', 'hold_discomfort')).toBe('3 sets × 5–8 reps · 82.5 kg')
    // A load that is held before a very large step says why, unless the wait itself does.
    const many = { ...target, target_reps: 9 }
    expect(aboveRangeText(many, 'hold_effort', [])).toBe('More reps than your range, because the next load is far heavier.')
    expect(aboveRangeText(many, 'increase_reps', [reason('next_load_far', {})])).toBeNull()
    expect(aboveRangeText(many, 'hold_discomfort', [])).toBeNull()
    expect(aboveRangeText(target, 'hold_effort', [])).toBeNull()
    expect(aboveRangeText(null, 'insufficient_data', [])).toBeNull()
    // Held after a gap, the repetitions stay above the range too.
    expect(targetLine({ ...target, target_reps: 9 }, 'total', 'hold_after_gap')).toBe('3 sets × 9 reps · 82.5 kg')
    expect(aimLine(target)).toBe('Aim 5 reps per set · RIR 2')
    expect(aimLine({ ...target, target_reps: 1, target_rir: 1.5 })).toBe('Aim 1 rep per set · RIR 1.5')
    expect(warmUpText(target.warm_ups)).toBe('40 kg × 5 · 57.5 kg × 3')
    expect(warmUpText([])).toBeNull()
  })
})

describe('explanations', () => {
  it('renders every rule with its values and the group convention', () => {
    expect(reasonText(reason('next_load', { from_kg: 20, to_kg: 22, min_step_kg: 2 }), 'per_hand'))
      .toBe('Next load 22 kg per hand, from 20 kg per hand (smallest step 2 kg).')
    expect(reasonText(reason('next_load', { from_kg: 42.5, to_kg: 45, min_step_kg: 2 }), 'total', 'hold_after_gap'))
      .toBe('The load would rise to 45 kg; after the gap it stays at 42.5 kg this time.')
    // The lightest load of a list can be closer than the smallest step, so the step is not named.
    expect(reasonText(reason('next_load', { from_kg: 9, to_kg: 10, min_step_kg: 2, lightest: true }), 'total'))
      .toBe('Next load 10 kg, from 9 kg: the lightest load on this equipment.')
    expect(reasonText(reason('only_zeros', { from_kg: 80, to_kg: 77.5 }), 'total'))
      .toBe('No set of the last two sessions had a repetition, so the load is one step easier: 77.5 kg instead of 80 kg.')
    expect(reasonText(reason('only_zeros', { from_kg: 10, to_kg: null }), 'total')).toContain('has no lighter load than 10 kg')
    expect(reasonText(reason('only_zeros', { from_kg: null, to_kg: null }), 'bodyweight')).toContain('body weight has no lighter load')
    expect(mainReason([reason('only_zeros', { from_kg: 80, to_kg: 77.5 }), reason('sets_typical', { sets: 3, sessions: 2 })], 'total', 'decrease_load'))
      .toContain('one step easier: 77.5 kg')
    expect(reasonText(reason('break_days', { days: 15, rhythm_days: 7, gap_after: 14, break_after: 28 }), 'total'))
      .toBe('15 days without a session; this group is usually trained every 7 days (a gap after 14 days, a break after 28).')
    expect(reasonText(reason('break_reduction', { share: 0.1, base: 'load' }), 'total'))
      .toBe('After a break the load restarts 10% lower, from the last working load.')
    expect(reasonText(reason('e1rm_estimate', { e1rm_kg: 85.2, sets: 3, repetitions: 10, confidence: 'low' }), 'total'))
      .toBe('Estimated 1RM 85.2 kg (low confidence); the new load should allow about 10 reps.')
    expect(reasonText(reason('rise_limited', { load_kg: 105, share: 0.05 }), 'total'))
      .toBe('The load rises by at most 5% or one step at a time, so it is 105 kg for now.')
    expect(reasonText(reason('no_estimate', { why: 'no_body_mass' }), 'added')).toContain('Record your body mass')
    expect(reasonText(reason('no_estimate', { why: 'above_estimation_range' }), 'total')).toContain('Too many repetitions')
    expect(reasonText(reason('no_estimate', { why: 'no_repetitions' }), 'total'))
      .toBe('No set at your last working load had a repetition, so no load can be estimated.')
    expect(reasonText(reason('sustained_decline', { low: 8, share: 0.05 }), 'total')).toContain('about 5%')
    expect(reasonText(reason('no_heavier_load', { load_kg: 0 }), 'assistance')).toBe(
      'No heavier load than no assistance is available on this equipment.',
    )
    expect(reasonText(reason('insufficient_sessions', { sessions: 1, required: 2 }), 'total'))
      .toBe('1 session with working sets so far; targets start after 2.')
    expect(reasonText(reason('discomfort_hold', { discomfort: 3, threshold: 2 }), 'total')).toContain('Discomfort 3 of 5')
    expect(reasonText(reason('future_rule'), 'total')).toBe('Rule future_rule.')
  })

  it('has a text for every reason code the rules give', () => {
    const codes = [
      'insufficient_sessions', 'unknown_convention', 'discomfort_hold', 'break_days', 'break_reduction', 'range_changed',
      'history_above_range', 'history_below_range', 'e1rm_estimate', 'no_estimate', 'top_reached', 'effort_caution',
      'effort_caution_repeated', 'bodyweight_top', 'no_heavier_load', 'next_load', 'sustained_decline', 'sets_reduced',
      'sets_typical', 'single_weaker_session', 'add_reps', 'capped_at_working_load', 'no_body_mass_step',
      'no_lighter_load', 'below_smallest_available', 'rir_ignored', 'rise_limited', 'large_step', 'next_load_far', 'lighter_sessions',
      'only_zeros',
    ]
    for (const code of codes) expect(reasonText(reason(code), 'total')).not.toMatch(/^Rule /)
  })

  it('picks the reason behind the chosen action', () => {
    const top = [
      reason('rir_ignored', { sets: 1 }), reason('top_reached', { high: 8, sets: 3 }),
      reason('next_load', { from_kg: 80, to_kg: 82.5, min_step_kg: 2.5 }), reason('sets_typical', { sets: 3, sessions: 3 }),
    ]
    expect(mainReason(top, 'total', 'increase_load')).toBe('All 3 working sets reached 8 reps, the top of the range.')
    // A large step is named beside it, because the repetitions will drop at first.
    expect(mainReason([...top, reason('large_step', { share: 0.17 })], 'per_hand', 'increase_load'))
      .toBe('All 3 working sets reached 8 reps, the top of the range. This is 17% more at once, so you may manage fewer reps at first.')
    // A next load that waits is the reason for more repetitions than the range has.
    const far = reason('next_load_far', { load_kg: 15, share: 0.5, low: 8, repetitions: 20, estimated: true })
    expect(mainReason([top[1], far, reason('add_reps', { aim: 11, high: 20, sessions_at_load: 2 })], 'total', 'increase_reps'))
      .toBe('The next load, 15 kg, is 50% heavier, and AST estimates fewer than 8 reps with it. The load rises once every set has 20 reps.')
    expect(reasonText(reason('next_load_far', { load_kg: 15, share: 0.5, low: 1, repetitions: 4, estimated: true }), 'total', 'increase_reps'))
      .toBe('The next load, 15 kg, is 50% heavier, and AST estimates fewer than 1 rep with it. The load rises once every set has 4 reps.')
    const gap = reason('break_days', { days: 31, rhythm_days: 7, gap_after: 14, break_after: 28 })
    // A break names the restart, not the rhythm.
    expect(mainReason([gap, reason('e1rm_estimate', { e1rm_kg: 85 }), reason('break_reduction', { share: 0.1, base: 'load' })], 'total', 'recalibrate_break'))
      .toBe('Restart after a break of 31 days: the load starts at least 10% lower than last time.')
    expect(mainReason([gap, reason('break_reduction', { share: 0.1, base: 'load' }), reason('no_lighter_load', { load_kg: 20 })], 'total', 'recalibrate_break'))
      .toBe('Restart after a break of 31 days at the bottom of the range.')
    expect(mainReason([reason('no_body_mass_step', { step_kg: 2 }), gap, reason('break_reduction', { share: 0.1, base: 'load' })], 'added', 'recalibrate_break'))
      .toBe('Restart after a break of 31 days with a lighter load.')
    expect(mainReason([gap], 'bodyweight', 'recalibrate_break')).toBe('Restart after a break of 31 days at the bottom of the range.')
    const gapOnly = reason('break_days', { days: 20, rhythm_days: 7, gap_after: 14, break_after: 28 })
    expect(mainReason([gapOnly, reason('top_reached', { high: 10, sets: 3 })], 'total', 'hold_after_gap'))
      .toBe('No increase after a gap of 20 days; this group is usually trained every 7 days.')
    // A recalibration after a gap names the recalibration.
    expect(mainReason([gapOnly, reason('history_above_range', { median: 12, high: 10 }), reason('capped_at_working_load', { load_kg: 60 })], 'total', 'recalibrate'))
      .toBe("Last session's median was 12 reps, well above the range top of 10.")
    expect(mainReason([gapOnly, reason('sustained_decline', { low: 8, share: 0.05 })], 'total', 'decrease_load')).toContain('Two sessions in a row')
    expect(mainReason([reason('range_changed', { previous_low: 8, previous_high: 10, low: 4, high: 6 }), reason('no_estimate', { why: 'above_estimation_range' })], 'total', 'insufficient_data'))
      .toBe('Too many repetitions for an estimate, so no load can be computed.')
    expect(mainReason([reason('sets_typical', { sets: 2, sessions: 1 })], 'total', 'increase_reps')).toBe('2 sets, as in the last 1 session.')
    expect(mainReason([], 'total', 'increase_reps')).toBeNull()
  })

  it('names a tone for every action, never color alone', () => {
    expect(actionTone('increase_load')).toBe('increase')
    expect(actionTone('hold_after_gap')).toBe('hold')
    expect(actionTone('decrease_load')).toBe('decrease')
    expect(actionTone('recalibrate_break')).toBe('recalibrate')
    expect(actionTone('insufficient_data')).toBe('none')
  })
})

describe('sessions and outcomes', () => {
  it('summarizes judged sets by consecutive weight and counts the others', () => {
    const sets = [
      set(40, 5, { set_type: 'warm_up' }),
      set(80, 8), set(80, 8), set(75, 10),
      set(90, 1, { set_type: 'failed_attempt', status: 'failed' }),
    ]
    expect(setsText(sets, 'total')).toBe('80 kg × 8, 8 · 75 kg × 10 (plus 2 other sets)')
    expect(setsText([set(null, 12), set(null, 10)], 'bodyweight')).toBe('bodyweight × 12, 10')
    expect(setsText([], 'total')).toBe('no working sets')
  })

  it('describes what was done in the next session', () => {
    const outcome: RecommendationOutcome = {
      status: 'evaluated',
      workout_id: 'w',
      workout_title: 'Synthetic upper',
      performed_on: '2026-11-16',
      computed_decision: 'followed',
      manual_decision: null,
      decision: 'followed',
      result: 'met',
      load_kg: 82.5,
      sets: 3,
      repetitions: [5, 5, 5],
      rir: [2, 2, null],
      discomfort: null,
      stored_at: null,
    }
    expect(outcomeLine(outcome, 'total')).toBe('Nov 16, 2026 · Synthetic upper: 82.5 kg × 5, 5, 5')
    expect(outcomeLine({ ...outcome, sets: 0, workout_title: null }, 'total')).toBe('Nov 16, 2026: no working sets')
    expect(outcomeLine({ ...outcome, status: 'pending', performed_on: null }, 'total')).toBeNull()
  })
})

describe('sections for the printed page', () => {
  it('groups by workout title, longest ago first, in the workout order', () => {
    const sections = targetSections([
      group('Squat', 'Lower A', '2026-11-09', 0),
      group('Row', 'Upper A', '2026-11-05', 0),
      group('Bench', 'Upper A', '2026-11-05', 1),
      group('Curl', 'Upper A', '2026-10-29', 1),
      group('Plank', null, '2026-11-01', 0),
    ])
    expect(sections.map((item) => [item.title, item.lastTrained])).toEqual([
      [messages.progression.untitled, '2026-11-01'],
      ['Upper A', '2026-11-05'],
      ['Lower A', '2026-11-09'],
    ])
    expect(sections[1].groups.map((item) => item.group.exercise_name)).toEqual(['Row', 'Curl', 'Bench'])
  })

  it('notes a saved target and whether it still matches', () => {
    const saved = { id: 's', generated_on: '2026-11-12', created_at: '', action: 'increase_load' as const, target }
    expect(savedNote(group('Bench', 'Upper', '2026-11-09', 0))).toBeNull()
    expect(savedNote(group('Bench', 'Upper', '2026-11-09', 0, { saved: { ...saved, matches_live: true } })))
      .toEqual({ text: 'Saved on Nov 12, 2026.', differs: false })
    expect(savedNote(group('Bench', 'Upper', '2026-11-09', 0, { saved: { ...saved, matches_live: false } }))?.differs)
      .toBe(true)
  })
})
