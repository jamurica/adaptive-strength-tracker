import { describe, expect, it } from 'vitest'
import { loadSteps, nextLoad } from '../src/load-steps'
import type { LoadSteps } from '../src/load-steps'
import type { Equipment, PlanSubstitute, PlannedExercise, SetType, Workout } from '../src/types'
import {
  addExercise, addSet, attemptedSets, canFinish, chooseEquipment, compareVersions, contentKey, contentOf, correctSet, differentOrder, digest,
  emptyPlan,
  exerciseFromGroup, finishWorkout, isUnsent, leftOut, loggedExercise, newDeviceWorkout, parseLoad, plannedCount, readEntry, removeExercise,
  removeSet, showExercise, shownEntry, suggestSet, takeDevice, takeServer, takeSubstitute,
} from '../src/workout-log'
import type { DeviceWorkout, ExercisePlan, LoggedSet } from '../src/workout-log'

const noted = '2026-12-24T10:00:00.000Z'
const steps: LoadSteps = { type: 'barbell', increment: null, loads: [] }
const planned = (id: string, name: string, load: number | null = 82.5): PlannedExercise => ({
  group: {
    exercise_id: id, exercise_name: name, equipment_id: null, equipment_name: null,
    loading_convention: 'total', execution: 'bilateral', load_basis: 'recorded',
  },
  sets: 3, rep_low: 6, rep_high: 8, target_reps: 7, target_rir: 2, load_kg: load, needs_own_load: load === null,
  warm_ups: [{ load_kg: 40, repetitions: 5 }, { load_kg: 57.5, repetitions: 3 }],
})
const substitute: PlanSubstitute = { ...planned('press', 'Dumbbell Bench Press', 30), other_equipment: true }
const targetPlan: ExercisePlan = { target: planned('bench', 'Bench Press'), previous: null, substitutes: [substitute], steps }
const lastPlan: ExercisePlan = {
  ...emptyPlan,
  previous: {
    performed_on: '2026-12-20',
    sets: [
      { set_type: 'warm_up', weight_kg: 40, repetitions: 5 }, { set_type: 'working', weight_kg: 80, repetitions: 8 },
      { set_type: 'working', weight_kg: 80, repetitions: 7 }, { set_type: 'working', weight_kg: 75, repetitions: 9 },
    ],
  },
}
const exercise = (id: string, name: string) => loggedExercise({
  exercise_id: id, exercise_name: name, original_name: name, equipment_id: null, equipment_name: null,
  loading_convention: 'total', execution: 'bilateral',
}, `entry-${id}`)
const values = (weight: number | null, repetitions: number, type: SetType = 'working'): Omit<LoggedSet, 'id'> => ({
  set_type: type, status: type === 'failed_attempt' ? 'failed' : 'completed', weight_kg: weight, repetitions, rir: null,
  muscular_failure: null, notes: null,
})
const start = (plan: ExercisePlan = targetPlan): DeviceWorkout => newDeviceWorkout('w', {
  title: 'Push day', performed_on: '2026-12-24', status: 'draft', notes: null, readiness: null,
  exercises: [exercise('bench', 'Bench Press'), exercise('row', 'Row')],
}, { 'entry-bench': plan }, noted)
const bench = (doc: DeviceWorkout) => doc.content.exercises[0]
const next = (doc: DeviceWorkout, type?: SetType) => {
  const { weight, repetitions, rir, set_type } = suggestSet(bench(doc), doc.plans['entry-bench'], type)
  return [weight, repetitions, rir, set_type]
}
const serverOf = (doc: DeviceWorkout, revision: number): Workout => ({
  ...doc.content, id: doc.id, revision, created_at: noted, updated_at: noted,
}) as Workout

describe('the values filled in for the next set', () => {
  it('follow the target, and RIR always starts empty', () => {
    let doc = start()
    expect(next(doc)).toEqual(['82.5', '7', null, 'working'])
    doc = addSet(doc, 'entry-bench', 1, { ...values(82.5, 6), rir: 1 })
    expect(next(doc)).toEqual(['82.5', '7', null, 'working'])
  })

  it('keep a load changed in the previous set', () => {
    const doc = addSet(start(), 'entry-bench', 1, values(85, 5))
    expect(next(doc)).toEqual(['85', '7', null, 'working'])
  })

  it('follow the last workout set by set, without its warm-ups', () => {
    let doc = start(lastPlan)
    expect(next(doc)).toEqual(['80', '8', null, 'working'])
    doc = addSet(doc, 'entry-bench', 1, values(80, 8))
    doc = addSet(doc, 'entry-bench', 2, values(80, 7))
    expect(next(doc)).toEqual(['75', '9', null, 'working'])
    doc = addSet(doc, 'entry-bench', 3, values(75, 9))
    expect(next(doc)).toEqual(['75', '9', null, 'working'])
    expect(plannedCount(bench(doc), lastPlan)).toBe(3)
  })

  it('give the warm-ups of the target one by one', () => {
    let doc = start()
    expect(next(doc, 'warm_up')).toEqual(['40', '5', null, 'warm_up'])
    doc = addSet(doc, 'entry-bench', 1, values(40, 5, 'warm_up'))
    expect(next(doc, 'warm_up')).toEqual(['57.5', '3', null, 'warm_up'])
    expect(next(doc)).toEqual(['82.5', '7', null, 'working'])
  })

  it('are empty without a plan, then repeat the previous set', () => {
    let doc = start(emptyPlan)
    expect(next(doc)).toEqual(['', '', null, 'working'])
    doc = addSet(doc, 'entry-bench', 1, values(60, 10))
    expect(next(doc)).toEqual(['60', '10', null, 'working'])
  })

  it('never invent a load that the target leaves to the person', () => {
    const doc = start({ ...targetPlan, target: planned('bench', 'Bench Press', null) })
    expect(next(doc)).toEqual(['', '7', null, 'working'])
    expect(next(addSet(doc, 'entry-bench', 1, values(70, 7)))).toEqual(['70', '7', null, 'working'])
  })

  it('come from typed values while they belong to the exercise on the screen', () => {
    const doc = { ...start(), entry: { entry_id: 'entry-bench', set_id: null, set_type: 'working' as const, weight: '90', repetitions: '3', rir: 0 } }
    expect(shownEntry(doc, bench(doc)).weight).toBe('90')
    expect(shownEntry(doc, doc.content.exercises[1]).weight).toBe('')
    expect(shownEntry({ ...doc, entry: { ...doc.entry, set_id: 'gone' } }, bench(doc)).weight).toBe('82.5')
  })
})

describe('saving sets', () => {
  it('adds a set only when the number on the button is the next one', () => {
    const once = addSet(start(), 'entry-bench', 1, values(82.5, 7), 'a')
    expect(addSet(once, 'entry-bench', 1, values(82.5, 7), 'b')).toBe(once)
    expect(bench(once).sets.map((set) => set.id)).toEqual(['a'])
  })

  it('completes planned sets in their place and puts a warm-up before them', () => {
    const doc = start(emptyPlan)
    bench(doc).sets = [1, 2].map((id) => ({ ...values(60, 8), id: `p${id}`, status: 'planned' as const, rir: 2, notes: 'Slow' }))
    expect(next(doc)).toEqual(['60', '8', null, 'working'])
    let done = addSet(doc, 'entry-bench', 1, values(40, 5, 'warm_up'), 'w1')
    done = addSet(done, 'entry-bench', 2, values(62.5, 8), 'unused')
    expect(bench(done).sets.map((set) => [set.id, set.status, set.weight_kg, set.rir])).toEqual([
      ['w1', 'completed', 40, null], ['p1', 'completed', 62.5, null], ['p2', 'planned', 60, 2],
    ])
    expect(bench(done).sets[1].notes).toBe('Slow')
    expect(attemptedSets(bench(done))).toHaveLength(2)
  })

  it('corrects and removes one set and keeps the others', () => {
    let doc = addSet(start(), 'entry-bench', 1, values(80, 8), 'a')
    doc = addSet(doc, 'entry-bench', 2, values(80, 7), 'b')
    doc = correctSet(doc, 'entry-bench', 'a', { ...values(82.5, 8), rir: 2 })
    expect(bench(doc).sets.map((set) => [set.id, set.weight_kg, set.rir])).toEqual([['a', 82.5, 2], ['b', 80, null]])
    expect(bench(removeSet(doc, 'entry-bench', 'a')).sets.map((set) => set.id)).toEqual(['b'])
  })
})

describe('typed values', () => {
  const typed = (weight: string, repetitions: string, set_type: SetType = 'working') => (
    { entry_id: 'e', set_id: null, set_type, weight, repetitions, rir: null }
  )

  it('accept a decimal comma and refuse anything else', () => {
    expect(['82,5', ' 60 ', '0', '', '-5', '1e3', '8.5.', 'NaN'].map(parseLoad))
      .toEqual([82.5, 60, 0, null, undefined, undefined, undefined, undefined])
  })

  it('become a set, or name the wrong field', () => {
    expect(readEntry(typed('82,5', '7'), 'total')).toEqual({ set: values(82.5, 7) })
    expect(readEntry(typed('', '7'), 'total')).toEqual({ problem: 'load' })
    expect(readEntry(typed('', '7'), 'unknown')).toEqual({ set: values(null, 7) })
    expect(readEntry(typed('20', '7'), 'bodyweight')).toEqual({ set: values(null, 7) })
    for (const text of ['0', '', '7.5', '-1']) expect(readEntry(typed('80', text), 'total')).toEqual({ problem: 'repetitions' })
    expect(readEntry(typed('100', '', 'failed_attempt'), 'total')).toEqual({ set: values(100, 0, 'failed_attempt') })
  })

  it('keep what the screen does not show when a set is corrected', () => {
    const before: LoggedSet = { ...values(80, 7), id: 'a', status: 'failed', muscular_failure: true, notes: 'Grip' }
    expect(readEntry(typed('80', '6'), 'total', before)).toEqual({
      set: { ...values(80, 6), status: 'failed', muscular_failure: true, notes: 'Grip' },
    })
    const failed: LoggedSet = { ...values(100, 0, 'failed_attempt'), id: 'b' }
    expect(readEntry(typed('100', '1'), 'total', failed)).toEqual({ set: values(100, 1) })
  })
})

describe('changes of the workout', () => {
  it('replaces an exercise without a set by its substitute, with the way back', () => {
    const doc = takeSubstitute(start(), 'entry-bench', 'press', { previous: null, steps }, 'new')
    expect(doc.content.exercises.map((entry) => entry.exercise_name)).toEqual(['Dumbbell Bench Press', 'Row'])
    expect([doc.current, doc.plans.new.target?.load_kg, doc.plans['entry-bench']]).toEqual(['new', 30, undefined])
    expect(doc.plans.new.substitutes.map((item) => item.group.exercise_id)).toEqual(['bench'])
  })

  it('keeps recorded sets and adds the substitute after them', () => {
    const doc = takeSubstitute(addSet(start(), 'entry-bench', 1, values(80, 8)), 'entry-bench', 'press', { previous: null, steps }, 'new')
    expect(doc.content.exercises.map((entry) => [entry.exercise_name, entry.sets.length]))
      .toEqual([['Bench Press', 1], ['Dumbbell Bench Press', 0], ['Row', 0]])
  })

  it('adds an exercise after the one on the screen and shows a neighbour after a removal', () => {
    const added = addExercise(start(), exerciseFromGroup(planned('curl', 'Curl')), emptyPlan, 'c')
    expect([added.content.exercises.map((entry) => entry.id), added.current]).toEqual([['entry-bench', 'c', 'entry-row'], 'c'])
    expect(removeExercise(added, 'c').current).toBe('entry-row')
    expect(removeExercise(showExercise(added, 'entry-row'), 'entry-row').current).toBe('c')
  })

  it('drops the target with a change of equipment, and the convention only without sets', () => {
    const machine = { id: 'm', name: 'Smith', loading_convention: 'per_side', execution: 'unknown' } as Equipment
    const changed = chooseEquipment(start(), 'entry-bench', machine, { previous: null, steps })
    expect([bench(changed).equipment_id, bench(changed).loading_convention, bench(changed).execution]).toEqual(['m', 'per_side', 'bilateral'])
    expect(changed.plans['entry-bench'].target).toBeNull()
    const logged = chooseEquipment(addSet(start(), 'entry-bench', 1, values(80, 8)), 'entry-bench', machine, { previous: null, steps })
    expect(bench(logged).loading_convention).toBe('total')
  })

  it('goes back to the usual loading of the exercise without a device or with an unknown one', () => {
    const extra = { previous: null, steps }
    const device = (loading_convention: string, execution: string) => ({ id: 'm', name: 'Machine', loading_convention, execution }) as Equipment
    const loading = (doc: DeviceWorkout) => [bench(doc).loading_convention, bench(doc).execution]
    let doc = chooseEquipment(start(), 'entry-bench', device('per_side', 'unilateral'), extra)
    expect(loading(doc)).toEqual(['per_side', 'unilateral'])
    doc = chooseEquipment(doc, 'entry-bench', device('unknown', 'unknown'), extra)
    expect(loading(doc)).toEqual(['total', 'bilateral'])
    doc = chooseEquipment(chooseEquipment(doc, 'entry-bench', device('per_side', 'unknown'), extra), 'entry-bench', null, extra)
    expect([...loading(doc), bench(doc).equipment_id]).toEqual(['total', 'bilateral', null])
  })

  it('finishes with the trained exercises only', () => {
    expect(canFinish(start())).toBe(false)
    expect(finishWorkout(start()).content.status).toBe('draft')
    const doc = addSet(start(), 'entry-bench', 1, values(80, 8))
    expect(leftOut(doc).map((entry) => entry.exercise_name)).toEqual(['Row'])
    const finished = finishWorkout(doc).content
    expect([finished.status, finished.exercises.map((entry) => entry.exercise_name)]).toEqual(['completed', ['Bench Press']])
  })
})

describe('two versions', () => {
  it('compare only what is recorded', () => {
    const doc = addSet(start(), 'entry-bench', 1, values(82.5, 7))
    const server = serverOf(doc, 3)
    server.title = ' Push day '
    server.readiness = { sleep_hours: null, energy: null, mood: null, soreness: null, discomfort: null }
    server.exercises = server.exercises.map((entry) => ({ ...entry, notes: '', exercise_name: 'Renamed' }))
    expect(contentKey(server)).toBe(contentKey(doc.content))
    expect(contentKey(contentOf(server))).toBe(contentKey(server))
  })

  it('are unsent from the first entry until the server has the same content', () => {
    const doc = start()
    expect(isUnsent(doc)).toBe(false)
    const logged = addSet(doc, 'entry-bench', 1, values(82.5, 7))
    expect(isUnsent(logged)).toBe(true)
    const sent = { ...logged, revision: 1, synced: contentKey(logged.content) }
    expect(isUnsent(sent)).toBe(false)
    expect(isUnsent(showExercise(sent, 'entry-row'))).toBe(false)
    expect(isUnsent(removeSet(sent, 'entry-bench', bench(sent).sets[0].id))).toBe(true)
  })

  it('have the same digest only for the same content', () => {
    const keys = Array.from({ length: 2000 }, (_, index) => contentKey(addSet(start(), 'entry-bench', 1, values(index / 2, 8), 'a').content))
    expect(new Set(keys.map(digest)).size).toBe(2000)
    expect(digest(keys[7])).toBe(digest(keys[7]))
  })

  it('are compared in the order of the exercises they share', () => {
    const { content } = start()
    const [first, second] = content.exercises
    expect(differentOrder(content, { ...content, exercises: [second, first] })).toBe(true)
    expect(differentOrder(content, { ...content, exercises: [second] })).toBe(false)
  })

  it('are shown side by side, and the chosen one continues', () => {
    const base = addSet(start(), 'entry-bench', 1, values(80, 8), 'a')
    const server = serverOf(correctSet(base, 'entry-bench', 'a', values(80, 9)), 4)
    const doc: DeviceWorkout = { ...addSet(base, 'entry-bench', 2, values(80, 7), 'b'), revision: 3, conflict: { server }, sent: ['x'] }
    expect(compareVersions(doc.content, contentOf(server)).map((row) => [row.name, row.different]))
      .toEqual([['Bench Press', true], ['Row', false]])

    const device = takeDevice(doc)
    expect([device.conflict, device.revision, device.sent, isUnsent(device), bench(device).sets.length]).toEqual([null, 4, [], true, 2])
    const taken = takeServer(doc, server, noted)!
    expect([taken.conflict, taken.revision, isUnsent(taken), bench(taken).sets[0].repetitions]).toEqual([null, 4, false, 9])
    expect(takeServer(doc, { ...server, status: 'completed' }, noted)).toBeNull()
    expect(takeServer(doc, null, noted)).toBeNull()
    expect(takeDevice({ ...doc, conflict: { server: null } }).revision).toBeNull()
  })
})

describe('one step of the load', () => {
  const step = (value: number | null, direction: 1 | -1, change: Partial<LoadSteps> = {}, convention = 'total' as const) => (
    nextLoad(value, direction, { ...steps, ...change }, convention)
  )

  it('is 2.5 kg by default and never goes below zero', () => {
    expect([step(82.5, 1), step(82.5, -1), step(1, -1), step(0, -1), step(null, 1), step(null, -1)]).toEqual([85, 80, 0, null, 2.5, null])
  })

  it('uses the list or the increment of the equipment', () => {
    expect([step(40, 1, { loads: [20, 40, 55] }), step(45, -1, { loads: [20, 40, 55] }), step(55, 1, { loads: [20, 40, 55] })]).toEqual([55, 40, null])
    expect(step(41, 1, { increment: 1.25 })).toBe(42.25)
  })

  it('uses the usual dumbbells and kettlebells, but not for added load', () => {
    expect([step(10, 1, { type: 'dumbbell' }), step(12, -1, { type: 'dumbbell' }), step(50, 1, { type: 'dumbbell' })]).toEqual([12, 10, 52])
    expect(step(16, 1, { type: 'kettlebell' })).toBe(20)
    expect(nextLoad(10, 1, { ...steps, type: 'dumbbell' }, 'added')).toBe(12.5)
  })

  it('takes the kind of equipment from the exercise when the device does not say it', () => {
    const device = { equipment_type: 'unknown', load_increment_kg: 5, available_loads_kg: [] } as unknown as Equipment
    expect(loadSteps(device, 'cable')).toEqual({ type: 'cable', increment: 5, loads: [] })
    expect(loadSteps(null, 'dumbbell')).toEqual({ type: 'dumbbell', increment: null, loads: [] })
  })
})
