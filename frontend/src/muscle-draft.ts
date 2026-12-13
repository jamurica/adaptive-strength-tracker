import type { MuscleAssignment, MuscleAssignmentInput, MuscleRole } from './types'

/** Heuristic volume-accounting defaults. They mirror the API and are not EMG measurements. */
export const defaultMuscleWeights: Record<MuscleRole, number> = { primary: 1, secondary: 0.5 }

export interface MuscleRow {
  muscle: string
  name: string
  role: MuscleRole
  /** Blank applies the role default, so changing the role also changes the default weight. */
  weight: string
}

export function muscleRows(assignments: MuscleAssignment[]): MuscleRow[] {
  return assignments.map(({ muscle, name, role, weight }) => ({
    muscle,
    name,
    role,
    weight: weight === defaultMuscleWeights[role] ? '' : String(weight),
  }))
}

export function muscleInputs(rows: MuscleRow[]): MuscleAssignmentInput[] {
  return rows.map(({ muscle, role, weight }) => ({
    muscle,
    role,
    weight: weight.trim() === '' ? null : Number(weight),
  }))
}
