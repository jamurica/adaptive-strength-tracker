import { describe, expect, it } from 'vitest'
import {
  dayDomain, dayKey, dayNumber, dayTickFormat, dayTicks, estimateDetail, pointDetail, presentSeries, strengthPoints,
  strengthSummary,
} from '../src/analytics-format'
import { exclusionLabel, groupTitle } from '../src/records-format'
import type { ComparisonGroup, SessionBest, SessionPoint } from '../src/types'

// Synthetic sessions: the V0.2a regression bench session (95 × 8 at RIR 0) and a later one.
function point(changes: Partial<SessionPoint>): SessionPoint {
  return {
    kind: 'measured',
    value_kg: 100,
    performed_on: '2026-01-15',
    workout_id: 'w1',
    set_id: 's1',
    recorded_weight_kg: 100,
    repetitions: 1,
    body_mass_kg: null,
    estimate: null,
    ...changes,
  }
}

const estimated = point({
  kind: 'estimated',
  value_kg: 119.13,
  recorded_weight_kg: 95,
  repetitions: 8,
  estimate: {
    load_kg: 95,
    effective_repetitions: 8,
    epley_kg: 120.33,
    brzycki_kg: 117.93,
    ensemble_kg: 119.13,
    model_divergence_kg: 2.4,
    confidence: 'normal',
  },
})

function session(changes: Partial<SessionBest>): SessionBest {
  return {
    workout_id: 'w1',
    performed_on: '2026-01-15',
    counted_sets: 3,
    best_load: point({}),
    best_raw_e1rm: estimated,
    best_rir_adjusted_e1rm: null,
    ...changes,
  }
}

const sessions = [
  session({}),
  session({
    workout_id: 'w2',
    performed_on: '2026-02-01',
    counted_sets: 2,
    best_load: point({ value_kg: 102.5, performed_on: '2026-02-01', recorded_weight_kg: 102.5 }),
    best_raw_e1rm: null,
  }),
]

describe('strength chart formatting', () => {
  it('maps dates to whole days without daylight-saving drift', () => {
    expect(dayNumber('1970-01-02')).toBe(1)
    // Europe changes the clocks on 2026-03-29; the days on either side are still one apart.
    expect(dayNumber('2026-03-30') - dayNumber('2026-03-29')).toBe(1)
    expect(dayKey(dayNumber('2026-10-25'))).toBe('2026-10-25')
  })

  it('keeps missing session bests as gaps and draws only series with a point', () => {
    const points = strengthPoints(sessions)
    expect(points.map((item) => [item.best_load, item.best_raw_e1rm, item.best_rir_adjusted_e1rm]))
      .toEqual([[100, 119.13, null], [102.5, null, null]])
    expect(presentSeries(sessions)).toEqual(['best_load', 'best_raw_e1rm'])
    expect(presentSeries([session({ best_load: null })])).toEqual(['best_raw_e1rm'])
  })

  it('spans the training dates and widens a single date', () => {
    const points = strengthPoints(sessions)
    expect(dayDomain(points)).toEqual([dayNumber('2026-01-15'), dayNumber('2026-02-01')])
    const single = dayNumber('2026-01-15')
    expect(dayDomain([{ day: single }])).toEqual([single - 3, single + 3])
  })

  it('uses each training date as a tick when there are few, otherwise even spacing', () => {
    expect(dayTicks([{ day: 10 }, { day: 12 }, { day: 10 }])).toEqual([10, 12])
    expect(dayTicks([0, 1, 2, 3, 4, 5, 100].map((day) => ({ day })), 5)).toEqual([0, 25, 50, 75, 100])
    expect(dayTickFormat([dayNumber('2026-01-01'), dayNumber('2026-12-31')])).toEqual({ month: 'short', day: 'numeric' })
    expect(dayTickFormat([dayNumber('2025-12-01'), dayNumber('2026-01-31')])).toEqual({ month: 'short', year: 'numeric' })
  })

  it('describes the set behind a measured or estimated point', () => {
    expect(pointDetail(point({}))).toBe('100 kg × 1 rep')
    expect(pointDetail(point({ value_kg: 103, recorded_weight_kg: 20, repetitions: 5, body_mass_kg: 83 })))
      .toBe('20 kg × 5 reps, body mass 83 kg')
    expect(pointDetail(estimated)).toBe('from 95 kg × 8 effective reps')
    expect(estimateDetail(estimated)).toBe('Epley 120.33 · Brzycki 117.93 · model divergence 2.4')
    expect(estimateDetail(point({}))).toBeNull()
  })

  it('summarizes the chart in words, naming measured and estimated series', () => {
    expect(strengthSummary(sessions)).toBe(
      'Strength chart with 2 sessions from Jan 15, 2026 to Feb 1, 2026. '
      + 'Best load (measured): 2 points, lowest 100 kg, highest 102.5 kg. '
      + 'Estimated 1RM: 1 point, 119.13 kg.',
    )
    expect(strengthSummary([sessions[0]])).toMatch(/^Strength chart with 1 session on Jan 15, 2026\./)
    expect(strengthSummary([])).toBe('No completed sets of this exercise in this period.')
  })
})

describe('shared group formatting', () => {
  const group: ComparisonGroup = {
    exercise_id: 'e1',
    equipment_id: null,
    equipment_name: null,
    loading_convention: 'total',
    execution: 'bilateral',
    load_basis: 'recorded',
  }

  it('names the group and its exclusions', () => {
    expect(groupTitle(group)).toBe('No equipment · Total load · Bilateral')
    expect(exclusionLabel({ reason: 'warm_up', sets: 1 }, group)).toBe('Warm-up sets, excluded: 1 set')
    // With a recorded load, a missing body mass only blocks relative strength.
    expect(exclusionLabel({ reason: 'no_body_mass', sets: 2 }, group)).toBe('No matching body mass: no relative strength: 2 sets')
  })
})
