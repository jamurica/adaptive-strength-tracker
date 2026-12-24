import { dateKey, formatDate } from './dates'
import { labels, locale, messages } from './messages'
import { loadText } from './progression-format'
import type { LoadingConvention, SetInput, Workout } from './types'
import { isUnsent } from './workout-log'
import type { DeviceWorkout, ExercisePlan, LoggedExercise } from './workout-log'
import type { SendState } from './workout-sync'

const copy = messages.train
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 3, useGrouping: false })
const timeFormat = new Intl.DateTimeFormat(locale, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })

export const timeText = (instant: string) => timeFormat.format(new Date(instant))

/** "18:31" today, and "Dec 23, 2026, 18:31" on any other day. */
export function momentText(instant: string, now: Date): string {
  const day = dateKey(new Date(instant))
  return day === dateKey(now) ? timeText(instant) : `${formatDate(day)}, ${timeText(instant)}`
}

/** "82.5 kg × 7 · RIR 2", with the kind and a failed status when they are not the usual ones. */
export function setLine(set: SetInput, convention: LoadingConvention): string {
  const load = set.weight_kg === null && convention !== 'bodyweight' ? messages.unknown : loadText(set.weight_kg, convention)
  const line = copy.setLine(load, set.repetitions, set.rir === null ? null : numberFormat.format(set.rir))
  const kind = set.set_type === 'working' ? [] : [labels.setType[set.set_type]]
  const failed = set.status === 'failed' && set.set_type !== 'failed_attempt' ? [labels.setStatus.failed] : []
  return [line, ...kind, ...failed].join(' · ')
}

/** "82.5 kg × 7, 7, 6 (Dec 20, 2026)": the working sets of the last workout with this exercise. */
export function previousLine(previous: ExercisePlan['previous'], convention: LoadingConvention): string | null {
  const sets = previous?.sets.filter((set) => set.set_type !== 'warm_up' && set.set_type !== 'failed_attempt') ?? []
  if (!previous || sets.length === 0) return null
  const runs: { weight: number | null; repetitions: number[] }[] = []
  for (const set of sets) {
    const run = runs.at(-1)
    if (run && run.weight === set.weight_kg) run.repetitions.push(set.repetitions)
    else runs.push({ weight: set.weight_kg, repetitions: [set.repetitions] })
  }
  const text = runs.map((run) => `${loadText(run.weight, convention)} × ${run.repetitions.join(', ')}`).join(' · ')
  return copy.lastOn(text, formatDate(previous.performed_on))
}

/** Where the workout is saved. It never says "server" for something the server has not confirmed. */
export function statusLine(doc: DeviceWorkout, state: SendState, stored: boolean, online: boolean, now = new Date()): string {
  const text = copy.status
  const time = momentText(doc.saved_at, now)
  const unsent = isUnsent(doc)
  if (!stored && (unsent || doc.revision === null)) return text.notKept
  if (doc.conflict) return text.conflict(time)
  if (doc.revision === null && !unsent) return text.nothing
  if (state === 'elsewhere') return text.elsewhere(time)
  if (!unsent) {
    const synced = momentText(doc.synced_at ?? doc.saved_at, now)
    return stored ? text.server(synced) : text.serverOnly(synced)
  }
  if (typeof state === 'object') return text.refused(time, state.refused)
  if (state === 'waiting') return online ? text.noAnswer(time) : text.offline(time)
  return text.sending(time)
}

/** The parts of a workout outside its exercises that differ between two versions. */
export function differentFields(device: DeviceWorkout['content'], server: Workout): { name: string; device: string; server: string }[] {
  const text = copy.conflict
  const readiness = (value: Workout['readiness']) => value && Object.values(value).some((item) => item !== null)
    ? Object.values(value).map((item) => item ?? '–').join(' / ') : text.none
  return [
    { name: text.name, device: device.title.trim(), server: server.title },
    { name: text.date, device: formatDate(device.performed_on), server: formatDate(server.performed_on) },
    { name: text.status, device: labels.workoutStatus[device.status], server: labels.workoutStatus[server.status] },
    { name: text.notes, device: device.notes || text.none, server: server.notes || text.none },
    { name: text.readiness, device: readiness(device.readiness), server: readiness(server.readiness) },
  ].filter((row) => row.device !== row.server)
}

/** How the exercise is loaded, when two versions do not agree on it. */
export function loadingLine(entry: LoggedExercise, other: LoggedExercise | null): string | null {
  if (!other || (entry.loading_convention === other.loading_convention && entry.execution === other.execution)) return null
  return `${labels.convention[entry.loading_convention]} · ${labels.execution[entry.execution]}`
}

/** Everything recorded for an exercise, one line per set. */
export function exerciseLines(entry: LoggedExercise): string[] {
  const sets = entry.sets.map((set) => {
    const line = setLine(set, entry.loading_convention)
    const failure = set.muscular_failure === null ? [] : [set.muscular_failure ? copy.muscularFailure : copy.noMuscularFailure]
    return [set.status === 'planned' ? copy.plannedSet(line) : line, ...failure, ...(set.notes ? [set.notes] : [])].join(' · ')
  })
  return [
    ...(sets.length ? sets : [copy.noSets]),
    ...(entry.equipment_name ? [entry.equipment_name] : []),
    ...(entry.discomfort === null ? [] : [copy.discomfortValue(entry.discomfort)]),
    ...(entry.notes ? [entry.notes] : []),
  ]
}
