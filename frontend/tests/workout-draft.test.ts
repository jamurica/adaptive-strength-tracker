import { describe, expect, it } from 'vitest'
import type { Exercise, Workout } from '../src/types'
import { muscleInputs, muscleRows } from '../src/muscle-draft'
import { createDraft, emptySet, hasChanges, hasDetails, isBlank, newExercise, workoutInput } from '../src/workout-draft'

// Synthetic observations used to test serialization and editing.
const exercise: Exercise = {
  id: 'exercise-id',
  canonical_name: 'Synthetic press',
  category: 'Strength',
  movement_pattern: 'Push',
  muscles: [],
  unmapped_muscle_labels: [],
  equipment_type: 'barbell',
  mechanics: 'compound',
  execution: 'bilateral',
  loading_convention: 'total',
  description: null,
  aliases: [{ id: 'alias-id', name: 'Sample press' }],
  status: 'active',
  source: 'Test fixture',
}

describe('workout editor payload', () => {
  it('distinguishes unknown and zero RIR and preserves the entered load', () => {
    const draft = createDraft()
    draft.exercises = [{
      ...newExercise(exercise, 'sample press'),
      sets: [
        { ...emptySet(), weight_kg: '32.5', repetitions: '8', rir: '' },
        { ...emptySet(), weight_kg: '35', repetitions: '6', rir: '0' },
      ],
    }]
    const payload = workoutInput(draft, 'completed')
    expect(payload.exercises[0].original_name).toBe('sample press')
    expect(payload.exercises[0].sets).toMatchObject([
      { weight_kg: 32.5, repetitions: 8, rir: null },
      { weight_kg: 35, repetitions: 6, rir: 0 },
    ])
    expect(payload.exercises[0]).not.toHaveProperty('key')
    expect(payload.exercises[0].discomfort).toBeNull()
  })

  it('sends half-step RIR and distinguishes unrecorded and zero exercise discomfort', () => {
    const draft = createDraft()
    const base = newExercise(exercise, 'Synthetic press')
    draft.exercises = [
      { ...base, discomfort: 0, sets: [{ ...emptySet(), weight_kg: '40', repetitions: '10', rir: '2.5' }] },
      { ...base, key: 'second', discomfort: 3, sets: [{ ...emptySet(), weight_kg: '42.5', repetitions: '8', rir: '0.5' }] },
      { ...base, key: 'third', sets: [] },
    ]
    const payload = workoutInput(draft, 'completed')
    expect(payload.exercises.map((entry) => entry.discomfort)).toEqual([0, 3, null])
    expect(payload.exercises.map((entry) => entry.sets[0]?.rir)).toEqual([2.5, 0.5, undefined])
  })

  it('keeps saved row identities, original exercise name and zero-valued observations on edit', () => {
    const workout: Workout = {
      id: 'workout-id',
      title: 'Synthetic session',
      performed_on: '2026-01-15',
      status: 'completed',
      notes: null,
      readiness: { sleep_hours: null, energy: null, mood: null, soreness: null, discomfort: 0 },
      created_at: '2026-01-15T00:00:00Z',
      updated_at: '2026-01-15T00:00:00Z',
      revision: 1,
      exercises: [{
        id: 'row-id',
        exercise_id: 'known-id',
        exercise_name: 'Canonical movement',
        original_name: 'Former movement',
        equipment_id: null,
        equipment_name: null,
        loading_convention: 'bodyweight',
        execution: 'bilateral',
        notes: null,
        discomfort: 0,
        sets: [{
          id: 'set-id', set_type: 'working', status: 'completed', weight_kg: null, repetitions: 5,
          rir: 1.5, muscular_failure: false, notes: null,
        }],
      }],
    }
    const draft = createDraft(workout)
    expect(draft.exercises[0].sets[0].rir).toBe('1.5')
    const payload = workoutInput(draft, 'completed')
    expect(payload.readiness?.discomfort).toBe(0)
    expect(payload.exercises[0]).toMatchObject({
      id: 'row-id', exercise_id: 'known-id', original_name: 'Former movement', discomfort: 0,
      sets: [{ id: 'set-id', weight_kg: null, rir: 1.5, muscular_failure: false }],
    })
  })
})

describe('one set in a row', () => {
  it('keeps every filled field of the second line in sight', () => {
    expect(hasDetails(emptySet())).toBe(false)
    expect(hasDetails({ ...emptySet(), weight_kg: '80', repetitions: '8', rir: '2' })).toBe(false)
    for (const filled of [{ set_type: 'amrap' }, { status: 'failed' }, { muscular_failure: false }, { notes: 'Slow' }] as const) {
      expect(hasDetails({ ...emptySet(), ...filled })).toBe(true)
    }
  })

  it('calls a set empty only when removing it loses nothing', () => {
    expect(isBlank(emptySet())).toBe(true)
    for (const filled of [{ weight_kg: '0' }, { repetitions: '8' }, { rir: '1' }, { notes: 'Skipped' }, { status: 'planned' }] as const) {
      expect(isBlank({ ...emptySet(), ...filled })).toBe(false)
    }
  })
})

describe('unsaved changes', () => {
  it('are found by content, so a change that was undone is none', () => {
    const initial = createDraft()
    expect(hasChanges(initial, initial)).toBe(false)
    const added = { ...initial, exercises: [newExercise(exercise, 'press')] }
    expect(hasChanges(added, initial)).toBe(true)
    expect(hasChanges({ ...added, exercises: [] }, initial)).toBe(false)
    expect(hasChanges({ ...initial, title: 'Other' }, initial)).toBe(true)
  })

  it('give a new entry one identity for all attempts to save it', () => {
    const draft = createDraft()
    draft.exercises = [{ ...newExercise(exercise, 'press'), sets: [{ ...emptySet(), weight_kg: '40', repetitions: '8' }] }]
    const [first, second] = [workoutInput(draft, 'draft'), workoutInput(draft, 'completed')]
    expect(first.exercises[0].id).toBeTruthy()
    expect(second.exercises[0].id).toBe(first.exercises[0].id)
    expect(second.exercises[0].sets[0].id).toBe(first.exercises[0].sets[0].id)
  })
})

describe('muscle assignment rows', () => {
  it('leaves default weights blank and sends custom weights as numbers', () => {
    const rows = muscleRows([
      { muscle: 'pectorals', name: 'Pectorals', group: 'chest', role: 'primary', weight: 1 },
      { muscle: 'triceps', name: 'Triceps', group: 'arms', role: 'secondary', weight: 0.5 },
      { muscle: 'anterior_deltoids', name: 'Anterior deltoids', group: 'shoulders', role: 'secondary', weight: 0.25 },
    ])
    expect(rows.map((row) => row.weight)).toEqual(['', '', '0.25'])
    // A blank weight follows the role default after a role change.
    rows[1] = { ...rows[1], role: 'primary' }
    expect(muscleInputs(rows)).toEqual([
      { muscle: 'pectorals', role: 'primary', weight: null },
      { muscle: 'triceps', role: 'primary', weight: null },
      { muscle: 'anterior_deltoids', role: 'secondary', weight: 0.25 },
    ])
  })
})
