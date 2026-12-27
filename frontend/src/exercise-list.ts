import type { Exercise, MuscleAssignment, MuscleGroup } from './types'

/** The whole library; a search narrows it on the server. */
export const libraryPath = (query = '') => `/exercises?q=${encodeURIComponent(query.trim())}&limit=500`

export interface LibraryFilter {
  /** The slug of a primary muscle, or nothing for all of them. */
  muscle: string
  equipment: Exercise['equipment_type'] | ''
  /** Only exercises of the owner's workouts. */
  logged: boolean
}

export const noFilter: LibraryFilter = { muscle: '', equipment: '', logged: false }

export function filterExercises(exercises: Exercise[], filter: LibraryFilter): Exercise[] {
  return exercises.filter((exercise) => (
    (!filter.muscle || exercise.muscles.some((item) => item.role === 'primary' && item.muscle === filter.muscle))
    && (!filter.equipment || exercise.equipment_type === filter.equipment)
    && (!filter.logged || exercise.logged === true)
  ))
}

/** The muscles that some exercise trains as a primary one, by group. */
export function primaryMuscles(exercises: Exercise[]): Partial<Record<MuscleGroup, MuscleAssignment[]>> {
  const found = new Map<string, MuscleAssignment>()
  for (const item of exercises.flatMap((exercise) => exercise.muscles)) {
    if (item.role === 'primary' && !found.has(item.muscle)) found.set(item.muscle, item)
  }
  const groups: Partial<Record<MuscleGroup, MuscleAssignment[]>> = {}
  for (const item of [...found.values()].sort((first, second) => first.name.localeCompare(second.name))) {
    (groups[item.group] ??= []).push(item)
  }
  return groups
}

/** The same order, with the exercises of the owner's workouts apart. */
export function byUse<T extends { logged?: boolean }>(exercises: T[]): { logged: T[]; others: T[] } {
  return { logged: exercises.filter((item) => item.logged), others: exercises.filter((item) => !item.logged) }
}
