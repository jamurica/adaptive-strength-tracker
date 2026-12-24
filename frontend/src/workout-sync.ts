import { useSyncExternalStore } from 'react'
import { ApiError, read, write } from './api'
import type { Workout, WorkoutInput } from './types'
import { contentKey, isUnsent, takeServer, workoutBody } from './workout-log'
import type { DeviceWorkout } from './workout-log'
import { workoutStore } from './workout-store'
import type { WorkoutStore } from './workout-store'

export interface WorkoutApi {
  create: (body: WorkoutInput & { id: string }) => Promise<Workout>
  update: (id: string, body: WorkoutInput & { revision: number; new_ids: true }) => Promise<Workout>
  read: (id: string) => Promise<Workout>
}

/** `retry`: no answer, so the same content is sent again later. `refused`: sending it again is useless. */
export type SendResult = { state: 'done' } | { state: 'retry' } | { state: 'refused'; reason: string }

const done: SendResult = { state: 'done' }
const retry: SendResult = { state: 'retry' }
const temporary = (status: number) => status >= 500 || status === 408 || status === 425 || status === 429
const notFound = (error: unknown) => error instanceof ApiError && error.status === 404

/**
 * Sends one workout until the server has everything the device has. The revision decides whether a
 * request is accepted, so a repeated one never records anything twice.
 */
export async function sendWorkout(
  store: Pick<WorkoutStore, 'get' | 'update'>, id: string, api: WorkoutApi, now = () => new Date().toISOString(),
): Promise<SendResult> {
  // Each round ends with an answer; entries made in the meantime need another one.
  for (let round = 0; round < 50; round += 1) {
    const doc = store.get(id)
    if (!doc || doc.conflict) return done
    if (!isUnsent(doc)) {
      if (doc.revision !== null && doc.content.status === 'completed') store.update(id, () => null)
      return done
    }
    const key = contentKey(doc.content)
    // Remembered before the request: if the answer is lost, the server may still have stored it.
    if (!doc.sent.includes(key)) store.update(id, (current) => ({ ...current, sent: [...current.sent, key] }))
    try {
      const body = workoutBody(doc.content)
      const saved = doc.revision === null
        ? await api.create({ ...body, id })
        : await api.update(id, { ...body, revision: doc.revision, new_ids: true })
      store.update(id, (current) => ({ ...current, revision: saved.revision, synced: key, synced_at: now(), sent: [] }))
    } catch (error) {
      if (!(error instanceof ApiError) || temporary(error.status)) return retry
      if (error.status !== 409 && error.status !== 404) return { state: 'refused', reason: error.message }
      const answer = await compareWithServer(store, id, doc, api, now)
      if (answer === 'same-revision') return { state: 'refused', reason: error.message }
      if (answer !== null) return answer
    }
  }
  return retry
}

/** After a refused revision: continue from a version of this device, or ask about any other one. */
async function compareWithServer(
  store: Pick<WorkoutStore, 'get' | 'update'>, id: string, asked: DeviceWorkout, api: WorkoutApi, now: () => string,
): Promise<SendResult | 'same-revision' | null> {
  let server: Workout | null
  try {
    server = await api.read(id)
  } catch (error) {
    if (!notFound(error)) return retry
    server = null
  }
  // The refusal was about something else: an exercise, a device or an identity.
  if (server ? server.revision === asked.revision : asked.revision === null) return 'same-revision'
  store.update(id, (doc) => {
    if (!server) return { ...doc, conflict: { server } }
    const key = contentKey(server)
    const own = key === doc.synced || doc.sent.includes(key) || key === contentKey(doc.content)
    return own
      ? { ...doc, revision: server.revision, synced: key, synced_at: now(), sent: [] }
      : { ...doc, conflict: { server } }
  })
  return null
}

/** Shows a newer version of the server while the device has nothing unsent. */
export async function refreshWorkout(
  store: Pick<WorkoutStore, 'get' | 'update'>, id: string, api: WorkoutApi, now = () => new Date().toISOString(),
): Promise<void> {
  const doc = store.get(id)
  if (!doc || doc.revision === null || doc.conflict || isUnsent(doc)) return
  let server: Workout | null
  try {
    server = await api.read(id)
  } catch (error) {
    if (!notFound(error)) return
    server = null
  }
  store.update(id, (current) => {
    // An entry made during the request is sent as usual, and a difference is found there.
    if (isUnsent(current) || current.conflict || current.revision !== doc.revision) return current
    if (server && server.revision <= doc.revision!) return current
    return takeServer(current, server, now())
  })
}

export type SendState = 'idle' | 'sending' | 'waiting' | { refused: string }

const requestTimeout = 15_000
const longestDelay = 30_000

export const workoutApi: WorkoutApi = {
  create: (body) => write<Workout>('/workouts', 'POST', body, AbortSignal.timeout(requestTimeout)),
  update: (id, body) => write<Workout>(`/workouts/${encodeURIComponent(id)}`, 'PUT', body, AbortSignal.timeout(requestTimeout)),
  read: (id) => read<Workout>(`/workouts/${encodeURIComponent(id)}`, AbortSignal.timeout(requestTimeout)),
}

/** Sends the workouts of the device in the background, on every page of the application. */
export class WorkoutSender {
  private readonly store: WorkoutStore
  private readonly api: WorkoutApi
  private readonly states = new Map<string, SendState>()
  private readonly active = new Set<string>()
  private readonly attempted = new Map<string, string>()
  private readonly failures = new Map<string, number>()
  private readonly timers = new Map<string, ReturnType<typeof setTimeout>>()
  private readonly listeners = new Set<() => void>()

  constructor(store: WorkoutStore, api: WorkoutApi) {
    this.store = store
    this.api = api
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => { this.listeners.delete(listener) }
  }

  stateOf = (id: string): SendState => this.states.get(id) ?? 'idle'

  private setState(id: string, state: SendState) {
    this.states.set(id, state)
    for (const listener of [...this.listeners]) listener()
  }

  /** Sends what is new. Content that failed waits for its timer, unless `again` asks for it now. */
  sendAll = (again = false) => {
    for (const doc of this.store.all()) {
      if (doc.conflict) continue
      const finished = doc.revision !== null && doc.content.status === 'completed'
      if (!isUnsent(doc) && !finished) continue
      if (!again && this.attempted.get(doc.id) === contentKey(doc.content)) continue
      void this.send(doc.id)
    }
  }

  /** The page is opened again or the connection is back. */
  wake = () => {
    this.failures.clear()
    this.sendAll(true)
    for (const doc of this.store.all()) this.refresh(doc.id)
  }

  /** The screen of a workout is opened: it may have changed on the server in the meantime. */
  refresh = (id: string) => { void refreshWorkout(this.store, id, this.api) }

  private async send(id: string) {
    if (this.active.has(id)) return
    this.active.add(id)
    clearTimeout(this.timers.get(id))
    this.setState(id, 'sending')
    let result: SendResult = retry
    try {
      result = await this.alone(id, () => sendWorkout(this.store, id, this.api))
    } finally {
      this.active.delete(id)
      const doc = this.store.get(id)
      // The decision after a conflict can keep the same content, so it is not marked as tried.
      if (doc && !doc.conflict) this.attempted.set(id, contentKey(doc.content))
      else this.attempted.delete(id)
      if (result.state === 'retry') {
        const failed = (this.failures.get(id) ?? 0) + 1
        this.failures.set(id, failed)
        this.timers.set(id, setTimeout(() => void this.send(id), Math.min(longestDelay, 1000 * 2 ** failed)))
      } else {
        this.failures.delete(id)
      }
      this.setState(id, result.state === 'retry' ? 'waiting' : result.state === 'refused' ? { refused: result.reason } : 'idle')
      // An entry made between the last answer and this line.
      if (result.state === 'done' && doc && !doc.conflict && isUnsent(doc)) void this.send(id)
    }
  }

  /** One tab at a time where the browser can arrange it. The revision protects the others. */
  private alone<T>(id: string, work: () => Promise<T>): Promise<T> {
    const locks = typeof navigator === 'undefined' ? undefined : navigator.locks
    return locks ? locks.request(`ast-workout-${id}`, work) as Promise<T> : work()
  }

  start(target: Window) {
    const visible = () => { if (target.document.visibilityState === 'visible') this.wake() }
    // A note changes with every key, so sending waits for a short pause.
    let pause: ReturnType<typeof setTimeout> | undefined
    const stopFollowing = this.store.subscribe(() => {
      clearTimeout(pause)
      pause = setTimeout(() => this.sendAll(), 250)
    })
    const stopWatching = this.store.watch(target)
    target.addEventListener('online', this.wake)
    target.document.addEventListener('visibilitychange', visible)
    this.wake()
    return () => {
      clearTimeout(pause)
      stopFollowing()
      stopWatching()
      target.removeEventListener('online', this.wake)
      target.document.removeEventListener('visibilitychange', visible)
      for (const timer of this.timers.values()) clearTimeout(timer)
      this.timers.clear()
    }
  }
}

export const workoutSender = new WorkoutSender(workoutStore, workoutApi)

export function useSendState(id: string): SendState {
  return useSyncExternalStore(workoutSender.subscribe, () => workoutSender.stateOf(id))
}
