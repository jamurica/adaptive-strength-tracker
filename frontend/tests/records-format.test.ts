import { describe, expect, it } from 'vitest'
import { bodyMassOnlyNote, estimateGapText, headlineRecords, missingEstimateReason, recordLabel } from '../src/records-format'
import type { ComparisonGroup, E1RMEstimate, LoadingConvention, PersonalRecord, SetStrength } from '../src/types'

function group(convention: LoadingConvention, basis: ComparisonGroup['load_basis']): ComparisonGroup {
  return {
    exercise_id: 'synthetic-exercise',
    equipment_id: null,
    equipment_name: null,
    loading_convention: convention,
    execution: 'bilateral',
    load_basis: basis,
  }
}

const estimate: E1RMEstimate = {
  load_kg: 95,
  effective_repetitions: 8,
  epley_kg: 120.33,
  brzycki_kg: 117.93,
  ensemble_kg: 119.13,
  model_divergence_kg: 2.4,
  confidence: 'normal',
}

function strengthSet(changes: Partial<SetStrength>): SetStrength {
  return {
    workout_id: 'w1',
    set_id: 's1',
    performed_on: '2026-11-20',
    recorded_weight_kg: 95,
    load_kg: 95,
    body_mass_kg: null,
    repetitions: 8,
    rir: 0,
    raw: estimate,
    rir_adjusted: estimate,
    notes: [],
    ...changes,
  }
}

function personalRecord(changes: Partial<PersonalRecord>): PersonalRecord {
  return {
    metric: 'weight',
    kind: 'measured',
    unit: 'kg',
    at_weight_kg: null,
    at_repetitions: null,
    value: 103,
    performed_on: '2026-11-16',
    previous: { value: 100, performed_on: '2026-11-02', body_mass_kg: 80 },
    improvement: 3,
    improvement_from_body_mass_only: true,
    holders: [{
      workout_id: 'w2',
      performed_on: '2026-11-16',
      set_ids: ['s2'],
      value: 103,
      recorded_weight_kg: 20,
      repetitions: 5,
      body_mass_kg: 83,
      estimate: null,
    }],
    ...changes,
  }
}

describe('records formatting', () => {
  it('names the recorded weight of repetition records by loading convention', () => {
    const reps = personalRecord({ metric: 'reps_at_weight', unit: 'reps', at_weight_kg: 30 })
    expect(recordLabel(reps, group('assistance', 'effective'))).toBe('Most repetitions with 30 kg assistance')
    expect(recordLabel(reps, group('added', 'effective'))).toBe('Most repetitions with 30 kg added')
    expect(recordLabel(reps, group('total', 'recorded'))).toBe('Most repetitions at 30 kg')
    expect(recordLabel({ ...reps, at_weight_kg: null }, group('bodyweight', 'effective')))
      .toBe('Most repetitions at bodyweight')
  })

  it('explains a missing estimate with the first blocking note', () => {
    const recorded = group('total', 'recorded')
    const adjustedOnly = strengthSet({
      rir: 4, repetitions: 12, rir_adjusted: null, notes: ['no_body_mass', 'adjusted_above_estimation_range'],
    })
    // With a recorded load, a missing body mass blocks only relative strength.
    expect(missingEstimateReason(adjustedOnly, 'raw', recorded)).toBeNull()
    expect(missingEstimateReason(adjustedOnly, 'rir_adjusted', recorded)).toBe('adjusted_above_estimation_range')
    const noRir = strengthSet({ rir: null, rir_adjusted: null, notes: ['missing_rir'] })
    expect(missingEstimateReason(noRir, 'rir_adjusted', recorded)).toBe('missing_rir')
    const noMass = strengthSet({ load_kg: null, raw: null, rir_adjusted: null, notes: ['no_body_mass'] })
    expect(missingEstimateReason(noMass, 'raw', group('bodyweight', 'effective'))).toBe('no_body_mass')
    expect(estimateGapText('adjusted_above_estimation_range', 15)).toBe('more than 15 repetitions with RIR')
    expect(estimateGapText('above_estimation_range', 15)).toBe('more than 15 repetitions')
    expect(estimateGapText('missing_rir', 15)).toBe('RIR not recorded')
  })

  it('notes an improvement that comes only from body mass', () => {
    expect(bodyMassOnlyNote(personalRecord({}))).toBe('Body mass only: 80 kg → 83 kg')
    expect(bodyMassOnlyNote(personalRecord({ improvement_from_body_mass_only: false }))).toBeNull()
  })
})

describe('headlineRecords', () => {
  const previous = { value: 80, performed_on: '2026-11-20', body_mass_kg: null }

  it('lists loads, repetitions and the estimate, heaviest load first', () => {
    const records = (['relative_strength', 'raw_e1rm', 'reps_at_weight', 'set_volume', 'weight'] as const)
      .map((metric) => personalRecord({ metric, previous }))
    expect(headlineRecords(records).map((record) => record.metric)).toEqual(['weight', 'reps_at_weight', 'raw_e1rm'])
  })

  it('does not repeat the heaviest load, nor call a first result a record', () => {
    const heaviest = personalRecord({ metric: 'weight', value: 85, previous })
    const same = personalRecord({ metric: 'weight_at_reps', at_repetitions: 6, value: 85, previous })
    const other = personalRecord({ metric: 'weight_at_reps', at_repetitions: 8, value: 82.5, previous })
    const first = personalRecord({ metric: 'weight_at_reps', at_repetitions: 9, value: 80, previous: null })
    expect(headlineRecords([same, other, first, heaviest])).toEqual([heaviest, other])
  })
})
