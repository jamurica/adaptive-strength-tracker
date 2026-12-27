import { describe, expect, it } from 'vitest'
import { byUse, filterExercises, libraryPath, noFilter, primaryMuscles } from '../src/exercise-list'
import type { Exercise, MuscleAssignment } from '../src/types'

const muscle = (slug: string, group: MuscleAssignment['group'], role: MuscleAssignment['role']): MuscleAssignment =>
  ({ muscle: slug, name: slug.replaceAll('-', ' '), group, role, weight: role === 'primary' ? 1 : 0.5 })
const exercise = (id: string, values: Partial<Exercise>): Exercise => ({
  id, canonical_name: id, category: '', movement_pattern: '', equipment_type: 'barbell', mechanics: 'compound',
  execution: 'bilateral', loading_convention: 'total', description: null, aliases: [], status: 'active', source: 'Synthetic', muscles: [],
  unmapped_muscle_labels: [], logged: false, ...values,
})
const bench = exercise('bench', { logged: true, muscles: [muscle('mid-chest', 'chest', 'primary'), muscle('triceps', 'arms', 'secondary')] })
const fly = exercise('fly', { equipment_type: 'cable', muscles: [muscle('mid-chest', 'chest', 'primary')] })
const pushdown = exercise('pushdown', { equipment_type: 'cable', muscles: [muscle('triceps', 'arms', 'primary')] })
const own = exercise('own', { equipment_type: 'other', status: 'pending', logged: true })
const library = [bench, fly, own, pushdown]
const ids = (exercises: Exercise[]) => exercises.map((item) => item.id)

describe('the exercise library', () => {
  it('asks for the whole library, with the words of a search', () => {
    expect(libraryPath()).toBe('/exercises?q=&limit=500')
    expect(libraryPath(' łydki & uda ')).toBe('/exercises?q=%C5%82ydki%20%26%20uda&limit=500')
  })

  it('narrows the list by a primary muscle, the equipment and the own workouts, in the same order', () => {
    expect(filterExercises(library, noFilter)).toEqual(library)
    expect(ids(filterExercises(library, { ...noFilter, muscle: 'mid-chest' }))).toEqual(['bench', 'fly'])
    expect(ids(filterExercises(library, { ...noFilter, muscle: 'triceps' }))).toEqual(['pushdown'])
    expect(ids(filterExercises(library, { ...noFilter, equipment: 'cable' }))).toEqual(['fly', 'pushdown'])
    expect(ids(filterExercises(library, { ...noFilter, logged: true }))).toEqual(['bench', 'own'])
    expect(ids(filterExercises(library, { muscle: 'mid-chest', equipment: 'cable', logged: false }))).toEqual(['fly'])
    expect(filterExercises(library, { muscle: 'triceps', equipment: 'cable', logged: true })).toEqual([])
  })

  it('offers only the muscles that some exercise trains as a primary one, each once', () => {
    const groups = primaryMuscles(library)
    expect(Object.keys(groups).sort()).toEqual(['arms', 'chest'])
    expect(groups.chest?.map((item) => item.muscle)).toEqual(['mid-chest'])
    expect(groups.arms?.map((item) => item.muscle)).toEqual(['triceps'])
    expect(primaryMuscles([own])).toEqual({})
  })

  it('puts the exercises of the own workouts apart', () => {
    const { logged, others } = byUse(library)
    expect([ids(logged), ids(others)]).toEqual([['bench', 'own'], ['fly', 'pushdown']])
  })
})
