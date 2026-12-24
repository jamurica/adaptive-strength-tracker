import { useSyncExternalStore } from 'react'
import { ApiError, read, write } from './api'
import type { Workout, WorkoutInput } from './types'
import { contentKey, digest, isUnsent, takeServer, workoutBody } from './workout-log'
import type { DeviceWorkout } from './workout-log'
import { workoutStore } from './workout-store'
import type { WorkoutStore } from './workout-store'

/** Every request names the training log of the workout, and the server refuses it for another one. */
export interface WorkoutApi {
  log: () => Promise<string>
  create: (body: WorkoutInput & { id: string }, log: string) => Promise<Workout>
  update: (id: string, body: WorkoutInput & { revision: number; new_ids: true }, log: string) => Promise<Workout>
  read: (id: string, log: string) => Promise<Workout>
  remove: (id: string, log: string) => Promise<void>
}

/**
 * `retry`: no answer, so the same content is sent again later. `refused`: sending the content of `key`
 * again is useless. `elsewhere`: AST runs with another training log now, so nothing is sent.
 */
export type SendResult = { state: 'done' | 'retry' | 'elsewhere' } | { state: 'refused'; reason: string; key: string }

const done: SendResult = { state: 'done' }
const retry: SendResult = { state: 'retry' }
const temporary = (status: number) => status >= 500 || status === 408 || status === 425 || status === 429
const elsewhere: SendResult = { state: 'elsewhere' }
const hasStatus = (error: unknown, status: number) => error instanceof ApiError && error.status === status
const notFound = (error: unknown) => hasStatus(error, 404)
const otherLog = (error: unknown) => hasStatus(error, 412)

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
    if (!doc.log) {
      try {
        const log = await api.log()
        store.update(id, (current) => current.log ? current : { ...current, log })
      } catch {
        return retry
      }
      continue
    }
    const key = contentKey(doc.content)
    const sent = digest(key)
    // Remembered before the request: if the answer is lost, the server may still have stored it.
    if (!doc.sent.includes(sent)) store.update(id, (current) => ({ ...current, sent: [...current.sent, sent] }))
    try {
      const body = workoutBody(doc.content)
      const saved = doc.revision === null
        ? await api.create({ ...body, id }, doc.log)
        : await api.update(id, { ...body, revision: doc.revision, new_ids: true }, doc.log)
      store.update(id, (current) => ({ ...current, revision: saved.revision, synced: key, synced_at: now(), sent: [] }))
    } catch (error) {
      if (!(error instanceof ApiError) || temporary(error.status)) return retry
      const refused: SendResult = { state: 'refused', reason: error.message, key }
      if (error.status !== 409 && error.status !== 404) {
        // The server said that it did not store this content.
        store.update(id, (current) => ({ ...current, sent: current.sent.filter((item) => item !== sent) }))
        return otherLog(error) ? elsewhere : refused
      }
      const answer = await compareWithServer(store, id, doc, doc.log, api, now)
      if (answer === 'same-revision') return refused
      if (answer !== null) return answer
    }
  }
  return retry
}

/** After a refused revision: continue from a version of this device, or ask about any other one. */
async function compareWithServer(
  store: Pick<WorkoutStore, 'get' | 'update'>, id: string, asked: DeviceWorkout, log: string, api: WorkoutApi, now: () => string,
): Promise<SendResult | 'same-revision' | null> {
  let server: Workout | null
  try {
    server = await api.read(id, log)
  } catch (error) {
    if (otherLog(error)) return elsewhere
    if (!notFound(error)) return retry
    server = null
  }
  // The refusal was about something else: an exercise, a device or an identity.
  if (server ? server.revision === asked.revision : asked.revision === null) return 'same-revision'
  store.update(id, (doc) => {
    if (!server) return { ...doc, conflict: { server } }
    const key = contentKey(server)
    const own = key === doc.synced || doc.sent.includes(digest(key)) || key === contentKey(doc.content)
    return own
      ? { ...doc, revision: server.revision, synced: key, synced_at: now(), sent: [] }
      : { ...doc, conflict: { server } }
  })
  return null
}

/** Shows a newer version of the server while the device has nothing unsent. True: AST runs with another log now. */
export async function refreshWorkout(
  store: Pick<WorkoutStore, 'get' | 'update'>, id: string, api: WorkoutApi, now = () => new Date().toISOString(),
): Promise<boolean> {
  const doc = store.get(id)
  if (!doc || !doc.log || doc.revision === null || doc.conflict || isUnsent(doc)) return false
  let server: Workout | null
  try {
    server = await api.read(id, doc.log)
  } catch (error) {
    if (otherLog(error)) return true
    if (!notFound(error)) return false
    server = null
  }
  store.update(id, (current) => {
    // An entry made during the request is sent as usual, and a difference is found there.
    if (isUnsent(current) || current.conflict || current.revision !== doc.revision) return current
    if (server && server.revision <= doc.revision!) return current
    return takeServer(current, server, now())
  })
  return false
}

export type SendState = 'idle' | 'sending' | 'waiting' | 'elsewhere' | { refused: string }

const requestTimeout = 15_000
const longestDelay = 30_000
/** Longer than a request takes. A tab that the phone froze keeps its lock for as long as it sleeps. */
export const lockTimeout = 20_000
const inLog = (log: string) => ({ 'X-AST-Log': log })
const timeout = () => AbortSignal.timeout(requestTimeout)
const pathOf = (id: string) => `/workouts/${encodeURIComponent(id)}`

export const workoutApi: WorkoutApi = {
  log: async () => (await read<{ id: string }>('/log', timeout())).id,
  create: (body, log) => write<Workout>('/workouts', 'POST', body, timeout(), inLog(log)),
  update: (id, body, log) => write<Workout>(pathOf(id), 'PUT', body, timeout(), inLog(log)),
  read: (id, log) => read<Workout>(pathOf(id), timeout(), inLog(log)),
  remove: (id, log) => write<void>(pathOf(id), 'DELETE', undefined, timeout(), inLog(log)),
}

/**
 * One tab at a time where the browser can arrange it. The revision protects the others, so nobody
 * waits for the lock longer than a request can take.
 */
export async function withLock<T>(
  locks: Pick<LockManager, 'request'> | undefined, name: string, work: () => Promise<T>, limit = lockTimeout,
): Promise<T> {
  if (!locks) return work()
  const waiting = new AbortController()
  const timer = setTimeout(() => waiting.abort(), limit)
  let started = false
  try {
    return await (locks.request(name, { signal: waiting.signal }, () => {
      started = true
      clearTimeout(timer)
      return work()
    }) as Promise<T>)
  } catch (error) {
    if (started) throw error
    return work()
  } finally {
    clearTimeout(timer)
  }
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
  refresh = (id: string) => {
    void refreshWorkout(this.store, id, this.api).then((other) => {
      if (other) this.setState(id, 'elsewhere')
      else if (this.stateOf(id) === 'elsewhere' && !this.active.has(id)) this.setState(id, 'idle')
    })
  }

  /**
   * Deletes a workout here and on the server, after a request that is still under way. A workout of
   * another log disappears from this device only. `removing` runs just before it is gone.
   */
  discard = (id: string, removing: () => void): Promise<void> => this.alone(id, async () => {
    const doc = this.store.get(id)
    if (!doc) return
    // A first request without an answer may have created it, so the server is asked in that case too.
    if (doc.log && (doc.revision !== null || doc.sent.length > 0)) {
      try {
        await this.api.remove(id, doc.log)
      } catch (error) {
        if (!notFound(error) && !otherLog(error)) throw error
      }
    }
    clearTimeout(this.timers.get(id))
    removing()
    this.store.remove(id)
  })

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
      const tried = doc && (result.state === 'refused' ? result.key : contentKey(doc.content))
      if (tried && !doc.conflict) this.attempted.set(id, tried)
      else this.attempted.delete(id)
      if (result.state === 'retry') {
        const failed = (this.failures.get(id) ?? 0) + 1
        this.failures.set(id, failed)
        this.timers.set(id, setTimeout(() => void this.send(id), Math.min(longestDelay, 1000 * 2 ** failed)))
      } else {
        this.failures.delete(id)
      }
      this.setState(id, result.state === 'retry' ? 'waiting' : result.state === 'refused' ? { refused: result.reason }
        : result.state === 'elsewhere' ? 'elsewhere' : 'idle')
      // An entry made between the last answer and this line.
      const newer = result.state === 'done' || (result.state === 'refused' && doc && contentKey(doc.content) !== result.key)
      if (newer && doc && !doc.conflict && isUnsent(doc)) void this.send(id)
    }
  }

  private alone<T>(id: string, work: () => Promise<T>): Promise<T> {
    return withLock(typeof navigator === 'undefined' ? undefined : navigator.locks, `ast-workout-${id}`, work)
  }

  start(target: Window) {
    const visible = () => { if (target.document.visibilityState === 'visible') this.wake() }
    // The browser keeps nothing, so closing the page would lose what the server does not have.
    const closing = (event: BeforeUnloadEvent) => {
      if (this.store.all().some((doc) => !this.store.isStored(doc.id) && isUnsent(doc))) event.preventDefault()
    }
    // A note changes with every key, so sending waits for a short pause.
    let pause: ReturnType<typeof setTimeout> | undefined
    const stopFollowing = this.store.subscribe(() => {
      clearTimeout(pause)
      pause = setTimeout(() => this.sendAll(), 250)
    })
    const stopWatching = this.store.watch(target)
    target.addEventListener('online', this.wake)
    target.document.addEventListener('visibilitychange', visible)
    target.addEventListener('beforeunload', closing)
    this.wake()
    return () => {
      clearTimeout(pause)
      stopFollowing()
      stopWatching()
      target.removeEventListener('online', this.wake)
      target.document.removeEventListener('visibilitychange', visible)
      target.removeEventListener('beforeunload', closing)
      for (const timer of this.timers.values()) clearTimeout(timer)
      this.timers.clear()
    }
  }
}

export const workoutSender = new WorkoutSender(workoutStore, workoutApi)

export function useSendState(id: string): SendState {
  return useSyncExternalStore(workoutSender.subscribe, () => workoutSender.stateOf(id))
}
