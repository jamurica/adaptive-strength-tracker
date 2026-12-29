import type { LoadSteps } from './load-steps'
import type {
  Equipment, Execution, LoadingConvention, PlannedExercise, PlanSubstitute, Readiness, SetInput, SetType, Workout,
  WorkoutExerciseInput, WorkoutInput,
} from './types'

// The workout screen (V0.6a): one workout as it is kept on the device, and every change of it as a
// pure function. Storage is in workout-store.ts and sending in workout-sync.ts.

export type LoggedSet = SetInput & { id: string }

export interface LoggedExercise extends WorkoutExerciseInput {
  id: string
  exercise_name: string
  equipment_name: string | null
  sets: LoggedSet[]
}

export interface LoggedWorkout extends WorkoutInput {
  exercises: LoggedExercise[]
}

export type PreviousSet = Pick<SetInput, 'set_type' | 'weight_kg' | 'repetitions'>

/** What helps to log an exercise. It stays on the device and is never sent. */
export interface ExercisePlan {
  target: PlannedExercise | null
  previous: { performed_on: string; sets: PreviousSet[] } | null
  substitutes: PlanSubstitute[]
  steps: LoadSteps
  /** How the exercise is loaded without a device, kept from before the first choice of equipment. */
  usual?: Pick<LoggedExercise, 'loading_convention' | 'execution'>
}

/** Values typed but not saved. `set_id` names the saved set being corrected. */
export interface SetEntry {
  entry_id: string
  set_id: string | null
  set_type: SetType
  weight: string
  repetitions: string
  rir: number | null
}

export interface DeviceWorkout {
  version: 1
  id: string
  /**
   * The training log it belongs to. Storage belongs to the address, and another database, such as the
   * demo, can run there. Null until the server is known; the first answer decides.
   */
  log: string | null
  /** The accepted proposal it was started from, so that it cannot be started twice. */
  proposal_id: string | null
  content: LoggedWorkout
  /** The date is still that of opening the workout. The first entry sets it to its own day. */
  auto_day: boolean
  plans: Record<string, ExercisePlan>
  /** The exercise on the screen. */
  current: string | null
  entry: SetEntry | null
  /** The last change on this device. */
  saved_at: string
  /** What the server is known to have: its revision and `contentKey`. Null before the first answer. */
  revision: number | null
  synced: string | null
  synced_at: string | null
  /** Digests of the contents sent since then without an answer. The server may have stored any of them. */
  sent: string[]
  /** Another version on the server; `server` is null when the workout was deleted there. */
  conflict: { server: Workout | null } | null
}

const noSteps: LoadSteps = { type: 'unknown', increment: null, loads: [] }
export const emptyPlan: ExercisePlan = { target: null, previous: null, substitutes: [], steps: noSteps }

export const planOf = (doc: DeviceWorkout, entryId: string): ExercisePlan => doc.plans[entryId] ?? emptyPlan

export function newDeviceWorkout(
  id: string, content: LoggedWorkout, plans: Record<string, ExercisePlan>, now: string, proposalId: string | null = null,
): DeviceWorkout {
  return {
    version: 1, id, log: null, proposal_id: proposalId, content, auto_day: true, plans,
    current: content.exercises[0]?.id ?? null, entry: null,
    saved_at: now, revision: null, synced: null, synced_at: null, sent: [], conflict: null,
  }
}

// What is sent, and how two versions are compared.

function readinessOf(value: Readiness | null): Readiness | null {
  if (!value || Object.values(value).every((item) => item === null)) return null
  const { sleep_hours, energy, mood, soreness, discomfort } = value
  return { sleep_hours, energy, mood, soreness, discomfort }
}

/** The recorded part of a workout, in a fixed order, from the device or from the server. */
export function workoutBody(workout: WorkoutInput): WorkoutInput {
  return {
    title: workout.title.trim(),
    performed_on: workout.performed_on,
    status: workout.status,
    notes: workout.notes || null,
    readiness: readinessOf(workout.readiness),
    exercises: workout.exercises.map((entry) => ({
      id: entry.id,
      exercise_id: entry.exercise_id,
      equipment_id: entry.equipment_id,
      original_name: entry.original_name,
      loading_convention: entry.loading_convention,
      execution: entry.execution,
      notes: entry.notes || null,
      discomfort: entry.discomfort,
      sets: entry.sets.map((set) => ({
        id: set.id,
        set_type: set.set_type,
        status: set.status,
        weight_kg: set.weight_kg,
        repetitions: set.repetitions,
        rir: set.rir,
        muscular_failure: set.muscular_failure,
        notes: set.notes || null,
      })),
    })),
  }
}

export const contentKey = (workout: WorkoutInput): string => JSON.stringify(workoutBody(workout))

/**
 * A short stand-in for a `contentKey` that was sent. Hours without a connection leave many of them, and
 * full copies would use up the storage of the browser. Two 53-bit hashes and the length, not a secret.
 */
export function digest(key: string): string {
  const hash = (seed: number) => {
    let a = 0xdeadbeef ^ seed
    let b = 0x41c6ce57 ^ seed
    for (let index = 0; index < key.length; index += 1) {
      const code = key.charCodeAt(index)
      a = Math.imul(a ^ code, 2654435761)
      b = Math.imul(b ^ code, 1597334677)
    }
    a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909)
    b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909)
    return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36)
  }
  return `${key.length}-${hash(0)}-${hash(1)}`
}

export function contentOf(workout: Workout): LoggedWorkout {
  const body = workoutBody(workout)
  return {
    ...body,
    exercises: workout.exercises.map((entry, index) => ({
      ...body.exercises[index],
      id: entry.id,
      exercise_name: entry.exercise_name,
      equipment_name: entry.equipment_name,
      sets: body.exercises[index].sets as LoggedSet[],
    })),
  }
}

const isRecorded = (entry: LoggedExercise) => entry.sets.length > 0 || Boolean(entry.notes) || entry.discomfort !== null

/** A started workout without an entry is not worth a row on the server. */
export const hasEntries = (workout: LoggedWorkout): boolean => workout.exercises.some(isRecorded)

/** The device has something that the server has not confirmed. */
export function isUnsent(doc: DeviceWorkout): boolean {
  // A first request without an answer may have left a draft there, also when its only set is gone again.
  if (doc.revision === null) return hasEntries(doc.content) || doc.sent.length > 0
  return doc.synced !== contentKey(doc.content)
}

export const isAttempted = (set: SetInput): boolean => set.status !== 'planned'
export const attemptedSets = (entry: LoggedExercise): LoggedSet[] => entry.sets.filter(isAttempted)
const isWorking = (set: PreviousSet) => set.set_type !== 'warm_up' && set.set_type !== 'failed_attempt'

/** How many sets the plan has: the target, else the planned sets, else the last workout. */
export function plannedCount(entry: LoggedExercise, plan: ExercisePlan): number | null {
  if (plan.target) return plan.target.sets
  if (entry.sets.some((set) => !isAttempted(set))) return entry.sets.filter(isWorking).length
  return plan.previous ? plan.previous.sets.filter(isWorking).length || null : null
}

export const workingCount = (entry: LoggedExercise): number => attemptedSets(entry).filter(isWorking).length

// The values filled in for the next set.

const numberText = (value: number | null | undefined) => value === null || value === undefined ? '' : String(value)
const nextPlanned = (entry: LoggedExercise) => entry.sets.find((set) => !isAttempted(set))

export function defaultSetType(entry: LoggedExercise): SetType {
  return nextPlanned(entry)?.set_type ?? 'working'
}

/** The working sets to follow, one per set: the target repeated, or the last workout. */
function reference(plan: ExercisePlan): { weight: number | null; repetitions: number | null }[] {
  const { target, previous } = plan
  if (target) {
    return Array.from({ length: Math.max(1, target.sets) }, () => (
      { weight: target.load_kg, repetitions: target.target_reps ?? target.rep_low }
    ))
  }
  return (previous?.sets ?? []).filter(isWorking).map((set) => ({ weight: set.weight_kg, repetitions: set.repetitions }))
}

/**
 * The next set as planned. A load changed in the previous set is kept, and the plan is followed
 * again as soon as the load is the planned one. RIR is an observation, so it always starts empty.
 */
export function suggestSet(entry: LoggedExercise, plan: ExercisePlan, type: SetType = defaultSetType(entry)): SetEntry {
  const filled = (weight: number | null | undefined, repetitions: number | null | undefined): SetEntry => ({
    entry_id: entry.id, set_id: null, set_type: type, rir: null,
    weight: entry.loading_convention === 'bodyweight' ? '' : numberText(weight), repetitions: numberText(repetitions),
  })
  const done = attemptedSets(entry)
  if (type === 'warm_up') {
    const warmUps = done.filter((set) => set.set_type === 'warm_up')
    const next = plan.target?.warm_ups[warmUps.length]
    const last = warmUps.at(-1)
    return next ? filled(next.load_kg, next.repetitions) : filled(last?.weight_kg, last?.repetitions)
  }
  const planned = nextPlanned(entry)
  if (planned && planned.set_type === type) return filled(planned.weight_kg, planned.repetitions || null)
  const working = done.filter(isWorking)
  const before = working.at(-1)
  const steps = reference(plan)
  const step = steps[Math.min(working.length, steps.length - 1)]
  if (!before) return filled(step?.weight, step?.repetitions)
  const stepBefore = steps[Math.min(working.length - 1, steps.length - 1)]
  const followed = stepBefore !== undefined && stepBefore.weight === before.weight_kg
  return filled(followed ? step.weight : before.weight_kg, step?.repetitions ?? before.repetitions)
}

/** The values on the screen: typed ones while they belong to this exercise, else the suggestion. */
export function shownEntry(doc: DeviceWorkout, entry: LoggedExercise): SetEntry {
  const { entry: typed } = doc
  if (typed && typed.entry_id === entry.id && (!typed.set_id || entry.sets.some((set) => set.id === typed.set_id))) return typed
  return suggestSet(entry, planOf(doc, entry.id))
}

// Reading typed values.

/** Accepts a decimal comma, as phone keypads offer it. Undefined: not a number. */
export function parseLoad(text: string): number | null | undefined {
  const value = text.trim().replace(',', '.')
  if (value === '') return null
  return /^\d{1,5}(\.\d{1,3})?$/.test(value) ? Number(value) : undefined
}

export type EntryProblem = 'load' | 'repetitions'

/** The set to store, or what is wrong with the typed values. `before` is the set being corrected. */
export function readEntry(
  typed: SetEntry, convention: LoadingConvention, before?: LoggedSet,
): { set: Omit<LoggedSet, 'id'> } | { problem: EntryProblem } {
  const weight = convention === 'bodyweight' ? null : parseLoad(typed.weight)
  if (weight === undefined || (weight === null && convention !== 'bodyweight' && convention !== 'unknown')) return { problem: 'load' }
  let status: SetInput['status'] = 'completed'
  if (typed.set_type === 'failed_attempt') status = 'failed'
  else if (before && before.set_type !== 'failed_attempt' && isAttempted(before)) status = before.status
  const text = typed.repetitions.trim()
  const repetitions = text === '' && status === 'failed' ? 0 : /^\d{1,3}$/.test(text) ? Number(text) : -1
  if (repetitions < (status === 'failed' ? 0 : 1)) return { problem: 'repetitions' }
  return {
    set: {
      set_type: typed.set_type, status, weight_kg: weight, repetitions, rir: typed.rir,
      muscular_failure: before?.muscular_failure ?? null, notes: before?.notes ?? null,
    },
  }
}

// Changes. Each returns the same object when there is nothing to change.

const newId = (): string => crypto.randomUUID()

function withExercises(doc: DeviceWorkout, exercises: LoggedExercise[]): DeviceWorkout {
  return { ...doc, content: { ...doc.content, exercises } }
}

function changeExercise(doc: DeviceWorkout, entryId: string, change: (entry: LoggedExercise) => LoggedExercise): DeviceWorkout {
  if (!doc.content.exercises.some((entry) => entry.id === entryId)) return doc
  return withExercises(doc, doc.content.exercises.map((entry) => entry.id === entryId ? change(entry) : entry))
}

/**
 * Saves the next set. `number` is the one on the pressed button: when it is no longer the next one,
 * another press or another tab has already saved it, and nothing is added.
 */
export function addSet(doc: DeviceWorkout, entryId: string, number: number, set: Omit<LoggedSet, 'id'>, id = newId()): DeviceWorkout {
  const entry = doc.content.exercises.find((item) => item.id === entryId)
  if (!entry || attemptedSets(entry).length !== number - 1) return doc
  const index = entry.sets.findIndex((item) => !isAttempted(item))
  const planned = index < 0 ? undefined : entry.sets[index]
  const sets = [...entry.sets]
  // A planned set is completed in its place. A set of another kind, such as a warm-up, goes before it.
  if (planned?.set_type === set.set_type) sets[index] = { ...set, id: planned.id, notes: set.notes ?? planned.notes }
  else sets.splice(index < 0 ? sets.length : index, 0, { ...set, id })
  return { ...changeExercise(doc, entryId, (item) => ({ ...item, sets })), entry: null }
}

export function correctSet(doc: DeviceWorkout, entryId: string, setId: string, set: Omit<LoggedSet, 'id'>): DeviceWorkout {
  const changed = changeExercise(doc, entryId, (entry) => (
    { ...entry, sets: entry.sets.map((item) => item.id === setId ? { ...set, id: setId } : item) }
  ))
  return { ...changed, entry: null }
}

export function removeSet(doc: DeviceWorkout, entryId: string, setId: string): DeviceWorkout {
  const changed = changeExercise(doc, entryId, (entry) => ({ ...entry, sets: entry.sets.filter((item) => item.id !== setId) }))
  return { ...changed, entry: null }
}

export function describeExercise(
  doc: DeviceWorkout, entryId: string, values: Partial<Pick<LoggedExercise, 'notes' | 'discomfort'>>,
): DeviceWorkout {
  return changeExercise(doc, entryId, (entry) => ({ ...entry, ...values }))
}

export const showExercise = (doc: DeviceWorkout, entryId: string): DeviceWorkout => (
  doc.current === entryId ? doc : { ...doc, current: entryId, entry: null }
)

export interface NewExercise {
  exercise_id: string
  exercise_name: string
  original_name: string
  equipment_id: string | null
  equipment_name: string | null
  loading_convention: LoadingConvention
  execution: Execution
}

export function loggedExercise(exercise: NewExercise, id = newId()): LoggedExercise {
  return { ...exercise, id, notes: null, discomfort: null, sets: [] }
}

/** Adds an exercise after the one on the screen and shows it. */
export function addExercise(doc: DeviceWorkout, exercise: NewExercise, plan: ExercisePlan, id = newId()): DeviceWorkout {
  const exercises = [...doc.content.exercises]
  const index = exercises.findIndex((entry) => entry.id === doc.current)
  exercises.splice(index < 0 ? exercises.length : index + 1, 0, loggedExercise(exercise, id))
  return { ...withExercises(doc, exercises), plans: { ...doc.plans, [id]: plan }, current: id, entry: null }
}

export function removeExercise(doc: DeviceWorkout, entryId: string): DeviceWorkout {
  const index = doc.content.exercises.findIndex((entry) => entry.id === entryId)
  if (index < 0) return doc
  const exercises = doc.content.exercises.filter((entry) => entry.id !== entryId)
  const plans = Object.fromEntries(Object.entries(doc.plans).filter(([id]) => id !== entryId))
  const current = doc.current === entryId ? (exercises[index] ?? exercises.at(-1))?.id ?? null : doc.current
  return { ...withExercises(doc, exercises), plans, current, entry: null }
}

/**
 * Trains a substitute instead. Without a recorded entry it takes the place of the exercise; else the
 * recorded sets stay where they are and the substitute follows them.
 */
export function takeSubstitute(
  doc: DeviceWorkout, entryId: string, exerciseId: string, extra: Pick<ExercisePlan, 'previous' | 'steps'>, id = newId(),
): DeviceWorkout {
  const entry = doc.content.exercises.find((item) => item.id === entryId)
  const plan = planOf(doc, entryId)
  const found = plan.substitutes.find((item) => item.group.exercise_id === exerciseId)
  if (!entry || !found) return doc
  const others = plan.substitutes.filter((item) => item !== found)
  const back = plan.target ? [{ ...plan.target, other_equipment: false }] : []
  const nextPlan: ExercisePlan = { target: targetOf(found), ...extra, substitutes: [...back, ...others] }
  const added = addExercise({ ...doc, current: entryId }, exerciseFromGroup(found), nextPlan, id)
  return isRecorded(entry) ? added : { ...removeExercise(added, entryId), current: id }
}

/** The target alone, without what a proposal says around it. */
export function targetOf(item: PlannedExercise): PlannedExercise {
  const { group, sets, rep_low, rep_high, target_reps, above_range, target_rir, load_kg, needs_own_load, warm_ups } = item
  return { group, sets, rep_low, rep_high, target_reps, above_range, target_rir, load_kg, needs_own_load, warm_ups }
}

export function exerciseFromGroup({ group }: PlannedExercise): NewExercise {
  return {
    exercise_id: group.exercise_id, exercise_name: group.exercise_name, original_name: group.exercise_name,
    equipment_id: group.equipment_id, equipment_name: group.equipment_name,
    loading_convention: group.loading_convention, execution: group.execution,
  }
}

/** Equipment sets the convention and execution only while the exercise has no set, as in the workout form. */
export function chooseEquipment(
  doc: DeviceWorkout, entryId: string, equipment: Equipment | null, extra: Pick<ExercisePlan, 'previous' | 'steps'>,
): DeviceWorkout {
  const found = doc.content.exercises.find((entry) => entry.id === entryId)
  if (!found) return doc
  const { loading_convention, execution } = found
  // Without a device, or with one that does not say it, the exercise is loaded as before any choice.
  const usual = planOf(doc, entryId).usual ?? { loading_convention, execution }
  const changed = changeExercise(doc, entryId, (entry) => {
    const next = { ...entry, equipment_id: equipment?.id ?? null, equipment_name: equipment?.name ?? null }
    if (entry.sets.length) return next
    return {
      ...next,
      loading_convention: equipment && equipment.loading_convention !== 'unknown' ? equipment.loading_convention : usual.loading_convention,
      execution: equipment && equipment.execution !== 'unknown' ? equipment.execution : usual.execution,
    }
  })
  // A target belongs to its own equipment, so it does not follow a change.
  const plan = { ...planOf(doc, entryId), ...extra, target: null, usual }
  return { ...changed, plans: { ...doc.plans, [entryId]: plan }, entry: null }
}

export const canFinish = (doc: DeviceWorkout): boolean => doc.content.exercises.some((entry) => attemptedSets(entry).length > 0)
export const leftOut = (doc: DeviceWorkout): LoggedExercise[] => doc.content.exercises.filter((entry) => !isRecorded(entry))

/** Completes the workout. Exercises without any entry were not trained, so they are left out. */
export function finishWorkout(doc: DeviceWorkout): DeviceWorkout {
  if (!canFinish(doc)) return doc
  const exercises = doc.content.exercises.filter(isRecorded)
  return { ...doc, entry: null, content: { ...doc.content, status: 'completed', exercises } }
}

export const reopenWorkout = (doc: DeviceWorkout): DeviceWorkout => (
  { ...doc, content: { ...doc.content, status: 'draft' }, current: doc.content.exercises.at(-1)?.id ?? null }
)

// A conflict: the person chooses, nothing is overwritten before that.

/** The server's version replaces the one on the device. Null: the device keeps nothing. */
export function takeServer(doc: DeviceWorkout, server: Workout | null, now: string): DeviceWorkout | null {
  if (!server || server.status === 'completed') return null
  const content = contentOf(server)
  const current = content.exercises.some((entry) => entry.id === doc.current) ? doc.current : content.exercises[0]?.id ?? null
  return {
    ...doc, content, current, entry: doc.entry && current === doc.entry.entry_id ? doc.entry : null, conflict: null, sent: [],
    revision: server.revision, synced: contentKey(server), synced_at: now, saved_at: now,
  }
}

/** The version of the device is sent next, on top of the version that was shown. */
export function takeDevice(doc: DeviceWorkout): DeviceWorkout {
  if (!doc.conflict) return doc
  const { server } = doc.conflict
  return { ...doc, conflict: null, sent: [], revision: server?.revision ?? null, synced: server ? contentKey(server) : null }
}

/** The exercises that both versions have, in another order. */
export function differentOrder(device: LoggedWorkout, server: LoggedWorkout): boolean {
  const order = (one: LoggedWorkout, other: LoggedWorkout) => (
    one.exercises.map((entry) => entry.id).filter((id) => other.exercises.some((entry) => entry.id === id)).join()
  )
  return order(device, server) !== order(server, device)
}

export interface VersionRow {
  name: string
  device: LoggedExercise | null
  server: LoggedExercise | null
  different: boolean
}

/** Exercises of both versions side by side, in the order of the device, then those only on the server. */
export function compareVersions(device: LoggedWorkout, server: LoggedWorkout): VersionRow[] {
  const key = (entry: LoggedExercise) => JSON.stringify(workoutBody({ ...device, exercises: [entry] }).exercises[0])
  const others = new Map(server.exercises.map((entry) => [entry.id, entry]))
  const rows: VersionRow[] = device.exercises.map((entry) => {
    const other = others.get(entry.id) ?? null
    others.delete(entry.id)
    return { name: entry.exercise_name, device: entry, server: other, different: !other || key(entry) !== key(other) }
  })
  return [...rows, ...[...others.values()].map((entry) => (
    { name: entry.exercise_name, device: null, server: entry, different: true }
  ))]
}
