import { describe, expect, it } from 'vitest'
import type { Exercise, Workout } from '../src/types'
import { createDraft, emptySet, newExercise, workoutInput } from '../src/workout-draft'

// Synthetic observations used to test serialization and editing.
const exercise: Exercise = {
  id: 'exercise-id',
  canonical_name: 'Synthetic press',
  category: 'Strength',
  movement_pattern: 'Push',
  primary_muscles: [],
  secondary_muscles: [],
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
        sets: [{
          id: 'set-id', set_type: 'working', status: 'completed', weight_kg: null, repetitions: 5,
          rir: 0, muscular_failure: false, notes: null,
        }],
      }],
    }
    const draft = createDraft(workout)
    const payload = workoutInput(draft, 'completed')
    expect(payload.readiness?.discomfort).toBe(0)
    expect(payload.exercises[0]).toMatchObject({
      id: 'row-id', exercise_id: 'known-id', original_name: 'Former movement',
      sets: [{ id: 'set-id', weight_kg: null, rir: 0, muscular_failure: false }],
    })
  })
})
