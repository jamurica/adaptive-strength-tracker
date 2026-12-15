import { describe, expect, it } from 'vitest'
import {
  dayDomain, dayKey, dayNumber, dayTickFormat, dayTicks, differenceText, estimateDetail, loadGroupsFor, pointDetail,
  presentSeries, presetPeriods, strengthPoints, strengthSummary, trainedMuscles, volumeLoadText, volumeSummary,
  withSessions,
} from '../src/analytics-format'
import { exclusionLabel, groupTitle } from '../src/records-format'
import type {
  ComparisonGroup, LoadGroup, MuscleCounts, MuscleVolumeRow, SessionBest, SessionPoint, TrainingWeek,
} from '../src/types'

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
    // Date.UTC alone would read the year 0050 as 1950.
    expect(dayKey(dayNumber('0050-03-01'))).toBe('0050-03-01')
    expect(dayKey(dayNumber('0001-01-10') - 1)).toBe('0001-01-09')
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

describe('volume and period formatting', () => {
  const weeks: TrainingWeek[] = [
    { week_start: '2026-11-30', week_end: '2026-12-06', complete: true },
    { week_start: '2026-12-07', week_end: '2026-12-13', complete: true },
    { week_start: '2026-12-14', week_end: '2026-12-20', complete: false },
  ]
  const counts = (direct: number, weighted: number, sessions: number): MuscleCounts => (
    { direct_sets: direct, weighted_sets: weighted, sessions }
  )
  const muscle = (slug: string, name: string, values: MuscleCounts[]): MuscleVolumeRow => ({
    muscle: slug,
    name,
    group: 'chest',
    view: 'front',
    weeks: values,
    total: values.reduce((sum, item) => counts(
      sum.direct_sets + item.direct_sets, sum.weighted_sets + item.weighted_sets, sum.sessions + item.sessions,
    ), counts(0, 0, 0)),
  })
  const chest = muscle('pectoralis-major', 'Chest', [counts(6, 6, 2), counts(0, 1.5, 1), counts(3, 3, 1)])
  const neck = muscle('neck', 'Neck', [counts(0, 0, 0), counts(0, 0, 0), counts(0, 0, 0)])

  it('builds presets from the reference date: B ends on it and A is as long, just before', () => {
    expect(presetPeriods('2026-12-15', 4)).toEqual({
      a_start: '2026-10-21', a_end: '2026-11-17', b_start: '2026-11-18', b_end: '2026-12-15',
    })
    // 12 weeks are 84 days each (Sep 23 + 83 days = Dec 15), across the end of daylight saving time.
    expect(presetPeriods('2026-12-15', 12)).toEqual({
      a_start: '2026-07-01', a_end: '2026-09-22', b_start: '2026-09-23', b_end: '2026-12-15',
    })
    // Early years stay in their century, so the API can answer with 422 instead of a 1900s period.
    expect(presetPeriods('0060-03-01', 4).b_start).toBe('0060-02-03')
  })

  it('lists only trained muscles and the comparison groups that train a muscle', () => {
    expect(trainedMuscles([chest, neck])).toEqual([chest])
    const group = (exercise: string, shares: LoadGroup['muscles']): LoadGroup => ({
      group: {
        exercise_id: exercise, exercise_name: exercise, equipment_id: null, equipment_name: null,
        loading_convention: 'total', execution: 'bilateral', load_basis: 'recorded',
      },
      muscles: shares,
      weeks: [],
      total: { sets: 1, sessions: 1, sets_without_load: 0, volume_load_kg: 500 },
    })
    const bench = group('bench', [{ muscle: 'pectoralis-major', role: 'primary', weight: 1 }])
    const row = group('row', [{ muscle: 'latissimus-dorsi', role: 'primary', weight: 1 }])
    expect(loadGroupsFor([bench, row], 'pectoralis-major')).toEqual([bench])
  })

  it('shows volume load or why it is missing, never a partial sum', () => {
    expect(volumeLoadText({ sets: 0, sessions: 0, sets_without_load: 0, volume_load_kg: 0 })).toBe('0 kg')
    expect(volumeLoadText({ sets: 3, sessions: 1, sets_without_load: 0, volume_load_kg: 1580 })).toBe('1,580 kg')
    expect(volumeLoadText({ sets: 3, sessions: 1, sets_without_load: 1, volume_load_kg: null }))
      .toBe('No data: 1 set without a positive load')
  })

  it('summarizes a muscle by week and names the week in progress', () => {
    expect(volumeSummary(chest, weeks, 'weighted_sets')).toBe(
      'Weighted sets per week for Chest over 3 weeks: lowest 1.5, highest 6. The week of Dec 14 is in progress.',
    )
    expect(volumeSummary(chest, weeks.slice(0, 2).map((week) => ({ ...week })), 'direct_sets'))
      .toBe('Direct sets per week for Chest over 2 weeks: lowest 0, highest 6.')
  })

  it('signs a difference B − A, or says why it is missing', () => {
    expect(differenceText({ value: 1.5, status: 'ok' }, 'count')).toBe('+1.5')
    expect(differenceText({ value: -2.25, status: 'ok' }, 'kg')).toBe('-2.25 kg')
    expect(differenceText({ value: 0, status: 'ok' }, 'kg')).toBe('0 kg')
    // Too few sessions behind a best, or an unknown volume load: two different reasons.
    expect(differenceText({ value: null, status: 'insufficient_data' }, 'kg')).toBe('Insufficient data')
    expect(differenceText({ value: null, status: 'no_data' }, 'kg')).toBe('No data')
    expect(withSessions('3.5', 2)).toBe('3.5 (n = 2)')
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
