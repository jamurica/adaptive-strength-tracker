import { describe, expect, it } from 'vitest'
import {
  forecastReasonText, gateResult, goalChartData, goalInput, goalTarget, noteText, paceText, percentText, reasonText,
  remainingText, signedPercent, spreadText, stagnationFact, stagnationLabel, stagnationLine,
  stagnationSummary, stagnationText, valueText,
} from '../src/goals-format'
import type { GroupChoice } from '../src/goals-format'
import { goalLabels, messages } from '../src/messages'
import type { Gate, GoalForecast, NamedComparisonGroup, ProgressionReason, Stagnation } from '../src/types'

function reason(code: string, params: ProgressionReason['params'] = {}): ProgressionReason {
  return { code, params }
}

const group: NamedComparisonGroup = {
  exercise_id: 'bench',
  exercise_name: 'Barbell Bench Press',
  equipment_id: 'bar',
  equipment_name: 'Synthetic bar',
  loading_convention: 'total',
  execution: 'bilateral',
  load_basis: 'recorded',
}

const notAssessed: Stagnation = {
  state: 'not_assessed', reason: 'few_sessions', sessions: 2, noise_band_pct: null, noise_floor_pct: null,
  noise_limit_pct: null, level_now_kg: null, level_before_kg: null, change_pct: null, sessions_since_best: null,
  last_best_on: null, value_low_kg: null, value_high_kg: null, low_confidence: false, resumed_on: null,
  last_session_on: null, break_after_days: null, not_stalled_by: null,
}

describe('numbers and targets', () => {
  it('formats percentages and values', () => {
    expect(percentText(1.25)).toBe('1.3%')
    expect(signedPercent(1.25)).toBe('+1.3%')
    expect(signedPercent(-0.4)).toBe('−0.4%')
    expect(valueText(117.5, 'kg')).toBe('117.5 kg')
    expect(valueText(1, 'reps')).toBe('1 rep')
    expect(valueText(12, 'reps')).toBe('12 reps')
  })

  it('writes the target in the group convention', () => {
    const base = { goal_type: 'load_for_reps' as const, target_load_kg: 105, target_repetitions: 1, group }
    expect(goalTarget(base)).toBe('105 kg × 1 rep')
    expect(goalTarget({ ...base, goal_type: 'reps_at_load', target_load_kg: 30, target_repetitions: 12,
      group: { ...group, loading_convention: 'per_hand' } })).toBe('12 reps at 30 kg per hand')
    expect(goalTarget({ ...base, goal_type: 'reps_at_load', target_load_kg: null, target_repetitions: 10,
      group: { ...group, loading_convention: 'bodyweight' } })).toBe('10 reps at bodyweight')
  })

  it('describes the remaining difference or a level already at the target', () => {
    const active = 'active' as const
    expect(remainingText({ state: active, required_change: 5.5, required_change_pct: 4.62, unit: 'kg' })).toBe('+5.5 kg (4.6% of the current level)')
    expect(remainingText({ state: active, required_change: -1, required_change_pct: -1, unit: 'kg' })).toBe(messages.goals.alreadyAbove)
    expect(remainingText({ state: active, required_change: null, required_change_pct: null, unit: 'kg' })).toBeNull()
    // A logged set reached the goal: an estimated level below the target says nothing more.
    expect(remainingText({ state: 'reached', required_change: 2.51, required_change_pct: 6.7, unit: 'kg' })).toBeNull()
  })

  it('shows paces with their percent of the level, to two decimals', () => {
    expect(paceText({ per_week: 1.25, pct_per_week: 1.02, origin: null }, 'kg')).toBe('+1.25 kg a week (+1.02%)')
    // A slow pace is not rounded to 0% (review P3-6).
    expect(paceText({ per_week: 0.04, pct_per_week: 0.043, origin: null }, 'kg')).toBe('+0.04 kg a week (+0.04%)')
    expect(paceText({ per_week: -0.5, pct_per_week: null, origin: null }, 'reps')).toBe('−0.5 reps a week')
  })
})

describe('reasons and notes', () => {
  it('explains measurability', () => {
    expect(reasonText(reason('few_sessions', { points: 4, required: 6, days: 84 })))
      .toBe('4 sessions in the last 12 weeks; a trend needs 6.')
    expect(reasonText(reason('reps_above_estimation_range', { repetitions: 12, max: 10 })))
      .toContain('Choose "Repetitions at a load" instead.')
    expect(reasonText(reason('rep_range_changed', { points: 3, required: 6, previous_repetitions: 5, repetitions: 10 })))
      .toBe('Your repetitions changed from about 5 to about 10; 3 of 6 sessions in the new range so far.')
    expect(reasonText(reason('assistance_above_body_mass', { assistance_kg: 90, body_mass_kg: 80 })))
      .toBe('The target assistance of 90 kg is at or above your body mass of 80 kg, so there is no load left to compare.')
    expect(reasonText(reason('something_new'))).toBe('Rule something_new.')
  })

  it('says a target outside the repetition range may be off, with the spread', () => {
    const note = noteText(reason('target_outside_rep_range', {
      repetitions: 1, range_low: 5, range_high: 9, reference: 7, spread_low_pct: 0.2, spread_high_pct: 1.9,
    }))
    expect(note).toContain('1 rep is outside your current range of 5–9 reps.')
    expect(note).toContain('may be understated or overstated: under three published repetition curves')
    expect(note).not.toContain('a few percent')
    expect(note).toContain('0.2% to 1.9% of your level larger than shown')
    expect(note).toContain('The best measured result is shown beside it.')
    const without = noteText(reason('target_outside_rep_range', {
      repetitions: 1, range_low: 5, range_high: 9, reference: 7, spread_low_pct: null, spread_high_pct: null,
    }))
    expect(without).not.toContain('published')
  })

  it('reads the spread in both directions', () => {
    expect(spreadText(0.15, 1.9)).toBe('0.2% to 1.9% of your level larger than shown')
    expect(spreadText(-2.44, 8.03)).toBe('between 2.4% of your level smaller and 8% larger than shown')
    expect(spreadText(-7.31, -1.64)).toBe('1.6% to 7.3% of your level smaller than shown')
  })

  it('explains missing forecasts', () => {
    expect(forecastReasonText(reason('gate_no_evidence', { horizon: 84 })))
      .toBe('Not enough past forecasts yet to judge a pace forecast at 84 days.')
    expect(forecastReasonText(reason('gate_not_passed', { horizon: 28 })))
      .toBe('At 28 days, past pace forecasts were not clearly more accurate than the last session and the median of the last 3 sessions.')
    // Counted from the last session, not from the reference date (review P3-3).
    expect(forecastReasonText(reason('beyond_longest_horizon', { longest_days: 63, last_on: '2026-11-16', days_from_last: 90 })))
      .toBe('90 days after your last session on Nov 16, 2026, more than the 63 days your history spans, so too far ahead to forecast.')
    expect(forecastReasonText(reason('single_session', { last_on: '2026-11-16' })))
      .toBe('Only one session so far (Nov 16, 2026); a forecast needs sessions spread over time.')
    expect(forecastReasonText(reason('trend_not_validated'))).toContain('Repetition goals')
  })

  it('gives the fastest pace with its windows', () => {
    expect(noteText(reason('faster_than_history', {
      required_pct: 2.5, fastest_pct: 1.234, windows: 9, first_origin: '2026-09-07',
    }))).toBe('The required pace of 2.5% a week is faster than any 12 weeks in your history so far (fastest 1.23% a week, from 9 windows since Sep 7, 2026).')
  })

  it('names the basis of the level and an assumed rhythm', () => {
    const t = messages.goals
    expect(t.levelValue('100 kg', true, 3)).toBe('100 kg estimated 1RM (median of the last 3 sessions)')
    expect(t.levelValue('100 kg', true, 2)).toBe('100 kg estimated 1RM (median of the last 2 sessions)')
    expect(t.levelValue('9 reps', false, 1)).toBe('9 reps (the only session so far)')
    expect(t.scheduleLine(30, '7', 4, true)).toContain('assuming one session every 7 days')
    expect(t.scheduleLine(30, '3.5', 9, false)).toContain('at your usual rhythm of one session every 3.5 days')
    expect(t.alreadyAbove).toContain('Only a logged set that meets the target counts')
  })

  it('names the result of a gate', () => {
    const gate = { evidence: true, passes: true } as Gate
    expect(gateResult(gate)).toBe('Pace forecast shown')
    expect(gateResult({ ...gate, passes: false })).toBe('Not better than no change')
    expect(gateResult({ ...gate, evidence: false, passes: false })).toBe('Not enough past forecasts')
  })
})

describe('stagnation', () => {
  it('states facts for a stalled group or a lower estimate and adds the line to Next session', () => {
    const stalled: Stagnation = {
      ...notAssessed, state: 'stalled', reason: null, sessions: 8, sessions_since_best: 8, last_best_on: '2026-09-07',
      value_low_kg: 130.4, value_high_kg: 131.7, noise_band_pct: 0.96, noise_limit_pct: 10, change_pct: 0,
    }
    expect(stagnationText(stalled)).toBe('No new best in 8 sessions since Sep 7, 2026; estimated 1RM 130.4–131.7 kg.')
    expect(stagnationLine(stalled)).toBe(`Stagnation: ${stagnationText(stalled)}`)
    // One value when both ends are equal, and low-confidence estimates are flagged (review P3-7).
    expect(stagnationText({ ...stalled, value_low_kg: 37.5, value_high_kg: 37.5, low_confidence: true })).toBe(
      'No new best in 8 sessions since Sep 7, 2026; estimated 1RM 37.5 kg. Estimates from sets of 11–15 reps, which are less reliable.',
    )
    const lower: Stagnation = { ...stalled, state: 'lower', change_pct: -4.2, noise_band_pct: 2.5, noise_floor_pct: 2 }
    const fact = 'Estimate 4.2% lower than four weeks ago; sessions usually differ by 2.5%.'
    expect(stagnationText(lower)).toBe(fact)
    // A fact stands alone: no label and no "Stagnation" before it, and no text calls it a decline.
    expect(stagnationLine(lower)).toBe(fact)
    expect(stagnationLabel(lower)).toBeNull()
    expect(stagnationLabel(stalled)).toBe('Stalled')
    // Without a label the goals show the fact too, never an empty "Stagnation:".
    expect(stagnationSummary(lower)).toBe(fact)
    expect(stagnationFact(lower)).toEqual({ heading: 'Last four weeks', text: fact })
    expect(stagnationSummary(stalled)).toBe('Stagnation: Stalled')
    expect(stagnationFact(stalled)).toEqual({ heading: 'Stagnation', text: `Stalled: ${stagnationText(stalled)}` })
    expect(fact + JSON.stringify(goalLabels.stagnation)).not.toMatch(/declin|fell|fall|drop|weaker/i)
    // The band shown is the one that decided: never below the floor (review P3-8).
    expect(stagnationText({ ...lower, noise_band_pct: 0 })).toContain('sessions usually differ by 2%')
    expect(stagnationLine({ ...stalled, state: 'not_stalled' })).toBeNull()
    expect(stagnationLine(undefined)).toBeNull()
  })

  it('says which condition keeps a group from being stalled', () => {
    const base: Stagnation = { ...notAssessed, state: 'not_stalled', reason: null, noise_band_pct: 1, noise_floor_pct: 2 }
    expect(stagnationText({ ...base, not_stalled_by: 'recent_best', sessions_since_best: 0 })).toBe('A new best in the last session.')
    expect(stagnationText({ ...base, not_stalled_by: 'recent_best', sessions_since_best: 3 }))
      .toBe('A new best 3 sessions ago, within the last 6.')
    expect(stagnationText({ ...base, not_stalled_by: 'level_rise', sessions_since_best: 7, change_pct: 3.8 })).toBe(
      'No new best in the last 6 sessions, but the level rose 3.8% over the last 4 weeks, more than the usual change of 2%.',
    )
  })

  it('labels the state once, and has a reason for a missing earlier level', () => {
    for (const reason of ['few_sessions', 'no_level_before', 'rep_range_changed', 'no_recent_session', 'no_estimate']) {
      expect(stagnationText({ ...notAssessed, reason })).not.toMatch(/not assessed/i)
    }
    expect(stagnationText({ ...notAssessed, reason: 'no_level_before' })).toBe('No session 4 to 8 weeks ago to compare the level with.')
  })

  it('never labels a very noisy group, and says why', () => {
    const noisy: Stagnation = { ...notAssessed, reason: 'inconsistent_history', noise_band_pct: 24.6, noise_limit_pct: 10 }
    expect(stagnationText(noisy)).toBe(
      'Sessions vary by 24.6% from one to the next, above the 10% limit, so a stall cannot be told from noise.',
    )
    expect(stagnationLine(noisy)).toBeNull()
  })
})

describe('chart data', () => {
  const forecast = {
    goal: { deadline: '2026-12-31' },
    as_of: '2026-11-16',
    unit: 'kg',
    level: 117.9,
    target_value: 125,
    required_pace: { per_week: 1, pct_per_week: 0.8, origin: null },
    trend_line: { start_on: '2026-08-24', start_value: 108, end_on: '2027-02-08', end_value: 130 },
    series: [
      { performed_on: '2026-08-03', value: 100, repetitions: 5, low_confidence: false, in_range: false },
      { performed_on: '2026-11-09', value: 117, repetitions: 8, low_confidence: true, in_range: true },
      { performed_on: '2026-11-16', value: 118, repetitions: 8, low_confidence: false, in_range: true },
    ],
    forecasts: [
      { on: '2026-12-14', no_change: 117.9, no_change_error: { p80_pct: 4 }, is_deadline: false },
      { on: '2027-06-01', no_change: null, no_change_error: null, is_deadline: false },
    ],
  } as unknown as GoalForecast

  it('splits sessions, draws the lines and puts the past error around the no-change line', () => {
    const points = goalChartData(forecast)
    expect(points.map((point) => point.day)).toEqual([...points.map((point) => point.day)].sort((a, b) => a - b))
    const byKey = Object.fromEntries(points.map((point) => [new Date(point.day * 86_400_000).toISOString().slice(0, 10), point]))
    expect(byKey['2026-08-03'].outside).toBe(100)
    expect(byKey['2026-11-09'].low).toBe(117)
    expect(byKey['2026-11-16'].points).toBe(118)
    expect(byKey['2026-11-16'].noChange).toBe(117.9)
    expect(byKey['2026-11-16'].required).toBe(117.9)
    expect(byKey['2026-12-31'].required).toBe(125)
    expect(byKey['2026-12-14'].band?.[0]).toBeCloseTo(113.18)
    expect(byKey['2026-12-14'].band?.[1]).toBeCloseTo(122.62)
    expect(byKey['2027-02-08'].trend).toBe(130)
    expect(byKey['2027-06-01']).toBeUndefined()
  })
})

describe('the goal form', () => {
  const choices: GroupChoice[] = [
    { key: 'bar|total|bilateral', group },
    { key: '|bodyweight|bilateral', group: { ...group, equipment_id: null, loading_convention: 'bodyweight' } },
  ]
  const state = {
    exercise_id: 'bench', group: 'bar|total|bilateral', goal_type: 'load_for_reps' as const, load: '105',
    repetitions: '1', deadline: '', priority: '1', planned: '', notes: '  ',
  }

  it('builds the request body, and nothing while incomplete', () => {
    expect(goalInput(state, choices)).toEqual({
      exercise_id: 'bench', equipment_id: 'bar', loading_convention: 'total', execution: 'bilateral',
      goal_type: 'load_for_reps', target_load_kg: 105, target_repetitions: 1, deadline: null, priority: 1,
      planned_sessions_per_week: null, notes: null,
    })
    expect(goalInput({ ...state, load: '' }, choices)).toBeNull()
    expect(goalInput({ ...state, repetitions: '0' }, choices)).toBeNull()
    expect(goalInput({ ...state, group: '' }, choices)).toBeNull()
  })

  it('makes a bodyweight goal a repetition goal without a load', () => {
    const body = goalInput({ ...state, group: '|bodyweight|bilateral', load: '20', repetitions: '12' }, choices)
    expect(body?.goal_type).toBe('reps_at_load')
    expect(body?.target_load_kg).toBeNull()
  })
})

describe('copy', () => {
  /** Every string of the goals copy, with functions called on sample values. */
  function strings(value: unknown): string[] {
    if (typeof value === 'string') return [value]
    if (typeof value === 'function') {
      const fn = value as (...args: unknown[]) => unknown
      return [...strings(fn(2, 2, 2, 2, 2, 2)), ...strings(fn(1, 1, 1, 1, 1, 1))]
    }
    if (value && typeof value === 'object') return Object.values(value).flatMap(strings)
    return []
  }

  it('never words a goal as a probability or a promise', () => {
    const texts = strings({ ...messages.goals, labels: goalLabels })
    expect(texts.length).toBeGreaterThan(150)
    const banned = /\b(probab\w*|likel\w*|chances?|odds|guarantee\w*|certain\w*|confident\w*|will reach|you will)\b/i
    // "Low-confidence" names the estimates of 11–15 reps (V0.2), not a probability.
    const offending = texts.filter((text) => banned.test(text.replace(/low[- ]confidence/gi, '')))
    expect(offending).toEqual([])
  })
})
