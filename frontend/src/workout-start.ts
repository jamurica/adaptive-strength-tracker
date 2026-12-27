import { read } from './api'
import { dateKey } from './dates'
import { libraryPath } from './exercise-list'
import { loadSteps } from './load-steps'
import { messages } from './messages'
import { moduleTitle } from './planning-format'
import type { Equipment, Exercise, GroupTarget, NextSessionData, Workout, WorkoutProposal, WorkoutSummary } from './types'
import {
  attemptedSets, contentKey, contentOf, emptyPlan, exerciseFromGroup, loggedExercise, newDeviceWorkout,
  targetOf,
} from './workout-log'
import type { DeviceWorkout, ExercisePlan, LoggedExercise, LoggedWorkout, PreviousSet } from './workout-log'
import type { CatalogEntry, WorkoutStore } from './workout-store'

/** What is read once when a workout starts, and again when an exercise or its equipment is chosen. */
export interface StartContext {
  groups: GroupTarget[]
  equipment: Equipment[]
  catalog: CatalogEntry[]
  /** The training log that a new workout belongs to. */
  log: string | null
}

type GroupKey = Pick<LoggedExercise, 'exercise_id' | 'equipment_id' | 'loading_convention' | 'execution'>

export async function loadContext(store: WorkoutStore, signal?: AbortSignal): Promise<StartContext> {
  // The date of the device: a hosted server can already have, or still have, another day.
  const [targets, equipment, catalog, log] = await Promise.all([
    read<NextSessionData>(`/progression/next-session?as_of=${dateKey(new Date())}`, signal),
    read<Equipment[]>('/equipment', signal),
    read<Exercise[]>(libraryPath(), signal),
    read<{ id: string }>('/log', signal),
  ])
  store.keepCatalog(catalog)
  store.keepLog(log.id)
  return { groups: targets.groups, equipment, catalog, log: log.id }
}

/** During a workout nobody waits for a slow connection: without an answer only the catalog is known. */
export async function contextDuringWorkout(store: WorkoutStore): Promise<StartContext> {
  try {
    return await loadContext(store, AbortSignal.timeout(4000))
  } catch {
    return { groups: [], equipment: [], catalog: store.catalog(), log: store.log() }
  }
}

const previousSets = (sets: PreviousSet[]): PreviousSet[] => (
  sets.map(({ set_type, weight_kg, repetitions }) => ({ set_type, weight_kg, repetitions }))
)

/** The last workout with the same exercise, equipment and loading, and one step of its load. */
export function helpFor(key: GroupKey, context: StartContext): Pick<ExercisePlan, 'previous' | 'steps'> {
  const last = context.groups.find(({ group }) => group.exercise_id === key.exercise_id && group.equipment_id === key.equipment_id
    && group.loading_convention === key.loading_convention && group.execution === key.execution)?.last_session
  const sets = previousSets((last?.sets ?? []).filter((set) => set.status !== 'planned'))
  return {
    previous: last && sets.length ? { performed_on: last.performed_on, sets } : null,
    steps: loadSteps(
      context.equipment.find((item) => item.id === key.equipment_id) ?? null,
      context.catalog.find((item) => item.id === key.exercise_id)?.equipment_type ?? 'unknown',
    ),
  }
}

export interface StartOptions {
  now: Date
  newId: () => string
}

const defaults = (): StartOptions => ({ now: new Date(), newId: () => crypto.randomUUID() })

function build(
  title: string, items: { entry: LoggedExercise; plan: ExercisePlan }[], proposalId: string | null, options: StartOptions,
): DeviceWorkout {
  const content: LoggedWorkout = {
    title, performed_on: dateKey(options.now), status: 'draft', notes: null, readiness: null,
    exercises: items.map((item) => item.entry),
  }
  const plans = Object.fromEntries(items.map((item) => [item.entry.id, item.plan]))
  return newDeviceWorkout(options.newId(), content, plans, options.now.toISOString(), proposalId)
}

export const isAccepted = (proposal: WorkoutProposal): boolean => (
  proposal.id !== null && (proposal.status === 'accepted' || proposal.status === 'modified') && proposal.outcome === null
)

/** An accepted proposal as a workout. Its targets are a plan on the device, not recorded sets. */
export function fromProposal(proposal: WorkoutProposal, context: StartContext, options = defaults()): DeviceWorkout {
  const items = proposal.items.map((item) => {
    const entry = loggedExercise(exerciseFromGroup(item), options.newId())
    return { entry, plan: { target: targetOf(item), substitutes: item.substitutes, ...helpFor(entry, context) } }
  })
  const module = proposal.plan && moduleTitle(proposal.plan.module, proposal.plan.module_name)
  return build(module ?? proposal.gym?.name ?? messages.newWorkoutName, items, proposal.id, options)
}

/** The exercises and loads of an earlier workout as a plan. Observations and notes are not copied. */
export function fromWorkout(workout: Workout, context: StartContext, options = defaults()): DeviceWorkout {
  const items = contentOf(workout).exercises.filter((entry) => attemptedSets(entry).length > 0).map((source) => {
    const entry: LoggedExercise = { ...source, id: options.newId(), notes: null, discomfort: null, sets: [] }
    const previous = { performed_on: workout.performed_on, sets: previousSets(attemptedSets(source)) }
    return { entry, plan: { ...emptyPlan, steps: helpFor(entry, context).steps, previous } }
  })
  return build(workout.title, items, null, options)
}

export const emptyWorkout = (options = defaults()): DeviceWorkout => build(messages.newWorkoutName, [], null, options)

/** A draft of the server, with the sets already recorded. */
export function fromServer(workout: Workout, context: StartContext, options = defaults()): DeviceWorkout {
  const now = options.now.toISOString()
  const content = contentOf(workout)
  const plans = Object.fromEntries(content.exercises.map((entry) => [entry.id, { ...emptyPlan, ...helpFor(entry, context) }]))
  const open = content.exercises.find((entry) => entry.sets.length === 0 || entry.sets.some((set) => set.status === 'planned'))
  return {
    ...newDeviceWorkout(workout.id, content, plans, now),
    log: context.log,
    auto_day: false,
    current: (open ?? content.exercises.at(-1))?.id ?? null,
    revision: workout.revision, synced: contentKey(workout), synced_at: now,
  }
}

/** The newest completed workout, or null without one. */
export async function lastWorkout(): Promise<Workout | null> {
  const last = (await read<WorkoutSummary[]>('/workouts')).find((item) => item.status === 'completed')
  return last ? read<Workout>(`/workouts/${encodeURIComponent(last.id)}`) : null
}
