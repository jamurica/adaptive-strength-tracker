import { messages, planLabels } from './messages'
import { nameKey, newLine } from './plan-draft'
import type { LibraryEntry, LineDraft, PlanDraft } from './plan-draft'
import templates from './plan-templates.json'
import type { PlanMuscle } from './types'

export type TemplateId = 'full_body_2' | 'full_body_3' | 'upper_lower_4' | 'push_pull_legs_3' | 'short_2'

interface TemplateItem {
  muscle: PlanMuscle
  sets: number
  reps: string
  /** Only where the muscle alone says too little. Without any of these the line is for the muscle. */
  exercises?: string[]
}

export interface PlanTemplate {
  id: TemplateId
  modules: { label: string; items: TemplateItem[] }[]
}

/**
 * Plans to start from (DECISIONS 119). They are heuristics of this application and no program of
 * someone else. tests/test_plan_templates.py checks them against the catalog and the hints.
 */
export const planTemplates = templates as PlanTemplate[]

export const setsOf = (items: { sets: number }[]) => items.reduce((sum, item) => sum + item.sets, 0)

/** The exercise of a line that needs one: the first that the owner has logged, else the first of the library. */
export function templateExercise(names: string[], library: LibraryEntry[]): LibraryEntry | null {
  const found = names.map(nameKey).flatMap((name) => library.filter((entry) => entry.status === 'active'
    && [entry.canonical_name, ...entry.aliases.map((alias) => alias.name)].some((other) => nameKey(other) === name)))
  return found.find((entry) => entry.logged) ?? found[0] ?? null
}

function templateLine(item: TemplateItem, library: LibraryEntry[]): LineDraft {
  const exercise = item.exercises ? templateExercise(item.exercises, library) : null
  return {
    ...newLine(),
    text: exercise?.canonical_name ?? planLabels.anyExercise(planLabels.muscle[item.muscle]),
    exercise_id: exercise?.id ?? null,
    muscle: exercise ? null : item.muscle,
    sets: String(item.sets),
    reps: item.reps,
  }
}

/** The form as a template fills it in. Nothing is saved by it. */
export function draftOfTemplate(template: PlanTemplate, library: LibraryEntry[]): PlanDraft {
  const text = messages.myPlan.templates.plans[template.id]
  return {
    name: text.name,
    order: template.modules.map((module) => module.label),
    modules: template.modules.map((module, index) => ({
      key: crypto.randomUUID(),
      label: module.label,
      name: text.modules[index],
      lines: module.items.map((item) => templateLine(item, library)),
    })),
  }
}
