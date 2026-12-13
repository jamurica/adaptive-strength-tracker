export type EquipmentType =
  | 'barbell' | 'dumbbell' | 'kettlebell' | 'machine' | 'cable'
  | 'bodyweight' | 'band' | 'other' | 'unknown'
export type LoadingConvention =
  | 'total' | 'per_hand' | 'per_side' | 'bodyweight' | 'added' | 'assistance' | 'unknown'
export type Execution = 'bilateral' | 'unilateral' | 'unknown'
export type Mechanics = 'compound' | 'isolation' | 'unknown'
export type WorkoutStatus = 'draft' | 'completed'
export type SetStatus = 'planned' | 'completed' | 'failed'
export type SetType = 'warm_up' | 'working' | 'back_off' | 'drop' | 'amrap' | 'failed_attempt'
export type MuscleRole = 'primary' | 'secondary'
export type MuscleGroup = 'chest' | 'shoulders' | 'arms' | 'core' | 'back' | 'hips' | 'legs' | 'neck'
export type MuscleView = 'front' | 'back' | 'both'

export interface Muscle {
  slug: string
  name: string
  group: MuscleGroup
  view: MuscleView
}

/** Weight is a heuristic volume-accounting coefficient. Null applies the role default. */
export interface MuscleAssignmentInput {
  muscle: string
  role: MuscleRole
  weight: number | null
}

export interface MuscleAssignment {
  muscle: string
  name: string
  group: MuscleGroup
  role: MuscleRole
  weight: number
}

export interface UnmappedMuscleLabel {
  label: string
  role: MuscleRole
  reason: 'ambiguous' | 'unrecognized' | 'duplicate'
}

export interface ExerciseMetadata {
  canonical_name: string
  category: string
  movement_pattern: string
  equipment_type: EquipmentType
  mechanics: Mechanics
  execution: Execution
  loading_convention: LoadingConvention
  description: string | null
}

export interface ExerciseInput extends ExerciseMetadata {
  muscles: MuscleAssignmentInput[]
}

export interface Exercise extends ExerciseMetadata {
  id: string
  aliases: { id: string; name: string }[]
  status: 'active' | 'pending'
  source: string
  muscles: MuscleAssignment[]
  unmapped_muscle_labels: UnmappedMuscleLabel[]
}

export interface ExerciseMusclesUpdate {
  muscles: MuscleAssignmentInput[]
  unmapped_muscle_labels: Pick<UnmappedMuscleLabel, 'label' | 'role'>[]
}

export interface ExerciseRequest {
  id: string
  exercise_id: string
  original_name: string
  status: 'pending' | 'approved' | 'merged'
  resolved_exercise_id: string | null
  created_at: string
  resolved_at: string | null
}

export interface EquipmentInput {
  name: string
  gym_name: string | null
  manufacturer: string | null
  model: string | null
  equipment_type: EquipmentType
  mechanical_ratio: number | null
  load_increment_kg: number | null
  available_loads_kg: number[]
  loading_convention: LoadingConvention
  execution: Execution
}

export interface Equipment extends EquipmentInput {
  id: string
  gym_id: string | null
}

export interface SetInput {
  id?: string
  set_type: SetType
  status: SetStatus
  weight_kg: number | null
  repetitions: number
  rir: number | null
  muscular_failure: boolean | null
  notes: string | null
}

export interface WorkoutExerciseInput {
  id?: string
  exercise_id: string
  equipment_id: string | null
  original_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  notes: string | null
  /** Discomfort during this exercise, 0–5. Null means not recorded, which differs from 0. */
  discomfort: number | null
  sets: SetInput[]
}

export interface Readiness {
  sleep_hours: number | null
  energy: number | null
  mood: number | null
  soreness: number | null
  discomfort: number | null
}

export interface WorkoutInput {
  title: string
  performed_on: string
  status: WorkoutStatus
  notes: string | null
  readiness: Readiness | null
  exercises: WorkoutExerciseInput[]
}

interface WorkoutExercise extends WorkoutExerciseInput {
  id: string
  exercise_name: string
  equipment_name: string | null
  sets: (SetInput & { id: string })[]
}

export interface Workout extends WorkoutInput {
  id: string
  revision: number
  created_at: string
  updated_at: string
  exercises: WorkoutExercise[]
}

export interface WorkoutSummary {
  id: string
  title: string
  performed_on: string
  status: WorkoutStatus
  exercise_count: number
  set_count: number
  discomfort: { exercise_name: string; discomfort: number }[]
}

export interface DashboardData {
  completed_workouts: number
  draft_workouts: number
  logged_sets: number
  recent_workouts: WorkoutSummary[]
  weekly_activity: { week_start: string; workouts: number }[]
}

export interface TransferResult {
  created: number
  skipped: number
}

export const circumferenceFields = [
  'neck_cm', 'chest_cm', 'waist_cm', 'hips_cm', 'arm_cm', 'thigh_cm', 'calf_cm',
] as const
export type CircumferenceField = (typeof circumferenceFields)[number]

export type BodyMeasurementInput = {
  measured_on: string
  body_mass_kg: number | null
  notes: string | null
} & Record<CircumferenceField, number | null>

export type BodyMeasurement = BodyMeasurementInput & {
  id: string
  created_at: string
  updated_at: string
}
