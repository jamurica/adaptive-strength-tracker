import { describe, expect, it } from 'vitest'
import type { GroupTarget, PlannedExercise, Workout, WorkoutProposal } from '../src/types'
import { differentFields, exerciseLines, loadingLine, previousLine, setLine, statusLine as statusLineAt } from '../src/train-format'
import { addSet, contentKey, isUnsent, loggedExercise, newDeviceWorkout, planOf, suggestSet } from '../src/workout-log'
import type { DeviceWorkout, LoggedSet } from '../src/workout-log'
import type { SendState } from '../src/workout-sync'
import { emptyWorkout, fromProposal, fromServer, fromWorkout, isAccepted } from '../src/workout-start'
import type { StartContext } from '../src/workout-start'
import { matchingEntries } from '../src/workout-store'
import type { CatalogEntry } from '../src/workout-store'

const instant = (time: string) => new Date(`2026-12-24T${time}:00`).toISOString()
const statusLine = (doc: DeviceWorkout, state: SendState, stored: boolean, online: boolean) => (
  statusLineAt(doc, state, stored, online, new Date(instant('20:00')))
)
const set = (changes: Partial<LoggedSet> = {}): LoggedSet => ({
  id: 's', set_type: 'working', status: 'completed', weight_kg: 82.5, repetitions: 7, rir: null, muscular_failure: null,
  notes: null, ...changes,
})
const exercise = (id: string, name: string) => ({
  exercise_id: id, exercise_name: name, original_name: name, equipment_id: null, equipment_name: null,
  loading_convention: 'total' as const, execution: 'bilateral' as const,
})
const device = (): DeviceWorkout => newDeviceWorkout('w', {
  title: 'Push day', performed_on: '2026-12-24', status: 'draft', notes: null, readiness: null,
  exercises: [loggedExercise(exercise('bench', 'Bench Press'), 'e')],
}, {}, instant('18:30'))
const recorded = () => addSet(device(), 'e', 1, set(), 's1')
const synced = (doc: DeviceWorkout): DeviceWorkout => ({
  ...doc, revision: 1, synced: contentKey(doc.content), synced_at: instant('18:31'),
})

describe('one line for a set', () => {
  it('leaves out a RIR that was not recorded, and does not turn it into zero', () => {
    expect(setLine(set(), 'total')).toBe('82.5 kg × 7')
    expect(setLine(set({ rir: 0 }), 'total')).toBe('82.5 kg × 7 · RIR 0')
    expect(setLine(set({ rir: 1.5 }), 'total')).toBe('82.5 kg × 7 · RIR 1.5')
  })

  it('names other kinds, a failed set and an unknown load', () => {
    expect(setLine(set({ set_type: 'warm_up' }), 'total')).toMatch(/^82\.5 kg × 7 · Warm/)
    expect(setLine(set({ status: 'failed' }), 'total')).toContain('Failed')
    expect(setLine(set({ weight_kg: null }), 'total')).not.toContain('null')
  })

  it('groups the last workout by load and leaves out warm-ups and failed attempts', () => {
    const sets = [
      set({ set_type: 'warm_up', weight_kg: 40 }), set({ weight_kg: 80, repetitions: 8 }), set({ weight_kg: 80, repetitions: 7 }),
      set({ weight_kg: 75, repetitions: 9 }), set({ set_type: 'failed_attempt', weight_kg: 90, repetitions: 1 }),
    ]
    const line = previousLine({ performed_on: '2026-12-20', sets }, 'total')
    expect(line).toContain('80 kg × 8, 7 · 75 kg × 9')
    expect(line).not.toMatch(/40|90/)
    expect(previousLine({ performed_on: '2026-12-20', sets: sets.slice(0, 1) }, 'total')).toBeNull()
    expect(previousLine(null, 'total')).toBeNull()
  })

  it('lists everything recorded for an exercise', () => {
    const entry = { ...device().content.exercises[0], sets: [set({ notes: 'Paused' })], discomfort: 2, notes: 'Slow' }
    expect(exerciseLines(entry)).toEqual(['82.5 kg × 7 · Paused', 'Discomfort 2/5', 'Slow'])
    expect(exerciseLines(device().content.exercises[0])).toEqual(['No sets'])
    expect(exerciseLines({ ...entry, sets: [set({ muscular_failure: true }), set({ muscular_failure: false })] }).slice(0, 2))
      .toEqual(['82.5 kg × 7 · Muscular failure', '82.5 kg × 7 · No muscular failure'])
  })

  it('says how an exercise is loaded only when two versions differ in it', () => {
    const [entry] = device().content.exercises
    expect(loadingLine(entry, entry)).toBeNull()
    expect(loadingLine(entry, null)).toBeNull()
    expect(loadingLine({ ...entry, execution: 'unilateral' }, entry)).toMatch(/ · Unilateral$/)
  })
})

describe('where the workout is saved', () => {
  it('says "server" only for what the server confirmed', () => {
    expect(statusLine(device(), 'idle', true, true)).toBe('Nothing recorded yet.')
    const unsent = recorded()
    expect(statusLine(unsent, 'idle', true, true)).toBe('Saved on this device, 18:30. Sending to the server…')
    expect(statusLine(unsent, 'waiting', true, false)).toContain('No connection')
    expect(statusLine(unsent, 'waiting', true, true)).toContain('does not answer')
    expect(statusLine(unsent, { refused: 'Unknown exercise.' }, true, true)).toMatch(/this device only.*Unknown exercise\./)
    expect(statusLine(synced(unsent), 'idle', true, true)).toBe('Saved on the server, 18:31')
    // One more set after the answer: the device is ahead again.
    const ahead = addSet(synced(unsent), 'e', 2, set(), 's2')
    for (const state of ['idle', 'sending', 'waiting', { refused: 'No.' }] as const) {
      expect(statusLine(ahead, state, true, true)).toMatch(/^Saved on this device/)
    }
  })

  it('adds the date when the entry is not of today', () => {
    const later = new Date(new Date(instant('20:00')).getTime() + 24 * 60 * 60 * 1000)
    expect(statusLineAt(synced(recorded()), 'idle', true, true, later)).toBe('Saved on the server, Dec 24, 2026, 18:31')
  })

  it('names another training log instead of the server', () => {
    for (const doc of [recorded(), synced(recorded())]) {
      expect(statusLine(doc, 'elsewhere', true, true)).toMatch(/^Saved on this device, 18:30\. It belongs to another training log/)
    }
  })

  it('warns when the browser keeps nothing, and asks about two versions', () => {
    expect(statusLine(recorded(), 'waiting', false, false)).toMatch(/^Not saved yet/)
    expect(statusLine(synced(recorded()), 'idle', false, true)).toContain('does not keep a copy')
    expect(statusLine({ ...recorded(), conflict: { server: null } }, 'idle', true, true)).toContain('another version')
  })
})

describe('starting a workout', () => {
  const target = {
    group: { exercise_id: 'bench', equipment_id: null, loading_convention: 'total', execution: 'bilateral' },
    last_session: { performed_on: '2026-12-20', sets: [set({ weight_kg: 80 }), set({ weight_kg: 80, status: 'planned' })] },
  } as unknown as GroupTarget
  const context: StartContext = {
    groups: [target], equipment: [], log: 'log',
    catalog: [{ id: 'bench', canonical_name: 'Bench Press', aliases: [], equipment_type: 'barbell' } as unknown as CatalogEntry],
  }
  const options = () => {
    let count = 0
    return { now: new Date('2026-12-24T18:00:00'), newId: () => `new-${(count += 1)}` }
  }
  const item = {
    group: { ...target.group, exercise_name: 'Bench Press', equipment_name: null, load_basis: 'recorded' },
    sets: 3, rep_low: 6, rep_high: 8, target_reps: 7, target_rir: 2, load_kg: 82.5, needs_own_load: false, warm_ups: [],
    substitutes: [],
  } as unknown as PlannedExercise
  const proposal = {
    id: 'p', status: 'accepted', outcome: null, gym: { id: 'g', name: 'Home' }, items: [item],
  } as unknown as WorkoutProposal

  it('makes a plan of an accepted proposal and records no set', () => {
    const doc = fromProposal(proposal, context, options())
    const entry = doc.content.exercises[0]
    expect([doc.content.title, doc.content.performed_on, doc.content.status]).toEqual(['Home', '2026-12-24', 'draft'])
    expect([entry.exercise_id, entry.sets, doc.revision, isUnsent(doc)]).toEqual(['bench', [], null, false])
    const plan = planOf(doc, entry.id)
    expect([plan.target?.load_kg, plan.previous?.sets.length]).toEqual([82.5, 1])
    expect(suggestSet(entry, plan)).toMatchObject({ weight: '82.5', repetitions: '7', rir: null })
    // A module of an own plan names the workout.
    const module = { module: 'B', module_name: 'Leg day' } as WorkoutProposal['plan']
    expect(fromProposal({ ...proposal, plan: module }, context, options()).content.title).toBe('B Leg day')
  })

  it('offers only a saved, accepted proposal without a workout', () => {
    expect(isAccepted(proposal)).toBe(true)
    expect(isAccepted({ ...proposal, status: 'modified' })).toBe(true)
    expect(isAccepted({ ...proposal, status: 'proposed' } as WorkoutProposal)).toBe(false)
    expect(isAccepted({ ...proposal, id: null })).toBe(false)
    expect(isAccepted({ ...proposal, outcome: {} } as WorkoutProposal)).toBe(false)
  })

  it('takes exercises and loads of the last workout, but no RIR, discomfort or note', () => {
    const workout = {
      ...device().content, id: 'old', revision: 4, status: 'completed', notes: 'Tired', readiness: { sleep: 2 },
      exercises: [
        { ...device().content.exercises[0], notes: 'Slow', discomfort: 3, sets: [set({ rir: 1, notes: 'Hard' }), set({ status: 'planned' })] },
        { ...device().content.exercises[0], id: 'untrained', sets: [] },
      ],
    } as unknown as Workout
    const doc = fromWorkout(workout, context, options())
    expect(doc.id).not.toBe('old')
    expect([doc.content.notes, doc.content.readiness, doc.content.exercises.length]).toEqual([null, null, 1])
    const entry = doc.content.exercises[0]
    expect([entry.id === 'e', entry.notes, entry.discomfort, entry.sets]).toEqual([false, null, null, []])
    expect(planOf(doc, entry.id).previous?.sets).toEqual([{ set_type: 'working', weight_kg: 82.5, repetitions: 7 }])
    expect(suggestSet(entry, planOf(doc, entry.id)).rir).toBeNull()
  })

  it('continues a draft of the server where sets are missing, with nothing to send', () => {
    const draft = {
      ...device().content, id: 'w', revision: 3,
      exercises: [
        { ...device().content.exercises[0], sets: [set({ id: 'a' })] },
        { ...loggedExercise(exercise('row', 'Row'), 'e2'), sets: [] },
      ],
    } as unknown as Workout
    const doc = fromServer(draft, context, options())
    expect([doc.id, doc.revision, doc.current, isUnsent(doc), doc.log, doc.auto_day]).toEqual(['w', 3, 'e2', false, 'log', false])
  })

  it('starts empty', () => {
    const doc = emptyWorkout(options())
    expect([doc.content.exercises, doc.revision, isUnsent(doc)]).toEqual([[], null, false])
  })
})

describe('two versions', () => {
  it('lists only the fields that differ', () => {
    const doc = recorded()
    const server = { ...doc.content, id: 'w', revision: 2, title: 'Pull day', notes: 'Edited' } as unknown as Workout
    expect(differentFields(doc.content, server)).toEqual([
      { name: 'Name', device: 'Push day', server: 'Pull day' }, { name: 'Notes', device: 'none', server: 'Edited' },
    ])
  })
})

describe('the catalog without a connection', () => {
  it('finds an exercise by words of its names, in any order', () => {
    const entry = (id: string, canonical_name: string, ...aliases: string[]) => (
      { id, canonical_name, aliases: aliases.map((name) => ({ name })) } as unknown as CatalogEntry
    )
    const entries = [entry('a', 'Barbell Bench Press', 'Flat bench'), entry('b', 'Dumbbell Bench Press'), entry('c', 'Cable Row')]
    const found = (query: string, limit?: number) => matchingEntries(entries, query, limit).map((item) => item.id)
    expect(found('PRESS bar')).toEqual(['a'])
    expect(found('flat')).toEqual(['a'])
    expect(found('bench')).toEqual(['a', 'b'])
    expect(found('bench', 1)).toEqual(['a'])
    expect(found('squat')).toEqual([])
  })

  it('puts an exercise that the catalog got later after the others', () => {
    const entries = [
      { id: 'new', canonical_name: 'Cable Lateral Raise', aliases: [], added_later: true }, { id: 'old', canonical_name: 'Dumbbell Lateral Raise', aliases: [] },
    ] as unknown as CatalogEntry[]
    expect(matchingEntries(entries, 'lateral raise').map((item) => item.id)).toEqual(['old', 'new'])
    expect(matchingEntries(entries, 'lateral raise', 1).map((item) => item.id)).toEqual(['old'])
  })

  it('finds a Polish name with or without its letters', () => {
    const entries = [
      { id: 'a', canonical_name: 'Leg Press', aliases: [{ name: 'Wypychanie nóg na suwnicy' }] },
      { id: 'b', canonical_name: 'Standing Calf Raise', aliases: [{ name: 'Wspięcia na łydki' }] },
    ] as unknown as CatalogEntry[]
    const found = (query: string) => matchingEntries(entries, query).map((item) => item.id)
    expect([found('nog'), found('NÓG'), found('lydki'), found('Łydki wsp')]).toEqual([['a'], ['a'], ['b'], ['b']])
  })
})
