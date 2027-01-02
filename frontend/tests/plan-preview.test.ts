import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import { draftOfTemplate, planTemplates } from '../src/plan-templates'
import {
  basisText, emptyLines, loadChanges, missingLines, previewModules, previewOf, previewSentence, scenarios, targetLines, weeksOff,
} from '../src/plan-preview-format'
import type { LoadingConvention, PlanPreview, PreviewItem, PreviewWorkout } from '../src/types'

const item = (name: string, load: number | null, changes: Partial<PreviewItem> = {}, convention: LoadingConvention = 'total'): PreviewItem => ({
  line: 0, sets: 3, rep_low: 5, rep_high: 8, target_reps: 6, above_range: false, target_rir: 2, load_kg: load, needs_own_load: false,
  change: null, missed: false, ...changes,
  group: {
    exercise_id: name, exercise_name: name, equipment_id: null, equipment_name: null, loading_convention: convention,
    execution: 'bilateral', load_basis: 'recorded',
  },
})
const workout = (number: number, week: number, day: number, module: string, items: PreviewItem[], lighter = false): PreviewWorkout => ({
  number, week, day, module, module_name: module === 'A' ? 'Bench day' : null, lighter, items,
})
const preview: PlanPreview = {
  version: 'v', plan_name: 'Mine', gym: null, per_week: 2, scenario: 'missed_reps', weeks: 3, missed_reps: 2,
  workouts: [
    workout(1, 1, 0, 'A', [item('Bench', 80), item('Curl', null, { line: 1, needs_own_load: true, target_reps: null })]),
    workout(2, 1, 3, 'A', [item('Bench', 82.5, { change: 'harder' }), item('Curl', null, { line: 1, needs_own_load: true, target_reps: null })]),
    workout(3, 3, 14, 'B', [item('Pull-Up', null, {}, 'bodyweight'), item('Dip', 20, { line: 1, target_reps: null }, 'assistance')]),
    workout(4, 3, 17, 'A', [item('Bench', 75, { sets: 2, missed: true }), item('Row', 60, { line: 1, rep_high: 10 })], true),
    workout(5, 3, 18, 'A', [item('Bench', 80, { change: 'easier' }), item('Row', 60, { line: 1 })]),
  ],
  missing: [{ exercise_name: 'Curl', modules: ['A', 'B'], reason: { code: 'no_history', params: {} } }],
  empty: [{ module: 'B', reason: { code: 'plan_muscle_empty', params: { muscle: 'neck' } } }],
  targets: [
    { module: 'A', line: 0, exercise_name: 'Bench', target_load_kg: 82.5, loading_convention: 'total', repetitions: 5, result: 'in_preview', workout: 2, week: 1 },
    { module: 'A', line: 1, exercise_name: 'Row', target_load_kg: 90, loading_convention: 'total', repetitions: 1, result: 'not_in_preview', workout: null, week: null },
  ],
}

describe('the tables of a preview', () => {
  const [bench, other] = previewModules(preview)

  it('have a module each, with its exercises by week', () => {
    expect([bench.title, other.title]).toEqual(['A Bench day', 'B'])
    expect(bench.rows.map(({ name, size }) => [name, size])).toEqual([
      ['Bench', '3 × 5–8, kg'], ['Curl', '3 × 5–8, kg'], ['Row', '3 × 5–10, kg'],
    ])
    expect(bench.rows[0].weeks.map((cells) => cells.map(({ workout, value, change }) => [workout, value, change]))).toEqual([
      [[1, '80 × 6', null], [2, '82.5 × 6', 'harder']], [], [[4, '75 × 6', null], [5, '80 × 6', 'easier']],
    ])
  })

  it('say what is unlike the rest of the row', () => {
    expect(bench.rows[0].weeks[2].map((cell) => cell.notes)).toEqual([['lighter week', '2 sets', 'last set −2'], []])
    expect(bench.rows[2].weeks[2].map((cell) => cell.notes)).toEqual([['lighter week'], ['5–8 reps']])
  })

  it('invent no load, and read body weight and assistance as such', () => {
    expect(bench.rows[1].weeks[0].map((cell) => cell.value)).toEqual(['no load', 'no load'])
    expect(other.rows.map(({ size, weeks }) => [size, weeks[2][0].value])).toEqual([
      ['3 × 5–8, bodyweight', '6 reps'], ['3 × 5–8, kg of assistance', '20 × 5–8'],
    ])
  })

  it('know the weeks off', () => expect(weeksOff(preview)).toEqual([2]))
})

describe('the lists of a preview', () => {
  it('say when a load changes', () => {
    expect(loadChanges(preview)).toEqual({
      lines: [{ key: expect.any(String), name: 'Bench (A)', steps: ['82.5 kg in week 1 (workout 2)', 'down to 80 kg in week 3 (workout 5)'] }],
      unchanged: ['Dip (B)', 'Row (A)'],
      lighter: true,
    })
  })

  it('say after which workout a target is done, and what is missing', () => {
    expect(targetLines(preview)).toEqual([
      { aim: 'Module A, Bench: 82.5 kg for 5 reps or more in one set', result: 'would be done after workout 2, in week 1' },
      { aim: 'Module A, Row: 90 kg for 1 rep or more in one set', result: 'not within these 8 weeks' },
    ])
    expect(missingLines(preview)).toEqual([{ name: 'Curl (A, B)', why: messages.planning.reasons.no_history }])
    expect(emptyLines(preview)[0]).toMatch(/^Module B: .*neck/i)
    expect(basisText(preview)).toContain('on days 1 and 4 of each week')
  })
})

describe('the words of a preview', () => {
  it('are one sentence about the assumption above the tables', () => {
    for (const scenario of scenarios) {
      const sentence = previewSentence({ ...preview, scenario })
      expect(sentence).toMatch(/^This is what the rules of AST give on the assumption that you train exactly like this: 2 workouts a week, [^.]+\.$/)
    }
  })

  it('name every assumption: the missing reps without a reserve, the week off, the days and the end of a range', () => {
    expect(previewSentence({ ...preview, scenario: 'missed_reps' })).toContain('its last set is 2 reps short, with nothing left in reserve (RIR 0)')
    expect(previewSentence({ ...preview, scenario: 'week_off' })).toContain('no workout in week 5')
    expect(basisText(preview)).toContain('every set is taken with its lower end')
    const withAim = preview.workouts.map((workout) => ({ ...workout, items: workout.items.map((entry) => ({ ...entry, target_reps: 6 })) }))
    expect(basisText({ ...preview, workouts: withAim })).not.toContain('lower end')
  })

  it('promise nothing: no date, no strength and no progress to come', () => {
    const words = (value: unknown): string[] => typeof value === 'string' ? [value]
      : typeof value === 'function' ? [String((value as (...values: unknown[]) => unknown)(2, 3, 4, 5))]
        : Object.values(value as object).flatMap(words)
    const said = words(messages.myPlan.preview).join('\n')
    expect(said).toContain('8 weeks')
    expect(said).not.toMatch(/1RM|strength|strong|progress|forecast|predict|expect|gain|will\b|future|reach|promise|\bdate/i)
  })
})

describe('what is asked', () => {
  it('is the plan of the form, with as many workouts a week as a template has', () => {
    for (const template of planTemplates) {
      const { name, perWeek, plan } = previewOf(draftOfTemplate(template, []), null, null, template.modules.length)
      expect(perWeek).toBe(template.modules.length)
      expect(name).not.toBe('')
      expect(plan).toMatchObject({ plan_id: null, next_place: null, order: template.modules.map((module) => module.label) })
      expect(Object.keys(plan)).toEqual(['plan_id', 'next_place', 'order', 'modules'])
    }
  })
})
