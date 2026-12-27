import { useSyncExternalStore } from 'react'
import { dateKey } from './dates'
import { nameKey } from './plan-draft'
import { contentKey, hasEntries } from './workout-log'
import type { DeviceWorkout } from './workout-log'
import type { Exercise } from './types'

const prefix = 'ast.workout.v1.'
const catalogKey = 'ast.catalog.v1'
const logKey = 'ast.log.v1'
/** Workouts removed on purpose. An entry that is missing without being named here was cleared. */
const removedKey = 'ast.removed.v1'
const removedLimit = 50

export type DeviceStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem' | 'key' | 'length'>

/** What is needed to add an exercise without a connection: the shared catalog, no personal data. */
export type CatalogEntry = Pick<
  Exercise, 'id' | 'canonical_name' | 'aliases' | 'status' | 'equipment_type' | 'loading_convention' | 'execution' | 'added_later'
>

/** A plain search for the time without a connection: every typed word is part of one of the names, with or without accents. */
export function matchingEntries(entries: CatalogEntry[], query: string, limit = 12): CatalogEntry[] {
  const words = nameKey(query).split(' ').filter(Boolean)
  const found = entries.filter((entry) => {
    const names = nameKey([entry.canonical_name, ...entry.aliases.map((alias) => alias.name)].join(' '))
    return words.every((word) => names.includes(word))
  })
  return [...found.filter((entry) => !entry.added_later), ...found.filter((entry) => entry.added_later)].slice(0, limit)
}

/**
 * Workouts in progress, one entry each. Writing is synchronous, so a tab closed right after a set is
 * saved has the set. Every change is applied to the stored entry, not to the copy a tab shows, so two
 * tabs add to the same workout.
 */
export class WorkoutStore {
  private readonly storage: () => DeviceStorage
  private readonly now: () => string
  private readonly listeners = new Set<() => void>()
  private readonly parsed = new Map<string, { raw: string; doc: DeviceWorkout | null }>()
  /** Entries that the browser refused to store. They live only as long as the page. */
  private readonly unstored = new Map<string, string>()
  private list: DeviceWorkout[] = []

  constructor(storage: () => DeviceStorage, now: () => string = () => new Date().toISOString()) {
    this.storage = storage
    this.now = now
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => { this.listeners.delete(listener) }
  }

  /** Something may have changed outside this page. */
  notify = () => { for (const listener of [...this.listeners]) listener() }

  isStored = (id: string): boolean => !this.unstored.has(id)

  private raw(id: string): string | null {
    const kept = this.unstored.get(id)
    if (kept !== undefined) return kept
    try {
      return this.storage().getItem(prefix + id)
    } catch {
      return null
    }
  }

  private wasRemoved(id: string): boolean {
    return this.removedIds().includes(id)
  }

  private removedIds(): string[] {
    try {
      const value: unknown = JSON.parse(this.storage().getItem(removedKey) ?? '[]')
      return Array.isArray(value) ? value as string[] : []
    } catch {
      return []
    }
  }

  private keepRemoved(ids: string[]) {
    try {
      this.storage().setItem(removedKey, JSON.stringify(ids))
    } catch {
      // Another open tab may then show a removed workout again. The server knows better.
    }
  }

  /** The browser or the person cleared the storage while this page still shows the workout. */
  private restore(id: string): string | null {
    const known = this.parsed.get(id)
    if (!known?.doc || this.wasRemoved(id)) return null
    try {
      this.storage().setItem(prefix + id, known.raw)
    } catch {
      this.unstored.set(id, known.raw)
    }
    return known.raw
  }

  get = (id: string): DeviceWorkout | null => {
    const raw = this.raw(id) ?? this.restore(id)
    if (raw === null) {
      this.parsed.delete(id)
      return null
    }
    const known = this.parsed.get(id)
    if (known?.raw === raw) return known.doc
    let doc: DeviceWorkout | null = null
    try {
      const value = JSON.parse(raw) as DeviceWorkout
      if (value.version === 1 && value.id === id && Array.isArray(value.content.exercises)) doc = value
    } catch {
      // An unreadable entry is left alone: it may still be read by hand.
    }
    this.parsed.set(id, { raw, doc })
    return doc
  }

  /** Every workout on the device, the last changed first. The same array while nothing changed. */
  all = (): DeviceWorkout[] => {
    const ids = new Set([...this.unstored.keys(), ...this.parsed.keys()])
    try {
      const storage = this.storage()
      for (let index = 0; index < storage.length; index += 1) {
        const key = storage.key(index)
        if (key?.startsWith(prefix)) ids.add(key.slice(prefix.length))
      }
    } catch {
      // Storage is blocked; only the entries of this page exist.
    }
    const found = [...ids].map(this.get).filter((doc) => doc !== null)
      .sort((a, b) => b.saved_at.localeCompare(a.saved_at) || a.id.localeCompare(b.id))
    if (found.length !== this.list.length || found.some((doc, index) => doc !== this.list[index])) this.list = found
    return this.list
  }

  put(doc: DeviceWorkout) {
    const raw = JSON.stringify(doc)
    if (this.wasRemoved(doc.id)) this.keepRemoved(this.removedIds().filter((id) => id !== doc.id))
    this.parsed.set(doc.id, { raw, doc })
    try {
      this.storage().setItem(prefix + doc.id, raw)
      this.unstored.delete(doc.id)
    } catch {
      this.unstored.set(doc.id, raw)
    }
    this.notify()
  }

  /**
   * Applies a change to the stored workout. Null removes it; the same object changes nothing. When
   * the page showed an older entry than the stored one, it is told so even if nothing changes.
   */
  update = (id: string, change: (doc: DeviceWorkout) => DeviceWorkout | null) => {
    const shown = this.parsed.get(id)?.raw ?? null
    const outdated = shown !== null && shown !== this.raw(id)
    const doc = this.get(id)
    const next = doc && change(doc)
    if (!doc || next === doc) {
      if (outdated) this.notify()
      return
    }
    if (next === null) this.remove(id)
    else if (contentKey(next.content) === contentKey(doc.content)) this.put(next)
    else {
      const now = this.now()
      // A workout can be opened days before it is trained. It belongs to the day of its first entry.
      const first = next.auto_day && next.revision === null && !hasEntries(doc.content) && hasEntries(next.content)
      const content = first ? { ...next.content, performed_on: dateKey(new Date(now)) } : next.content
      this.put({ ...next, content, saved_at: now })
    }
  }

  remove = (id: string) => {
    this.unstored.delete(id)
    this.parsed.delete(id)
    try {
      this.storage().removeItem(prefix + id)
    } catch {
      // Nothing was stored.
    }
    this.keepRemoved([...this.removedIds(), id].slice(-removedLimit))
    this.notify()
  }

  keepCatalog(exercises: Exercise[]) {
    const slim: CatalogEntry[] = exercises.map((item) => ({
      id: item.id, canonical_name: item.canonical_name, aliases: item.aliases, status: item.status,
      equipment_type: item.equipment_type, loading_convention: item.loading_convention, execution: item.execution,
      added_later: item.added_later,
    }))
    try {
      this.storage().setItem(catalogKey, JSON.stringify(slim))
    } catch {
      // Without it, adding an exercise needs a connection.
    }
  }

  catalog(): CatalogEntry[] {
    try {
      const value: unknown = JSON.parse(this.storage().getItem(catalogKey) ?? '[]')
      return Array.isArray(value) ? value as CatalogEntry[] : []
    } catch {
      return []
    }
  }

  /** The log of the last answer, for a workout started without a connection. */
  keepLog(id: string) {
    try {
      this.storage().setItem(logKey, id)
    } catch {
      // The first answer to the workout then decides.
    }
  }

  log(): string | null {
    try {
      return this.storage().getItem(logKey)
    } catch {
      return null
    }
  }

  /** Follows changes made by other tabs. */
  watch(target: Window) {
    const changed = (event: StorageEvent) => {
      if (event.key === null || event.key.startsWith(prefix)) this.notify()
    }
    target.addEventListener('storage', changed)
    return () => target.removeEventListener('storage', changed)
  }
}

export const workoutStore = new WorkoutStore(() => window.localStorage)

export function useDeviceWorkouts(): DeviceWorkout[] {
  return useSyncExternalStore(workoutStore.subscribe, workoutStore.all)
}

export function useDeviceWorkout(id: string): DeviceWorkout | null {
  return useSyncExternalStore(workoutStore.subscribe, () => workoutStore.get(id))
}
