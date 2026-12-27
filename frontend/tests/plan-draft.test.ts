import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { planLabels, planMuscleWords } from '../src/messages'
import {
  carriedPlace, draftOf, draftOfText, draftProblem, moved, nameKey, nameOptions, newLine, newPlan, oneRound, planInput, readReps,
  sameDraft, shownReps, withModule, withOption, withText, withoutModule,
} from '../src/plan-draft'
import type { LibraryEntry, LineDraft, PlanDraft } from '../src/plan-draft'
import type { OwnPlan, PlanTextRead } from '../src/types'

const entry = (id: string, name: string, aliases: string[] = [], status: LibraryEntry['status'] = 'active'): LibraryEntry =>
  ({ id, canonical_name: name, aliases: aliases.map((alias) => ({ name: alias })), status })
const library = [
  entry('squat', 'Barbell Back Squat', ['Squat']), entry('bench', 'Barbell Bench Press', ['Bench press']), entry('leg', 'Leg Press'),
  entry('fly', 'Machine Chest Fly'), entry('own', 'Wyciskanie wąsko', [], 'pending'),
]
const line = (values: Partial<LineDraft>): LineDraft => ({ ...newLine(), ...values })
const bench = { text: 'Barbell Bench Press', exercise_id: 'bench' }

const item = { exercise_id: null, exercise_name: null, muscle: null, sets: null, rep_min: null, rep_max: null, target_load_kg: null, target_by: null, start_load_kg: null, loading_convention: null }
const plan: OwnPlan = {
  id: 'plan', name: 'Synthetic', active: true, activated_at: null, created_at: '', revision: 2, revised_at: '', order: ['A', 'B'],
  modules: [
    {
      label: 'A', name: 'Bench day', items: [
        { ...item, exercise_id: 'bench', exercise_name: 'Barbell Bench Press', sets: 4, rep_min: 5, rep_max: 8, target_load_kg: 102.5, loading_convention: 'total' },
        { ...item, muscle: 'shoulders', sets: 3 },
      ],
    },
    { label: 'B', name: null, items: [{ ...item, exercise_id: 'squat', exercise_name: 'Barbell Back Squat' }] },
  ],
}

describe('the form of a plan', () => {
  it('saves a plan that was only opened as it was', () => {
    const draft = draftOf(plan)
    expect(sameDraft(draft, draftOf(plan))).toBe(true)
    const { next_place, hidden_hints, ...input } = planInput(draft, null)
    expect(next_place).toBeNull()
    expect(hidden_hints).toEqual([])
    expect(input).toEqual({
      name: plan.name, order: plan.order,
      modules: plan.modules.map((module) => ({ ...module, items: module.items.map((entry) => { const { exercise_name, ...rest } = entry; return exercise_name === undefined ? entry : rest }) })),
    })
  })

  it('leaves empty lines out and gives a plan without a name one', () => {
    const draft: PlanDraft = { ...newPlan(), modules: [{ key: 'a', label: 'A', name: ' ', lines: [line(bench), newLine()] }] }
    expect(planInput(draft, 1)).toMatchObject({ name: 'My plan', next_place: 1, modules: [{ label: 'A', name: null, items: [{ exercise_id: 'bench', sets: null }] }] })
  })

  it('reads one number as a range, and always shows it', () => {
    expect([readReps('5-8'), readReps(' 8 – 12 '), readReps('8 12'), readReps('10'), readReps('2')]).toEqual([[5, 8], [8, 12], [8, 12], [8, 10], [1, 2]])
    expect(['1', '8-8', '12-8', '0-5', '15-25', '80x8', 'ten', ''].map(readReps)).toEqual(Array(8).fill(null))
    expect([shownReps('10'), shownReps('8–12'), shownReps('80x8')]).toEqual(['8-10', '8-12', '80x8'])
  })

  it('names the first thing that is missing', () => {
    const withLines = (...lines: LineDraft[]): PlanDraft => ({ name: '', order: ['A'], modules: [{ key: 'a', label: 'A', name: '', lines }] })
    expect(draftProblem(newPlan())).toEqual({ code: 'empty', module: 'A' })
    const open = line({ text: 'bnch' })
    expect(draftProblem(withLines(line(bench), open))).toEqual({ code: 'unpicked', module: 'A', line: open.key, text: 'bnch' })
    const reps = line({ ...bench, reps: '80x8' })
    expect(draftProblem(withLines(reps))).toEqual({ code: 'reps', module: 'A', line: reps.key, text: '80x8' })
    const twice = line(bench)
    expect(draftProblem(withLines(line(bench), twice))).toMatchObject({ code: 'repeated', line: twice.key })
    expect(draftProblem({ ...withLines(line(bench)), order: [] })).toEqual({ code: 'order' })
    expect(draftProblem(withLines(line(bench), newLine()))).toBeNull()
  })

  it('is filled in from text, also with a name that is still open', () => {
    const read: PlanTextRead = {
      name: null, order: ['A'], issues: [], ready: false,
      modules: [{ line: 1, label: 'A', name: null, items: [
        { ...item, line: 2, written: 'bnch 3x10', name: 'bnch', match: 'uncertain', candidates: [], sets: 3, rep_min: 8, rep_max: 10 },
        { ...item, line: 3, written: 'barki', name: 'barki', match: 'muscle', candidates: [], muscle: 'shoulders' },
      ] }],
    }
    const draft = draftOfText(read, 'Kept name')
    expect(draft).toMatchObject({ name: 'Kept name', modules: [{ lines: [{ text: 'bnch', exercise_id: null, reps: '8-10' }, { text: 'Any exercise for shoulders', muscle: 'shoulders' }] }] })
    expect(draftProblem(draft)).toMatchObject({ code: 'unpicked', text: 'bnch' })
  })
})

describe('the order', () => {
  it('follows the modules', () => {
    const three = withModule(withModule(newPlan()))
    expect([three.order, three.modules.map((module) => module.label)]).toEqual([['A', 'B', 'C'], ['A', 'B', 'C']])
    expect(withoutModule({ ...three, order: ['A', 'B', 'A', 'C'] }, 'A').order).toEqual(['B', 'C'])
    // A letter that is free again is used first.
    expect(withModule(withoutModule(three, 'B')).modules.map((module) => module.label)).toEqual(['A', 'C', 'B'])
    expect([moved(['a', 'b', 'c'], 0, 1), moved(['a', 'b'], 1, 2)]).toEqual([['b', 'a', 'c'], ['a', 'b']])
  })

  it('is one round', () => {
    expect([oneRound(['A', 'B', 'A', 'B']), oneRound(['A', 'B', 'A', 'C']), oneRound(['A', 'A']), oneRound([])]).toEqual([['A', 'B'], ['A', 'B', 'A', 'C'], ['A'], []])
  })

  // The cases of test_own_plan_order.py: the server works the place out by the same rule.
  it.each([
    [['A', 'B', 'C'], 1, ['A', 'B'], 1],
    [['A', 'B', 'C'], 2, ['A', 'B'], 0],
    [['A', 'B', 'C'], 2, ['C', 'A', 'B'], 0],
    [['A', 'B', 'A', 'C'], 2, ['A', 'B', 'A', 'C'], 2],
    [['A', 'B', 'A', 'C'], 2, ['A', 'B', 'C'], 0],
    [['A', 'B'], 0, ['C', 'D'], 0],
  ])('goes on from %j at %i in %j', (old, place, order, expected) => {
    expect(carriedPlace(old, place, order)).toBe(expected)
  })
})

describe('the name field', () => {
  const names = (text: string) => nameOptions(text, library).map((option) => option.name)

  it('finds exercises by any words, the exact name first', () => {
    expect(names('bench')).toEqual(['Barbell Bench Press'])
    expect(names('press bar')).toEqual(['Barbell Bench Press'])
    expect(names('squat')).toEqual(['Barbell Back Squat'])
    expect(names('wasko')).toEqual(['Wyciskanie wąsko'])
    expect(names(' ')).toEqual([])
  })

  it('puts the exercises of the own workouts first, and those that the catalog got later last', () => {
    const presses = [
      { ...entry('a', 'Bench Dip'), added_later: true }, entry('b', 'Bench Pull'), { ...entry('c', 'Bench Row'), logged: true },
      entry('d', 'Flat Bench Press'), { ...entry('e', 'Wide Bench Press'), logged: true, added_later: true },
    ]
    const found = (text: string) => nameOptions(text, presses).map((option) => option.name)
    expect(found('bench')).toEqual(['Bench Row', 'Wide Bench Press', 'Bench Pull', 'Flat Bench Press', 'Bench Dip'])
    expect(found('bench dip')).toEqual(['Bench Dip'])
  })

  it('offers a muscle first only for its whole word, in English and Polish', () => {
    expect(names('back')[0]).toBe('Any exercise for back')
    expect(names('PLECY')).toEqual(['Any exercise for back'])
    expect(names('lydki')).toEqual(['Any exercise for calves'])
    expect(names('leg')).toEqual(['Leg Press', 'Any exercise for legs'])
    expect(names('legs')).toEqual(['Any exercise for legs'])
    expect(names('leg p')).toEqual(['Leg Press'])
  })

  it('keeps the date of a target, and drops it with the target', () => {
    const dated: PlanDraft = { name: 'P', order: ['A'], modules: [{ key: 'a', label: 'A', name: '', lines: [line({ ...bench, target: '100', by: '2027-03-31' })] }] }
    const input = (draft: PlanDraft) => planInput(draft, null).modules[0].items[0]
    const changed = (values: Partial<LineDraft>): PlanDraft => ({ ...dated, modules: [{ ...dated.modules[0], lines: [{ ...dated.modules[0].lines[0], ...values }] }] })
    expect(input(dated)).toMatchObject({ target_load_kg: 100, target_by: '2027-03-31' })
    expect(input(changed({ target: '', start: '60' }))).toMatchObject({ target_load_kg: null, target_by: null, start_load_kg: 60 })
    expect(input(changed({ by: '' }))).toMatchObject({ target_load_kg: 100, target_by: null })
    expect([sameDraft(dated, changed({ by: '' })), sameDraft(changed({ target: '' }), changed({ target: '', by: '' }))]).toEqual([false, true])
    const saved: OwnPlan = { ...plan, modules: [{ label: 'A', name: null, items: [{ ...plan.modules[0].items[0], target_by: '2027-03-31' }] }] }
    expect(draftOf(saved).modules[0].lines[0]).toMatchObject({ target: '102.5', by: '2027-03-31' })
  })

  it('drops what belonged to the former name', () => {
    const loaded = line({ ...bench, target: '100', by: '2027-03-31', start: '60', convention: 'total' })
    expect(withText(loaded, 'Barbell')).toMatchObject({ exercise_id: null, convention: null, target: '100' })
    expect(withOption(loaded, { kind: 'muscle', muscle: 'chest', name: 'x' })).toMatchObject({ exercise_id: null, muscle: 'chest', target: '', by: '', start: '' })
    expect(withOption(loaded, { kind: 'exercise', id: 'fly', name: 'Machine Chest Fly', pending: false })).toMatchObject({ exercise_id: 'fly', target: '100', convention: null })
  })

  it('knows the same words as the text of a plan', () => {
    const guide = readFileSync(new URL('../../docs/PLAN_TEXT.md', import.meta.url), 'utf8').split('## Muscles')[1]
    const rows = [...guide.matchAll(/^\| ([A-Z][a-z ]+) \| ([^|`]+) \|\r?$/gm)].filter(([, name]) => name !== 'Muscle')
    expect(Object.fromEntries(rows.map(([, name, words]) => [name.toLowerCase(), words.split(', ')])))
      .toEqual(Object.fromEntries(Object.entries(planMuscleWords).map(([muscle, words]) => [planLabels.muscle[muscle as keyof typeof planMuscleWords], words])))
    expect(nameKey('Tył  uda!')).toBe('tyl uda')
  })
})
