import { describe, expect, it, vi } from 'vitest'
import { ApiError } from '../src/api'
import type { Workout, WorkoutInput } from '../src/types'
import { addSet, contentKey, finishWorkout, isUnsent, loggedExercise, newDeviceWorkout, removeSet, takeDevice } from '../src/workout-log'
import type { DeviceWorkout } from '../src/workout-log'
import { WorkoutStore } from '../src/workout-store'
import type { DeviceStorage } from '../src/workout-store'
import { refreshWorkout, sendWorkout, withLock, WorkoutSender } from '../src/workout-sync'
import type { WorkoutApi } from '../src/workout-sync'

class MemoryStorage implements DeviceStorage {
  readonly items = new Map<string, string>()
  full = false
  get length() { return this.items.size }
  key(index: number) { return [...this.items.keys()][index] ?? null }
  getItem(key: string) { return this.items.get(key) ?? null }
  removeItem(key: string) { this.items.delete(key) }
  setItem(key: string, value: string) {
    if (this.full) throw new Error('QuotaExceededError')
    this.items.set(key, value)
  }
}

/** The rules of the API that matter here: revisions, taken identities, 404 and lost answers. */
class ScriptedServer implements WorkoutApi {
  readonly workouts = new Map<string, Workout>()
  readonly requests: string[] = []
  /** The database that runs at the address now. */
  logId = 'own'
  /** The next requests: `lost` stores and does not answer, `down` does nothing, a function runs first. */
  readonly script: ('lost' | 'down' | (() => void))[] = []

  log = async () => this.logId

  private async answer<T>(name: string, log: string, work: () => T): Promise<T> {
    this.requests.push(name)
    const step = this.script.shift()
    if (step === 'down') throw new TypeError('Failed to fetch')
    if (log !== this.logId) throw new ApiError('This workout belongs to another training log.', 412)
    if (typeof step === 'function') step()
    const result = work()
    if (step === 'lost') throw new TypeError('Failed to fetch')
    return result
  }

  store(id: string, body: WorkoutInput, revision: number): Workout {
    const names = { exercise_name: 'Bench', equipment_name: null }
    const workout = {
      ...body, id, revision, created_at: '', updated_at: '',
      exercises: body.exercises.map((entry) => ({ ...entry, ...names })),
    } as Workout
    this.workouts.set(id, structuredClone(workout))
    return workout
  }

  create = ({ id, ...body }: WorkoutInput & { id: string }, log: string) => this.answer('create', log, () => {
    if (this.workouts.has(id)) throw new ApiError('Conflict', 409)
    return this.store(id, body, 1)
  })

  update = (id: string, { revision, ...body }: WorkoutInput & { revision: number; new_ids: true }, log: string) => (
    this.answer('update', log, () => {
      const current = this.workouts.get(id)
      if (!current) throw new ApiError('Workout not found.', 404)
      if (current.revision !== revision) throw new ApiError('The workout changed.', 409)
      return this.store(id, body, revision + 1)
    })
  )

  read = (id: string, log: string) => this.answer('read', log, () => {
    const current = this.workouts.get(id)
    if (!current) throw new ApiError('Workout not found.', 404)
    return structuredClone(current)
  })

  remove = (id: string, log: string) => this.answer('remove', log, () => {
    if (!this.workouts.delete(id)) throw new ApiError('Workout not found.', 404)
  })

  /** Somebody else saves the workout, for example in the workout form. */
  edit(change: (workout: Workout) => void) {
    const workout = this.workouts.get('w')!
    change(workout)
    workout.revision += 1
  }
}

const now = () => '2026-12-24T10:00:00.000Z'
const set = (repetitions: number) => ({
  set_type: 'working' as const, status: 'completed' as const, weight_kg: 80, repetitions, rir: null, muscular_failure: null, notes: null,
})

function setup() {
  const storage = new MemoryStorage()
  const store = new WorkoutStore(() => storage, now)
  const server = new ScriptedServer()
  store.put(newDeviceWorkout('w', {
    title: 'Push day', performed_on: '2026-12-24', status: 'draft', notes: null, readiness: null,
    exercises: [loggedExercise({
      exercise_id: 'bench', exercise_name: 'Bench', original_name: 'Bench', equipment_id: null, equipment_name: null,
      loading_convention: 'total', execution: 'bilateral',
    }, 'e')],
  }, {}, now()))
  const save = (number: number, repetitions = number) => store.update('w', (doc) => addSet(doc, 'e', number, set(repetitions), `s${number}`))
  const send = () => sendWorkout(store, 'w', server, now)
  const onServer = () => server.workouts.get('w')!.exercises[0].sets.map((item) => item.repetitions)
  return { storage, store, server, save, send, onServer, doc: () => store.get('w') as DeviceWorkout }
}

describe('sending', () => {
  it('sends nothing before the first entry, then creates and updates one workout', async () => {
    const { server, save, send, onServer, doc } = setup()
    expect(await send()).toEqual({ state: 'done' })
    expect(server.requests).toEqual([])
    save(1)
    await send()
    save(2)
    await send()
    await send()
    expect([server.requests, onServer(), doc().revision, doc().sent, isUnsent(doc())])
      .toEqual([['create', 'update'], [1, 2], 2, [], false])
  })

  it('keeps every entry without a connection and sends them together', async () => {
    const { server, save, send, onServer, doc } = setup()
    server.script.push('down', 'down')
    save(1)
    expect(await send()).toEqual({ state: 'retry' })
    save(2)
    expect(await send()).toEqual({ state: 'retry' })
    expect(isUnsent(doc())).toBe(true)
    expect(await send()).toEqual({ state: 'done' })
    expect([onServer(), server.workouts.size]).toEqual([[1, 2], 1])
  })

  it('continues after a lost answer to the first request, also with newer entries', async () => {
    const { server, save, send, onServer, doc } = setup()
    server.script.push('lost')
    save(1)
    expect(await send()).toEqual({ state: 'retry' })
    save(2)
    expect(await send()).toEqual({ state: 'done' })
    expect(server.requests).toEqual(['create', 'create', 'read', 'update'])
    expect([onServer(), server.workouts.size, doc().conflict]).toEqual([[1, 2], 1, null])
  })

  it('continues after lost answers to updates and repeats nothing', async () => {
    const { server, save, send, onServer, doc } = setup()
    save(1)
    await send()
    server.script.push('lost', 'down')
    save(2)
    await send()
    save(3)
    await send()
    expect(await send()).toEqual({ state: 'done' })
    expect([onServer(), doc().conflict, doc().sent]).toEqual([[1, 2, 3], null, []])
    // The same content again after a lost answer needs no second write.
    server.script.push('lost')
    save(4)
    await send()
    const { revision } = server.workouts.get('w')!
    await send()
    expect([server.workouts.get('w')!.revision, doc().revision]).toEqual([revision, revision])
  })

  it('sends an entry made during a request afterwards', async () => {
    const { server, save, send, onServer } = setup()
    save(1)
    server.script.push(() => save(2))
    await send()
    expect([server.requests, onServer()]).toEqual([['create', 'update'], [1, 2]])
  })

  it('asks when the server has another version, and sends nothing until the answer', async () => {
    const { store, server, save, send, onServer, doc } = setup()
    save(1)
    await send()
    server.edit((workout) => { workout.exercises[0].sets[0].repetitions = 12 })
    save(2)
    expect(await send()).toEqual({ state: 'done' })
    expect(doc().conflict?.server?.exercises[0].sets[0].repetitions).toBe(12)
    save(3)
    const asked = server.requests.length
    await send()
    expect([server.requests.length, onServer()]).toEqual([asked, [12]])

    store.update('w', takeDevice)
    await send()
    expect([onServer(), doc().conflict]).toEqual([[1, 2, 3], null])
  })

  it('asks again when the server changed while the question was open', async () => {
    const { store, server, save, send, doc } = setup()
    save(1)
    await send()
    server.edit((workout) => { workout.title = 'First edit' })
    save(2)
    await send()
    server.edit((workout) => { workout.title = 'Second edit' })
    store.update('w', takeDevice)
    await send()
    expect(doc().conflict?.server?.title).toBe('Second edit')
  })

  it('asks when the workout was deleted, and can create it again', async () => {
    const { store, server, save, send, onServer, doc } = setup()
    save(1)
    await send()
    server.workouts.delete('w')
    save(2)
    await send()
    expect(doc().conflict).toEqual({ server: null })
    store.update('w', takeDevice)
    await send()
    expect(onServer()).toEqual([1, 2])
  })

  it('empties a draft whose only set is gone after a lost answer', async () => {
    const { store, server, save, send, onServer, doc } = setup()
    server.script.push('lost')
    save(1)
    await send()
    store.update('w', (current) => removeSet(current, 'e', 's1'))
    expect(isUnsent(doc())).toBe(true)
    expect(await send()).toEqual({ state: 'done' })
    expect([onServer(), isUnsent(doc())]).toEqual([[], false])
  })

  it('reports a refusal and does not take it for a conflict', async () => {
    const { server, save, send, doc } = setup()
    save(1)
    await send()
    server.script.push(() => { throw new ApiError('Exercise not found.', 404) })
    save(2)
    expect(await send()).toMatchObject({ state: 'refused', reason: 'Exercise not found.' })
    server.script.push(() => { throw new ApiError('Broken.', 422) })
    expect(await send()).toMatchObject({ state: 'refused', reason: 'Broken.' })
    expect(doc().sent).toEqual([])
    server.script.push(() => { throw new ApiError('Busy.', 503) })
    expect(await send()).toEqual({ state: 'retry' })
    expect([doc().conflict, isUnsent(doc())]).toEqual([null, true])
  })

  it('forgets a finished workout only when the server has it', async () => {
    const { store, server, save, send, doc } = setup()
    save(1)
    store.update('w', finishWorkout)
    server.script.push('down')
    await send()
    expect(doc().content.status).toBe('completed')
    await send()
    expect([store.get('w'), server.workouts.get('w')!.status]).toEqual([null, 'completed'])
  })
})

describe('another database at the same address', () => {
  it('never gets a workout of this one, and this one gets it later', async () => {
    const { server, save, send, onServer, doc } = setup()
    save(1)
    server.script.push('down')
    await send()
    // The demo starts at the same address.
    const own = new Map(server.workouts)
    server.logId = 'demo'
    expect(await send()).toEqual({ state: 'elsewhere' })
    expect([server.workouts.size, isUnsent(doc()), doc().log]).toEqual([0, true, 'own'])
    server.logId = 'own'
    own.forEach((workout, id) => server.workouts.set(id, workout))
    expect(await send()).toEqual({ state: 'done' })
    expect(onServer()).toEqual([1])
  })

  it('does not make a workout of this one look deleted', async () => {
    const { store, server, save, send, doc } = setup()
    save(1)
    await send()
    server.logId = 'demo'
    server.workouts.clear()
    expect(await refreshWorkout(store, 'w', server, now)).toBe(true)
    save(2)
    expect(await send()).toEqual({ state: 'elsewhere' })
    expect([doc().conflict, doc().content.exercises[0].sets.length]).toEqual([null, 2])
  })

  it('waits for the first answer when the log is not known, and then keeps to it', async () => {
    const { store, server, save, send, doc } = setup()
    save(1)
    server.log = async () => { throw new TypeError('Failed to fetch') }
    expect(await send()).toEqual({ state: 'retry' })
    expect([server.requests, doc().log]).toEqual([[], null])
    server.log = async () => 'own'
    await send()
    expect([doc().log, store.get('w')?.revision]).toEqual(['own', 1])
  })
})

describe('storage of the device', () => {
  it('holds a long time without a connection in a few kilobytes', async () => {
    const { storage, server, save, send } = setup()
    for (let number = 1; number <= 60; number += 1) {
      server.script.push('down')
      save(number, 5)
      await send()
    }
    const size = storage.items.get('ast.workout.v1.w')!.length
    const content = contentKey(JSON.parse(storage.items.get('ast.workout.v1.w')!).content).length
    expect(size).toBeLessThan(content * 1.5)
  })

  it('gets a workout back that was cleared while a page shows it', () => {
    const { storage, store, save, doc } = setup()
    save(1)
    storage.items.clear()
    expect(doc().content.exercises[0].sets).toHaveLength(1)
    storage.items.clear()
    save(2)
    expect(new WorkoutStore(() => storage).get('w')?.content.exercises[0].sets.map((item) => item.id)).toEqual(['s1', 's2'])
    storage.items.clear()
    expect(store.all().map((item) => item.id)).toEqual(['w'])
    storage.items.clear()
    storage.full = true
    expect([store.get('w')?.id, store.isStored('w')]).toEqual(['w', false])
  })

  it('does not bring back a workout that another tab removed', () => {
    const { storage, store, save } = setup()
    save(1)
    const other = new WorkoutStore(() => storage, now)
    expect(other.get('w')).not.toBeNull()
    store.remove('w')
    expect([other.get('w'), other.all(), storage.items.has('ast.workout.v1.w')]).toEqual([null, [], false])
  })
})

describe('the day of a workout', () => {
  const at = (day: string, change?: (store: WorkoutStore) => void) => {
    const storage = new MemoryStorage()
    let time = '2026-12-21T18:00:00.000Z'
    const store = new WorkoutStore(() => storage, () => time)
    store.put(newDeviceWorkout('w', { ...setup().doc().content, performed_on: '2026-12-21' }, {}, time))
    change?.(store)
    time = `${day}T18:00:00.000Z`
    store.update('w', (doc) => addSet(doc, 'e', 1, set(5), 'a'))
    time = '2026-12-30T18:00:00.000Z'
    store.update('w', (doc) => addSet(doc, 'e', 2, set(5), 'b'))
    return store.get('w')!.content.performed_on
  }

  it('is that of the first set, not of opening it, and stays when the training goes on', () => {
    expect(at('2026-12-21')).toBe('2026-12-21')
    expect(at('2026-12-23')).toBe('2026-12-23')
  })

  it('stays as chosen by the person', () => {
    const chosen = (store: WorkoutStore) => store.update('w', (doc) => (
      { ...doc, auto_day: false, content: { ...doc.content, performed_on: '2026-12-20' } }
    ))
    expect(at('2026-12-23', chosen)).toBe('2026-12-20')
  })
})

describe('the sender', () => {
  it('waits for the lock of another tab only for a limited time', async () => {
    vi.useFakeTimers()
    try {
      // The lock of a frozen tab: the request ends only when it is given up.
      const frozen = {
        request: (_name: string, options: LockOptions) => new Promise((_resolve, reject) => {
          options.signal!.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
        }),
      } as unknown as LockManager
      const work = vi.fn(async () => 'sent')
      const result = withLock(frozen, 'w', work, 1000)
      await vi.advanceTimersByTimeAsync(999)
      expect(work).not.toHaveBeenCalled()
      await vi.advanceTimersByTimeAsync(1)
      expect(await result).toBe('sent')
      // An error of the work itself is not a reason to repeat it.
      const free = { request: (_name: string, _options: LockOptions, run: () => unknown) => run() } as unknown as LockManager
      const failing = vi.fn(async () => { throw new Error('No.') })
      await expect(withLock(free, 'w', failing, 1000)).rejects.toThrow('No.')
      expect(failing).toHaveBeenCalledTimes(1)
    } finally {
      vi.useRealTimers()
    }
  })

  it('tries an entry that was made while another one was refused', async () => {
    const { store, server, save, onServer } = setup()
    save(1)
    server.script.push(() => {
      save(2)
      throw new ApiError('Refused once.', 422)
    })
    const sender = new WorkoutSender(store, server)
    sender.sendAll()
    await vi.waitFor(() => expect(onServer()).toEqual([1, 2]))
  })

  it('discards after a request that is still under way, and also without an answer to it', async () => {
    const { store, server, save, send } = setup()
    save(1)
    server.script.push('lost')
    await send()
    expect(server.workouts.size).toBe(1)
    const sender = new WorkoutSender(store, server)
    server.script.push('down')
    await expect(sender.discard('w', () => undefined)).rejects.toThrow()
    expect(store.get('w')).not.toBeNull()
    await sender.discard('w', () => undefined)
    expect([server.workouts.size, store.get('w')]).toEqual([0, null])
  })

  it('discards a workout of another log from the device only', async () => {
    const { store, server, save, send } = setup()
    save(1)
    await send()
    server.logId = 'demo'
    await new WorkoutSender(store, server).discard('w', () => undefined)
    expect([server.workouts.size, store.get('w')]).toEqual([1, null])
  })
})

describe('refreshing', () => {
  it('shows a newer version only without unsent entries', async () => {
    const { store, server, save, send, doc } = setup()
    save(1)
    await send()
    server.edit((workout) => { workout.title = 'Renamed' })
    await refreshWorkout(store, 'w', server, now)
    expect([doc().content.title, doc().revision, isUnsent(doc())]).toEqual(['Renamed', 2, false])

    server.edit((workout) => { workout.title = 'Again' })
    server.script.push(() => save(2))
    await refreshWorkout(store, 'w', server, now)
    expect([doc().content.title, doc().content.exercises[0].sets.length]).toEqual(['Renamed', 2])
  })

  it('drops a workout that was finished or deleted elsewhere', async () => {
    for (const change of [(server: ScriptedServer) => server.edit((workout) => { workout.status = 'completed' }),
      (server: ScriptedServer) => { server.workouts.delete('w') }]) {
      const { store, server, save, send } = setup()
      save(1)
      await send()
      server.script.push('down')
      await refreshWorkout(store, 'w', server, now)
      expect(store.get('w')).not.toBeNull()
      change(server)
      await refreshWorkout(store, 'w', server, now)
      expect(store.get('w')).toBeNull()
    }
  })
})

describe('the store', () => {
  it('keeps entries for a new page and applies changes of two tabs to the same workout', () => {
    const { storage, store, save } = setup()
    const other = new WorkoutStore(() => storage, now)
    expect(other.get('w')?.content.title).toBe('Push day')
    save(1)
    other.update('w', (doc) => addSet(doc, 'e', 1, set(9), 'duplicate'))
    other.update('w', (doc) => addSet(doc, 'e', 2, set(2), 's2'))
    expect(store.get('w')?.content.exercises[0].sets.map((item) => item.id)).toEqual(['s1', 's2'])
  })

  it('shows the newer workout after a refused press in a tab that missed a change', () => {
    const { storage, store, save } = setup()
    const other = new WorkoutStore(() => storage, now)
    expect(other.get('w')?.content.exercises[0].sets).toHaveLength(0)
    save(1)
    let told = 0
    other.subscribe(() => { told += 1 })
    other.update('w', (doc) => addSet(doc, 'e', 1, set(9), 'duplicate'))
    expect([told, other.get('w')?.content.exercises[0].sets.map((item) => item.id)]).toEqual([1, ['s1']])
    other.update('w', (doc) => addSet(doc, 'e', 1, set(9), 'duplicate'))
    expect(told).toBe(1)
    store.remove('w')
    other.update('w', (doc) => addSet(doc, 'e', 2, set(9), 'late'))
    expect([told, other.get('w')]).toEqual([2, null])
  })

  it('says when the browser does not store an entry, and keeps it in the page', () => {
    const { storage, store, save } = setup()
    storage.full = true
    save(1)
    expect([store.isStored('w'), store.get('w')?.content.exercises[0].sets.length]).toEqual([false, 1])
    expect(new WorkoutStore(() => storage).get('w')?.content.exercises[0].sets.length).toBe(0)
    storage.full = false
    save(2)
    expect(store.isStored('w')).toBe(true)
  })

  it('returns the same list while nothing changed and ignores unreadable entries', () => {
    const { storage, store, save } = setup()
    storage.items.set('ast.workout.v1.broken', '{')
    storage.items.set('other', '1')
    const list = store.all()
    expect(list.map((doc) => doc.id)).toEqual(['w'])
    expect(store.all()).toBe(list)
    save(1)
    expect(store.all()).not.toBe(list)
    expect(contentKey(store.all()[0].content)).toContain('s1')
    expect(storage.items.has('ast.workout.v1.broken')).toBe(true)
  })
})
