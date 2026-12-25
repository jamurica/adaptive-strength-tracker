import { dateKey } from './dates'
import { messages } from './messages'
import type { Equipment, Exercise, Execution, LoadingConvention, Readiness, SetInput, Workout, WorkoutInput, WorkoutStatus } from './types'

export interface SetDraft extends Omit<SetInput, 'weight_kg' | 'repetitions' | 'rir'> {
  key: string
  weight_kg: string
  repetitions: string
  rir: string
}

export interface ExerciseDraft {
  id?: string
  key: string
  exercise_id: string
  exercise_name: string
  equipment_id: string | null
  equipment_name: string | null
  /** Who chose the equipment: nobody yet, the history at the gym, or the user ("none" is a choice too). */
  equipmentChoice: 'open' | 'suggested' | 'own'
  original_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
  defaultConvention: LoadingConvention
  defaultExecution: Execution
  notes: string | null
  discomfort: number | null
  sets: SetDraft[]
}

export interface WorkoutDraft {
  title: string
  performed_on: string
  notes: string | null
  readiness: Readiness
  exercises: ExerciseDraft[]
}

const emptyReadiness: Readiness = {
  sleep_hours: null, energy: null, mood: null, soreness: null, discomfort: null,
}

function numberText(value: number | null): string {
  return value === null ? '' : String(value)
}

function nullableNumber(value: string): number | null {
  return value.trim() === '' ? null : Number(value)
}

export function emptySet(): SetDraft {
  return {
    key: crypto.randomUUID(),
    set_type: 'working',
    status: 'completed',
    weight_kg: '',
    repetitions: '',
    rir: '',
    muscular_failure: null,
    notes: null,
  }
}

/** Nothing was typed into the set, so removing it loses nothing. */
export function isBlank(set: SetDraft): boolean {
  return !set.weight_kg.trim() && !set.repetitions.trim() && !set.rir.trim() && !hasDetails(set)
}

/** One of the rarer fields holds something else than usual. */
export function hasDetails(set: SetDraft): boolean {
  return set.set_type !== 'working' || set.status !== 'completed' || set.muscular_failure !== null || Boolean(set.notes)
}

type PickedExercise = Pick<Exercise, 'id' | 'canonical_name' | 'aliases' | 'loading_convention' | 'execution'>

export function newExercise(exercise: PickedExercise, typedName: string): ExerciseDraft {
  const enteredName = typedName.trim()
  const names = [exercise.canonical_name, ...exercise.aliases.map((alias) => alias.name)]
  const wasEntered = names.some((name) => name.toLowerCase() === enteredName.toLowerCase())
  return {
    key: crypto.randomUUID(),
    exercise_id: exercise.id,
    exercise_name: exercise.canonical_name,
    equipment_id: null,
    equipment_name: null,
    equipmentChoice: 'open',
    original_name: wasEntered ? enteredName : exercise.canonical_name,
    loading_convention: exercise.loading_convention,
    execution: exercise.execution,
    defaultConvention: exercise.loading_convention,
    defaultExecution: exercise.execution,
    notes: null,
    discomfort: null,
    sets: [],
  }
}

/** The user's choice. The loads already typed keep the convention they were typed with. */
export function withEquipment(exercise: ExerciseDraft, equipment: Equipment | null): ExerciseDraft {
  const next: ExerciseDraft = {
    ...exercise,
    equipmentChoice: 'own',
    equipment_id: equipment?.id ?? null,
    equipment_name: equipment?.name ?? null,
  }
  if (exercise.sets.length) return next
  return { ...next, ...loadingWith(exercise, equipment) }
}

/** How loads are meant with this equipment: as it says, else as usual for the exercise. */
export function loadingWith(exercise: ExerciseDraft, equipment: Equipment | null) {
  return {
    loading_convention: equipment && equipment.loading_convention !== 'unknown'
      ? equipment.loading_convention : exercise.defaultConvention,
    execution: equipment && equipment.execution !== 'unknown'
      ? equipment.execution : exercise.defaultExecution,
  }
}

/** Whether the form holds something else than `initial`. A change that was undone is none. */
export function hasChanges(draft: WorkoutDraft, initial: WorkoutDraft): boolean {
  if (draft === initial) return false
  const content = (value: WorkoutDraft) => JSON.stringify(workoutInput(value, 'draft'))
  return content(draft) !== content(initial)
}

export function createDraft(workout?: Workout): WorkoutDraft {
  if (!workout) {
    return {
      title: messages.newWorkoutName,
      performed_on: dateKey(new Date()),
      notes: null,
      readiness: { ...emptyReadiness },
      exercises: [],
    }
  }
  return {
    title: workout.title,
    performed_on: workout.performed_on,
    notes: workout.notes,
    readiness: workout.readiness ?? { ...emptyReadiness },
    exercises: workout.exercises.map((exercise) => ({
      ...exercise,
      key: exercise.id,
      // A finished workout is never asked about. A draft may still wait for an answer.
      equipmentChoice: exercise.equipment_id === null && workout.status !== 'completed' ? 'open' : 'own',
      defaultConvention: exercise.loading_convention,
      defaultExecution: exercise.execution,
      sets: exercise.sets.map((set) => ({
        ...set,
        key: set.id,
        weight_kg: numberText(set.weight_kg),
        repetitions: String(set.repetitions),
        rir: numberText(set.rir),
      })),
    })),
  }
}

export function workoutInput(draft: WorkoutDraft, status: WorkoutStatus): WorkoutInput {
  return {
    title: draft.title.trim(),
    performed_on: draft.performed_on,
    status,
    notes: draft.notes || null,
    readiness: Object.values(draft.readiness).some((value) => value !== null) ? draft.readiness : null,
    exercises: draft.exercises.map((exercise) => ({
      // A new entry keeps the identity it has in the form, so that a repeated request is recognized.
      id: exercise.id ?? exercise.key,
      exercise_id: exercise.exercise_id,
      equipment_id: exercise.equipment_id,
      original_name: exercise.original_name,
      loading_convention: exercise.loading_convention,
      execution: exercise.execution,
      notes: exercise.notes || null,
      discomfort: exercise.discomfort,
      sets: exercise.sets.map((set) => ({
        id: set.id ?? set.key,
        set_type: set.set_type,
        status: set.status,
        weight_kg: exercise.loading_convention === 'bodyweight' ? null : nullableNumber(set.weight_kg),
        repetitions: nullableNumber(set.repetitions) ?? 0,
        rir: nullableNumber(set.rir),
        muscular_failure: set.muscular_failure,
        notes: set.notes || null,
      })),
    })),
  }
}
