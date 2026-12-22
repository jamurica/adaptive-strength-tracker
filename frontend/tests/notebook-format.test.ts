import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import {
  NEW_EXERCISE, chooseEquipment, chooseName, chooseWorkout, exerciseText, groupKey, nameValue, noChoices,
  rememberName, requestBody, setText, statusLines,
} from '../src/notebook-format'
import type { NotebookEquipmentGroup, NotebookExercisePreview, NotebookName, NotebookPreview, ParsedSet } from '../src/types'

const name: NotebookName = {
  key: 'bench pres', name: 'Bench pres', match: 'uncertain', matched_exercise_id: null, matched_exercise_name: null,
  exercise_id: null, exercise_name: null, new: false, remember: false, resolved: false, candidates: [], exercises: 2,
}

const group: NotebookEquipmentGroup = {
  name: 'Bench pres', key: 'bench pres', gym: 'Synthetic North', exercise_id: null, equipment_id: null,
  equipment_name: null, loading_convention: 'total', execution: 'bilateral', suggested: true,
}

function set(changes: Partial<ParsedSet> = {}): ParsedSet {
  return {
    set_type: 'working', status: 'completed', weight_kg: 80, repetitions: 8, rir: null,
    muscular_failure: null, notes: null, start: 0, end: 4, ...changes,
  }
}

describe('notebook choices', () => {
  it('builds the request only for text and a four-digit year in range', () => {
    expect(requestBody('', '2026', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '26', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '1800', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '2026', '2026-12-20', noChoices())).toEqual({
      text: '10.12\nBench 80x8', year: 2026, today: '2026-12-20', names: [], equipment: [], workouts: [],
    })
  })

  it('chooses an exercise with remember on, a new exercise, or the match again', () => {
    let choices = chooseName(noChoices(), name, 'exercise-1')
    expect(choices.names[name.key]).toEqual({ name: 'bench pres', exercise_id: 'exercise-1', remember: true })
    expect(nameValue(choices.names[name.key])).toBe('exercise-1')
    choices = rememberName(choices, name, false)
    expect(choices.names[name.key].remember).toBe(false)
    // Another exercise keeps the remember choice.
    expect(chooseName(choices, name, 'exercise-2').names[name.key].remember).toBe(false)
    choices = chooseName(choices, name, NEW_EXERCISE)
    expect(choices.names[name.key]).toEqual({ name: 'bench pres', new: true, remember: false })
    expect(nameValue(choices.names[name.key])).toBe(NEW_EXERCISE)
    expect(rememberName(choices, name, true)).toBe(choices)
    expect(chooseName(choices, name, '').names).toEqual({})
    expect(nameValue(undefined)).toBe('')
  })

  it('keeps equipment choices per name and gym, and workout choices per index', () => {
    let choices = chooseEquipment(noChoices(), group, { equipment_id: null })
    choices = chooseEquipment(choices, group, { loading_convention: 'per_side' })
    choices = chooseEquipment(choices, { ...group, gym: null }, { execution: 'unilateral' })
    expect(Object.keys(choices.equipment)).toEqual([groupKey(group), groupKey({ ...group, gym: null })])
    expect(choices.equipment[groupKey(group)]).toEqual({
      name: 'bench pres', gym: 'Synthetic North', equipment_id: null, loading_convention: 'per_side',
    })
    choices = chooseWorkout(choices, 1, { include: true })
    choices = chooseWorkout(choices, 1, { title: '  ' })
    choices = chooseWorkout(choices, 0, { title: 'Synthetic push day', performed_on: '2026-12-15' })
    const body = requestBody('10.12\nBench 80x8', '2026', '2026-12-20', choices)!
    // A blank title is left out, so the server keeps the default title.
    expect(body.workouts).toEqual([
      { index: 0, title: 'Synthetic push day', performed_on: '2026-12-15' },
      { index: 1, include: true },
    ])
  })
})

describe('notebook preview text', () => {
  it('writes sets as the notation guide does', () => {
    expect(setText(set(), 'total')).toBe('80 kg × 8')
    expect(setText(set({ rir: 0, muscular_failure: true, set_type: 'drop', notes: '8.5 reps' }), 'total'))
      .toBe('80 kg × 8 · RIR 0 · failure · drop · note “8.5 reps”')
    expect(setText(set({ weight_kg: 14, rir: 1 }), 'assistance')).toBe('14 kg assistance × 8 · RIR 1')
    expect(setText(set({ weight_kg: null }), 'bodyweight')).toBe('Bodyweight × 8')
  })

  it('names the stored exercise, a new one, or what is still to confirm', () => {
    const exercise = { exercise_name: null } as NotebookExercisePreview
    expect(exerciseText({ ...exercise, exercise_name: 'Barbell Bench Press' }, name)).toBe('Barbell Bench Press')
    expect(exerciseText(exercise, { ...name, new: true })).toBe('Bench pres (new, awaiting review)')
    expect(exerciseText(exercise, name)).toBe(messages.notebook.unresolvedExercise)
  })

  it('summarizes what blocks the import, or that it is ready', () => {
    const preview = {
      summary: { workouts: 3, included: 2, exercises: 5, sets: 14, errors: 1, warnings: 2, unresolved_names: 1 },
    } as NotebookPreview
    expect(statusLines(preview)).toEqual([
      '3 workouts found, 2 to import with 5 exercises and 14 sets.',
      '1 problem to fix and 1 name to confirm.',
      '2 warnings: shown below, nothing blocked.',
    ])
    const ready = { summary: { ...preview.summary, workouts: 1, included: 1, errors: 0, warnings: 0, unresolved_names: 0 } }
    expect(statusLines(ready as NotebookPreview)).toEqual([
      '1 workout found, 1 to import with 5 exercises and 14 sets.',
      'Ready to import.',
    ])
    const none = { summary: { ...ready.summary, included: 0 } }
    expect(statusLines(none as NotebookPreview)[1]).toBe('No workout is selected for import.')
  })
})
