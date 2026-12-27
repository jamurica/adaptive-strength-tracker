import { describe, expect, it } from 'vitest'
import { hintsInput, newLine, planInput } from '../src/plan-draft'
import type { LineDraft, PlanDraft } from '../src/plan-draft'
import { afterText, hintText, optionText, previewLines, sameKey, withHint } from '../src/plan-hints-format'
import type { HiddenHint, PlanHint, PlanHintOption } from '../src/types'

const line = (values: Partial<LineDraft>): LineDraft => ({ ...newLine(), ...values })
const draft: PlanDraft = {
  name: 'Synthetic', order: ['A', 'B'], modules: [
    { key: 'a', label: 'A', name: 'Bench day', lines: [
      // A blank line between two others: the server does not see it, so its numbers go past it.
      line({ text: 'Seated Cable Row', exercise_id: 'row', sets: '3', reps: '10' }), line({}),
      line({ text: 'Barbell Bench Press', exercise_id: 'bench', sets: '4', reps: '5-8', target: '100', by: '2027-03-31', start: '60', convention: 'total' }),
    ] },
    { key: 'b', label: 'B', name: '', lines: [line({ text: 'Barbell Romanian Deadlift', exercise_id: 'rdl' })] },
  ],
}

const option = (values: Partial<PlanHintOption>): PlanHintOption => ({
  kind: 'more_sets', module: 'B', line: 0, exercise_name: null, sets: 5, new_exercise_id: null, new_exercise_name: null,
  after: { sets: 5, share: 6.67 }, ...values,
})
const more = option({})
const added = option({ kind: 'new_line', module: 'A', line: null, sets: 3, after: { sets: 6, share: 6.83 } })
const hamstrings: PlanHint = {
  key: { muscle: 'hamstrings', module: null, exercise_id: null }, subject: '3+0', kind: 'few_sets', muscle: 'hamstrings', now: { sets: 3, share: 6.33 },
  sets_missing: 3, module: null, exercise_name: null, instead_name: null, workouts: [], options: [more, added],
}
const replace = option({ kind: 'replace', module: 'A', line: 1, sets: null, new_exercise_id: 'dumbbell', new_exercise_name: 'Flat Dumbbell Bench Press', after: null })
const swapped: PlanHint = {
  key: { muscle: null, module: 'A', exercise_id: 'bench' }, subject: 'named', kind: 'swapped', muscle: null, now: null, sets_missing: null, module: 'A',
  exercise_name: 'Barbell Bench Press', instead_name: 'Flat Dumbbell Bench Press', workouts: ['2026-12-20', '2026-12-16', '2026-12-13'], options: [replace],
}

describe('hints for a plan', () => {
  it('say what they saw', () => {
    expect(hintText(hamstrings)).toBe('Hamstrings: 3 weighted sets in a round, and the share is 6.3. About 3 more sets would reach it.')
    expect(hintText({ ...hamstrings, kind: 'left_out', muscle: 'calves' })).toBe('Calves: no set in a round, also not along the way. About 3 sets would reach the share.')
    expect(hintText(swapped)).toBe('Module A: in your last 3 workouts with Barbell Bench Press you did Flat Dumbbell Bench Press instead.')
    expect(afterText(hamstrings, more.after!)).toBe('Hamstrings: now 3 of 6.3 weighted sets, with the change 5 of 6.7.')
  })

  it('offer changes with the names of the form', () => {
    expect(optionText(draft, hamstrings, more)).toBe('B: Barbell Romanian Deadlift, usual → 5 sets')
    expect(optionText(draft, hamstrings, added)).toBe('A: add “Any exercise for hamstrings”, 3 sets')
    expect(optionText(draft, swapped, replace)).toBe('A: Flat Dumbbell Bench Press in place of Barbell Bench Press')
  })

  it('change only the line that they name, and only in a copy', () => {
    const before = JSON.stringify(draft)
    const sets = withHint(draft, hamstrings, more)!
    expect(planInput(sets.draft, null).modules[1].items).toEqual([expect.objectContaining({ exercise_id: 'rdl', sets: 5 })])
    expect(sets.draft.modules[0]).toBe(draft.modules[0])

    const longer = withHint(draft, hamstrings, added)!
    expect(planInput(longer.draft, null).modules[0].items).toMatchObject([{ exercise_id: 'row' }, { exercise_id: 'bench' }, { muscle: 'hamstrings', sets: 3 }])

    const other = planInput(withHint(draft, swapped, replace)!.draft, null).modules[0].items
    // The sets and the range stay. The loads were those of the former exercise.
    expect(other[1]).toEqual({
      exercise_id: 'dumbbell', muscle: null, sets: 4, rep_min: 5, rep_max: 8, target_load_kg: null, target_by: null, start_load_kg: null, loading_convention: null,
    })
    expect(JSON.stringify(draft)).toBe(before)
  })

  it('show the module before it is changed', () => {
    expect(previewLines(draft, swapped, replace).map(({ name, detail, change }) => [name, detail, change])).toEqual([
      ['Seated Cable Row', '3 sets · 8-10 reps', null],
      ['Flat Dumbbell Bench Press', '4 sets · 5-8 reps', 'was Barbell Bench Press'],
    ])
    expect(previewLines(draft, hamstrings, more).map(({ detail, change }) => [detail, change])).toEqual([['5 sets', 'was your usual sets']])
    expect(previewLines(draft, hamstrings, added).at(-1)).toMatchObject({ name: 'Any exercise for hamstrings', detail: '3 sets', change: 'new' })
  })

  it('do nothing when the form has no such line any more', () => {
    expect(withHint({ ...draft, modules: [draft.modules[0]] }, hamstrings, more)).toBeNull()
    expect(withHint(draft, hamstrings, { ...more, line: 4 })).toBeNull()
    const full = { ...draft, modules: [{ ...draft.modules[0], lines: Array.from({ length: 12 }, () => line({ text: 'x', exercise_id: 'x' })) }] }
    expect(withHint(full, hamstrings, added)).toBeNull()
  })

  it('are told apart by what they are about', () => {
    expect([sameKey(hamstrings.key, { ...hamstrings.key }), sameKey(hamstrings.key, swapped.key)]).toEqual([true, false])
  })
})

describe('the hints for a form', () => {
  const hidden: HiddenHint[] = [{ key: hamstrings.key, subject: hamstrings.subject }]

  it('are asked with the lines that say something, in the numbers that the options use', () => {
    const open: PlanDraft = { ...draft, modules: [
      { ...draft.modules[0], lines: [line({ text: 'bnch', sets: '3' }), draft.modules[0].lines[0], line({ text: 'Seated Cable Row', exercise_id: 'row' }), draft.modules[0].lines[2]] },
      { ...draft.modules[1], lines: [line({ text: 'x', exercise_id: 'rdl', sets: '40' })] },
      { key: 'c', label: 'C', name: '', lines: [line({})] },
    ] }
    expect(hintsInput(open, 'plan', hidden, false)).toEqual({
      plan_id: 'plan', order: ['A', 'B'], hidden, keep_hidden: false, modules: [
        // Without the name that is still open and the exercise that is there twice.
        { label: 'A', items: [{ exercise_id: 'row', muscle: null, sets: 3 }, { exercise_id: 'bench', muscle: null, sets: 4 }] },
        // A number of sets that the form will refuse is left to AST for now.
        { label: 'B', items: [{ exercise_id: 'rdl', muscle: null, sets: null }] },
      ],
    })
    expect(withHint(open, swapped, replace)!.line).toMatchObject({ exercise_id: 'dumbbell', sets: '4' })
    // While a module of the order is empty, nobody knows what the plan leaves out.
    expect(hintsInput({ ...open, order: ['A', 'B', 'C'] }, null)).toBeNull()
    expect(hintsInput({ ...draft, order: [] }, null)).toBeNull()
    // What is hidden for the saved plan stays so, unless the form asks for all of them.
    expect(hintsInput(draft, null)).toMatchObject({ hidden: [], keep_hidden: true })
  })

  it('that were hidden there are saved with the plan and with what they were about', () => {
    expect(planInput(draft, null, hidden).hidden_hints).toEqual(hidden)
    expect(planInput(draft, null).hidden_hints).toEqual([])
  })
})
