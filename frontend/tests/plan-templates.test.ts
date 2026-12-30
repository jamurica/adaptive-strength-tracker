import { describe, expect, it } from 'vitest'
import { messages, planMuscleWords } from '../src/messages'
import { draftProblem, hintsInput, planInput, readReps } from '../src/plan-draft'
import type { LibraryEntry } from '../src/plan-draft'
import { draftOfTemplate, planTemplates, setsOf, templateExercise } from '../src/plan-templates'

const entry = (id: string, name: string, values: Partial<LibraryEntry> = {}): LibraryEntry =>
  ({ id, canonical_name: name, aliases: [], status: 'active', ...values })
const pull = planTemplates.find((template) => template.id === 'push_pull_legs_3')!
const rear = (library: LibraryEntry[]) => draftOfTemplate(pull, library).modules[1].lines[2]

describe('templates of a plan', () => {
  it('are the five that were asked for, each with a name for every module', () => {
    expect(planTemplates.map((template) => [template.id, template.modules.length])).toEqual([
      ['full_body_2', 2], ['full_body_3', 3], ['upper_lower_4', 4], ['push_pull_legs_3', 3], ['short_2', 2],
    ])
    for (const { id, modules } of planTemplates) {
      expect(messages.myPlan.templates.plans[id].modules).toHaveLength(modules.length)
      for (const item of modules.flatMap((module) => module.items)) {
        expect(planMuscleWords).toHaveProperty(item.muscle)
        expect(readReps(item.reps)?.join('-')).toBe(item.reps)
      }
    }
  })

  it.each(planTemplates.map((template) => [template.id, template] as const))('%s fills a form that can be saved and has hints at once', (_id, template) => {
    const draft = draftOfTemplate(template, [])
    expect(draftProblem(draft)).toBeNull()
    expect(hintsInput(draft, null)?.modules).toHaveLength(template.modules.length)
    const items = planInput(draft, null).modules.flatMap((module) => module.items)
    expect(items.every((item) => item.muscle && item.sets && item.rep_min && item.target_load_kg === null)).toBe(true)
  })

  it('keeps a workout of the short plan at 11 or 12 sets', () => {
    const short = planTemplates.find((template) => template.id === 'short_2')!
    expect(short.modules.map((module) => setsOf(module.items))).toEqual([11, 12])
  })

  it('names an exercise only where the muscle says too little, a logged one first', () => {
    const facePull = entry('face', 'Cable Face Pull')
    const own = entry('own', 'My rear machine', { aliases: [{ name: 'reverse pec-deck' }] })
    expect(rear([own, facePull])).toMatchObject({ exercise_id: 'face', muscle: null, text: 'Cable Face Pull', sets: '2' })
    expect(rear([facePull, { ...own, logged: true }])).toMatchObject({ exercise_id: 'own', text: 'My rear machine' })
    // Without any of them, or with one that still waits for approval, the line is for the muscle.
    expect(rear([entry('face', 'Cable Face Pull', { status: 'pending' })])).toMatchObject({ exercise_id: null, muscle: 'shoulders' })
    expect(templateExercise(['Cable Face Pull'], [])).toBeNull()
    expect(planTemplates.flatMap((template) => template.modules.flatMap((module) => module.items)).filter((item) => item.exercises)).toHaveLength(1)
  })
})
