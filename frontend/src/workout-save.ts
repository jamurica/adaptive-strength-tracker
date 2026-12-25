import { ApiError, read, write } from './api'
import type { Workout, WorkoutInput } from './types'
import { contentKey } from './workout-log'

/** The workout behind an open form, between its attempts to save. */
export interface SaveTarget {
  /** A new workout gets its identity here, so that a repeated request cannot record it twice. */
  id: string
  /** Null until the server is known to have the workout. */
  revision: number | null
  /** The contents sent without an answer. The server may have stored any of them. */
  unanswered: string[]
}

export const saveTarget = (workout?: Workout): SaveTarget => ({
  id: workout?.id ?? crypto.randomUUID(), revision: workout?.revision ?? null, unanswered: [],
})

export interface FormApi {
  create: (body: WorkoutInput & { id: string }) => Promise<Workout>
  update: (id: string, body: WorkoutInput & { revision: number; new_ids: true }) => Promise<Workout>
  read: (id: string) => Promise<Workout>
}

const pathOf = (id: string) => `/workouts/${encodeURIComponent(id)}`

const formApi: FormApi = {
  create: (body) => write<Workout>('/workouts', 'POST', body),
  update: (id, body) => write<Workout>(pathOf(id), 'PUT', body),
  read: (id) => read<Workout>(pathOf(id)),
}

/** Without an answer that says no, the request may have been carried out. */
export const isUnanswered = (error: unknown) => !(error instanceof ApiError) || error.status >= 500

/**
 * Saves the form. A conflict after an attempt without an answer is compared with the server: what this
 * form had sent is accepted, or continued with the entries made since. Any other version is refused.
 */
export async function saveWorkout(target: SaveTarget, input: WorkoutInput, api: FormApi = formApi): Promise<Workout> {
  const key = contentKey(input)
  for (;;) {
    try {
      return target.revision === null
        ? await api.create({ ...input, id: target.id })
        : await api.update(target.id, { ...input, revision: target.revision, new_ids: true })
    } catch (error) {
      if (isUnanswered(error)) target.unanswered.push(key)
      if (!(error instanceof ApiError) || error.status !== 409 || target.unanswered.length === 0) throw error
      const stored = await api.read(target.id).catch(() => null)
      const found = stored && contentKey(stored)
      if (!stored || !found || !target.unanswered.includes(found)) throw error
      if (found === key) return stored
      // The refusal was about something else, and asking again would not change it.
      if (stored.revision === target.revision) throw error
      target.revision = stored.revision
    }
  }
}
