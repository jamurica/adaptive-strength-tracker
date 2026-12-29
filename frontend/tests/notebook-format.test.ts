import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import {
  NEW_EXERCISE, cardioValues, chooseCardio, chooseEquipment, chooseGym, chooseName, chooseWorkout, chooseWorkoutGym, exerciseText, groupKey, groupValues, inputStatus,
  nameValue, noChoices, readinessText, rememberName, requestBody, setText, statusLines, validYear, withoutTicks,
} from '../src/notebook-format'
import type {
  NotebookCardioPreview, NotebookEquipmentGroup, NotebookExercisePreview, NotebookName, NotebookPreview, NotebookWorkoutPreview, ParsedSet,
} from '../src/types'

const name: NotebookName = {
  key: 'bench pres', name: 'Bench pres', match: 'uncertain', matched_exercise_id: null, matched_exercise_name: null,
  exercise_id: null, exercise_name: null, new: false, remember: false, resolved: false, candidates: [], exercises: 2,
}

const group: NotebookEquipmentGroup = {
  name: 'Bench pres', key: 'bench pres', gym: 'Synthetic North', gym_id: 'north', exercise_id: null, equipment_id: null,
  equipment_name: null, loading_convention: 'total', execution: 'bilateral', suggested: true, ask: false, used: [],
}

function workout(index: number, changes: Partial<NotebookWorkoutPreview> = {}): NotebookWorkoutPreview {
  return {
    index, line: 1, written_on: null, performed_on: null, title: '', default_title: '', gym: null, gym_id: null,
    written_gym: null, include: true, duplicate: null, same_date: 0, readiness: null, issues: [],
    exercises: [{ key: 'bench pres' } as NotebookExercisePreview], ...changes,
  }
}

function set(changes: Partial<ParsedSet> = {}): ParsedSet {
  return {
    set_type: 'working', status: 'completed', weight_kg: 80, repetitions: 8, rir: null,
    muscular_failure: null, notes: null, start: 0, end: 4, ...changes,
  }
}

describe('cardio of a notebook', () => {
  const entry = { index: 1, kind: 'bike', duration_s: null, distance_m: 20000, include: true } as NotebookCardioPreview

  it('shows the choice before the next preview, also an emptied value', () => {
    expect(cardioValues(entry, noChoices())).toEqual({ kind: 'bike', duration_s: null, distance_m: 20000 })
    const answered = chooseCardio(noChoices(), 1, { duration_s: 4800, distance_m: null })
    expect(cardioValues(entry, answered)).toEqual({ kind: 'bike', duration_s: 4800, distance_m: null })
    expect(requestBody('1.12', '2026', '2026-12-20', answered)?.cardio).toEqual([{ index: 1, duration_s: 4800, distance_m: null }])
  })

  it('keeps no tick after an import without an answer, and names what is imported', () => {
    const ticked = chooseCardio(chooseCardio(noChoices(), 0, { include: true, kind: 'run' }), 1, { include: false })
    expect(withoutTicks(ticked).cardio).toEqual({ 0: { index: 0, kind: 'run' }, 1: { index: 1, include: false } })
    expect(messages.notebook.import(1, 2)).toBe('Import 1 workout and 2 cardio entries')
    expect(messages.notebook.import(0, 1)).toBe('Import 1 cardio entry')
    expect(messages.notebook.import(0, 0)).toBe('Import')
  })
})

describe('notebook choices', () => {
  it('builds the request only for text and a four-digit year in range', () => {
    expect(requestBody('', '2026', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '26', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '1800', '2026-12-20', noChoices())).toBeNull()
    expect(requestBody('10.12\nBench 80x8', '2026', '2026-12-20', noChoices())).toEqual({
      text: '10.12\nBench 80x8', year: 2026, today: '2026-12-20', gym_id: null, names: [], equipment: [], workouts: [], cardio: [],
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

  it('gives the gym to the workouts that name none, and takes the own equipment along', () => {
    const north = { id: 'north', name: 'Synthetic North' }
    const south = { id: 'south', name: 'Synthetic South' }
    const written = workout(1, { gym: south.name, gym_id: south.id, written_gym: south.name })
    let choices = chooseEquipment(noChoices(), { ...group, gym: null }, { equipment_id: 'own' })
    choices = chooseGym(choices, [workout(0), written], north)
    expect(requestBody('text', '2026', '2026-12-20', choices)).toMatchObject({ gym_id: 'north', workouts: [] })
    expect(choices.equipment[groupKey(group)]).toEqual({ name: 'bench pres', gym: 'Synthetic North', equipment_id: 'own' })
    expect(Object.keys(choices.equipment)).toHaveLength(2)

    // A choice for one workout, also for none, is not touched by a later one for the whole text.
    choices = chooseWorkoutGym(choices, workout(0, { gym: north.name, gym_id: north.id }), null)
    expect(choices.workouts[0]).toEqual({ index: 0, gym_id: null })
    choices = chooseGym(choices, [workout(0), written], south)
    expect(choices.gym_id).toBe('south')
    expect(choices.workouts[0]).toEqual({ index: 0, gym_id: null })
    expect(choices.equipment[groupKey({ ...group, gym: south.name })]).toBeUndefined()
    // What was chosen at a gym before stays there.
    const first = chooseEquipment(choices, { ...group, gym: south.name }, { equipment_id: 'south device' })
    expect(chooseWorkoutGym(first, workout(0), south).equipment[groupKey({ ...group, gym: south.name })].equipment_id).toBe('south device')
  })

  it('forgets a tick after an import without an answer, but not what was left out', () => {
    let choices = chooseWorkout(noChoices(), 0, { include: true })
    choices = chooseWorkout(choices, 0, { title: 'Synthetic title' })
    choices = chooseWorkout(choices, 1, { include: false })
    expect(withoutTicks(choices).workouts).toEqual({
      0: { index: 0, title: 'Synthetic title' }, 1: { index: 1, include: false },
    })
  })

  it('shows a choice at once, before the next preview confirms it', () => {
    const suggested = { ...group, equipment_id: 'device-1', loading_convention: 'per_side' as const }
    expect(groupValues(suggested, noChoices())).toEqual({
      equipment_id: 'device-1', loading_convention: 'per_side', execution: 'bilateral', asking: false, chosen: false,
    })
    let choices = chooseEquipment(noChoices(), suggested, { equipment_id: null })
    expect(groupValues(suggested, choices).equipment_id).toBeNull()
    choices = chooseEquipment(choices, suggested, { execution: 'unilateral' })
    expect(groupValues(suggested, choices)).toEqual({
      equipment_id: null, loading_convention: 'per_side', execution: 'unilateral', asking: false, chosen: true,
    })
    // "No equipment" answers a question, the loading alone does not.
    const question = { ...group, ask: true }
    expect(groupValues(question, noChoices()).asking).toBe(true)
    expect(groupValues(question, chooseEquipment(noChoices(), question, { loading_convention: 'total' })).asking).toBe(true)
    expect(groupValues(question, chooseEquipment(noChoices(), question, { equipment_id: null })).asking).toBe(false)
    // A choice of only the convention keeps the suggested equipment.
    const convention = chooseEquipment(noChoices(), suggested, { loading_convention: 'total' })
    expect(groupValues(suggested, convention).equipment_id).toBe('device-1')
  })

  it('explains why nothing is read yet: no text, or a year out of range', () => {
    expect(validYear('2026')).toBe(true)
    for (const year of ['', '26', '1899', '2101', '20 26', '2026.5']) expect(validYear(year)).toBe(false)
    expect(inputStatus('  ', '2026')).toBe(messages.notebook.empty)
    expect(inputStatus('10.12\nBench 80x8', '1800')).toBe(messages.notebook.invalidYear)
    expect(inputStatus('10.12\nBench 80x8', '2026')).toBeNull()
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

  it('shows only the readiness values that were written, also zero hours', () => {
    const none = { sleep_hours: null, energy: null, mood: null, soreness: null, discomfort: null }
    expect(readinessText({ ...none, sleep_hours: 7.5, energy: 3, soreness: 2 })).toBe('sleep 7.5 h · energy 3 · soreness 2')
    expect(readinessText({ ...none, sleep_hours: 0 })).toBe('sleep 0 h')
    expect(readinessText({ ...none, soreness: 1 })).toBe('soreness 1')
  })

  it('counts the working sets without an RIR in one line', () => {
    expect(messages.notebook.withoutRir(1)).toBe('1 working set without an RIR.')
    expect(messages.notebook.withoutRir(12)).toBe('12 working sets without an RIR.')
  })

  it('names the stored exercise, a new one, or what is still to confirm', () => {
    const exercise = { exercise_name: null } as NotebookExercisePreview
    expect(exerciseText({ ...exercise, exercise_name: 'Barbell Bench Press' }, name)).toBe('Barbell Bench Press')
    expect(exerciseText(exercise, { ...name, new: true })).toBe('Bench pres (new, awaiting review)')
    expect(exerciseText(exercise, name)).toBe(messages.notebook.unresolvedExercise)
  })

  it('summarizes what blocks the import, or that it is ready', () => {
    const preview = {
      summary: {
        workouts: 3, included: 2, exercises: 5, sets: 14, errors: 1, warnings: 2, unresolved_names: 1, equipment_questions: 2,
        same_date: 1, cardio: 0, cardio_included: 0, cardio_questions: 0,
      },
    } as NotebookPreview
    expect(statusLines(preview)).toEqual([
      '3 workouts found, 2 to import with 5 exercises and 14 sets.',
      '1 problem to fix, 1 name to confirm, and equipment to choose for 2 exercises.',
      '1 workout to import on a date that already has a workout in your history.',
      '2 warnings: shown at its workout, nothing blocked.',
    ])
    const ready = {
      summary: { ...preview.summary, workouts: 1, included: 1, errors: 0, warnings: 0, unresolved_names: 0, equipment_questions: 0, same_date: 0 },
    }
    const asking = { summary: { ...ready.summary, equipment_questions: 1 } }
    expect(statusLines(asking as NotebookPreview)[1]).toBe('Equipment to choose for 1 exercise.')
    expect(statusLines(ready as NotebookPreview)).toEqual([
      '1 workout found, 1 to import with 5 exercises and 14 sets.',
      'Ready to import.',
    ])
    const none = { summary: { ...ready.summary, included: 0 } }
    expect(statusLines(none as NotebookPreview)[1]).toBe('Nothing is selected for import.')
    const cardio = { summary: { ...none.summary, cardio: 3, cardio_included: 2, cardio_questions: 1 } }
    expect(statusLines(cardio as NotebookPreview).slice(1)).toEqual([
      '3 cardio entries found, 2 to import.', '1 cardio entry to check.',
    ])
    const settled = { summary: { ...cardio.summary, cardio_questions: 0 } }
    expect(statusLines(settled as NotebookPreview)[2]).toBe('Ready to import.')
  })
})
