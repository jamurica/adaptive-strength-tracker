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

export interface ExerciseInput {
  canonical_name: string
  category: string
  movement_pattern: string
  primary_muscles: string[]
  secondary_muscles: string[]
  equipment_type: EquipmentType
  mechanics: Mechanics
  execution: Execution
  loading_convention: LoadingConvention
  description: string | null
}

export interface Exercise extends ExerciseInput {
  id: string
  aliases: { id: string; name: string }[]
  status: 'active' | 'pending'
  source: string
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
