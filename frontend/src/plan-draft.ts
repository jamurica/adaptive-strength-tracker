import { messages, planLabels, planMuscleWords } from './messages'
import type {
  HiddenHint, LoadingConvention, OwnPlan, OwnPlanInput, OwnPlanItemInput, PlanHintsInput, PlanMuscle, PlanTextRead,
} from './types'

/** What the form of a plan holds while it is being filled in. Every number is as typed. */
export interface LineDraft {
  key: string
  /** The name field. It stands for nothing until an exercise or a muscle is picked. */
  text: string
  exercise_id: string | null
  muscle: PlanMuscle | null
  sets: string
  reps: string
  target: string
  /** The day by which the target is wanted. Without a target it is left out. */
  by: string
  start: string
  /** How the saved loads are logged. It goes with the exercise. */
  convention: LoadingConvention | null
}

export interface ModuleDraft {
  key: string
  label: string
  name: string
  lines: LineDraft[]
}

export interface PlanDraft {
  name: string
  order: string[]
  modules: ModuleDraft[]
}

export const MAX_MODULES = 10
export const MAX_LINES = 12
export const MAX_PLACES = 14
export const MAX_REPS = 20
export const MAX_SETS = 10

const key = () => crypto.randomUUID()

export const newLine = (): LineDraft => ({
  key: key(), text: '', exercise_id: null, muscle: null, sets: '', reps: '', target: '', by: '', start: '', convention: null,
})

export const newModule = (label: string): ModuleDraft => ({ key: key(), label, name: '', lines: [newLine()] })

export const newPlan = (): PlanDraft => ({ name: '', order: ['A'], modules: [newModule('A')] })

export const isBlankLine = (line: LineDraft) => !line.text.trim() && !line.sets && !line.reps.trim() && !line.target && !line.start
export const isPicked = (line: LineDraft) => line.exercise_id !== null || line.muscle !== null

const numberText = (value: number | null) => value === null ? '' : String(value)
const rangeText = (low: number | null, high: number | null) => low === null || high === null ? '' : `${low}-${high}`

export function draftOf(plan: OwnPlan): PlanDraft {
  return {
    name: plan.name,
    order: plan.order,
    modules: plan.modules.map((module) => ({
      key: key(),
      label: module.label,
      name: module.name ?? '',
      lines: module.items.map((item) => ({
        key: key(),
        text: item.muscle ? planLabels.anyExercise(planLabels.muscle[item.muscle]) : item.exercise_name ?? '',
        exercise_id: item.exercise_id,
        muscle: item.muscle,
        sets: numberText(item.sets),
        reps: rangeText(item.rep_min, item.rep_max),
        target: numberText(item.target_load_kg),
        by: item.target_by ?? '',
        start: numberText(item.start_load_kg),
        convention: item.loading_convention,
      })),
    })),
  }
}

/** The form filled in from pasted text. A name that is still open keeps its text, and is picked in the form. */
export function draftOfText(read: PlanTextRead, name: string): PlanDraft {
  return {
    name: read.name ?? name,
    order: read.order,
    modules: read.modules.map((module) => ({
      key: key(),
      label: module.label,
      name: module.name ?? '',
      lines: module.items.map((item) => ({
        key: key(),
        text: item.muscle ? planLabels.anyExercise(planLabels.muscle[item.muscle]) : item.exercise_name ?? item.name,
        exercise_id: item.exercise_id,
        muscle: item.muscle,
        sets: numberText(item.sets),
        reps: rangeText(item.rep_min, item.rep_max),
        target: numberText(item.target_load_kg),
        by: item.target_by ?? '',
        start: numberText(item.start_load_kg),
        convention: item.loading_convention,
      })),
    })),
  }
}

/**
 * "5-8" as written and "10" as 8-10, since progression needs a range. Null: no such range. The
 * server reads the text of a plan by the same rule (planning/plan_text.py).
 */
export function readReps(text: string): [number, number] | null {
  const found = /^\s*(\d{1,2})(?:\s*[-–—/ ]\s*(\d{1,2}))?\s*$/.exec(text)
  if (!found) return null
  const high = Number(found[2] ?? found[1])
  const low = found[2] ? Number(found[1]) : Math.max(1, high - 2)
  return low >= 1 && low < high && high <= MAX_REPS ? [low, high] : null
}

export function shownReps(text: string): string {
  const range = readReps(text)
  return range ? rangeText(...range) : text.trim()
}

const decimal = (text: string) => text === '' ? null : Number(text)

function itemInput(line: LineDraft): OwnPlanItemInput {
  const range = readReps(line.reps)
  const loads = line.exercise_id !== null && (line.target !== '' || line.start !== '')
  return {
    exercise_id: line.exercise_id,
    muscle: line.muscle,
    sets: decimal(line.sets),
    rep_min: range?.[0] ?? null,
    rep_max: range?.[1] ?? null,
    target_load_kg: loads ? decimal(line.target) : null,
    target_by: loads && line.target !== '' ? line.by || null : null,
    start_load_kg: loads ? decimal(line.start) : null,
    loading_convention: loads ? line.convention : null,
  }
}

/** The body that saves the plan. Empty lines at the end of a module are left out. */
export function planInput(draft: PlanDraft, nextPlace: number | null, hiddenHints: HiddenHint[] = []): OwnPlanInput {
  return {
    name: draft.name.trim() || messages.myPlan.title,
    order: draft.order,
    next_place: nextPlace,
    hidden_hints: hiddenHints,
    modules: draft.modules.map((module) => ({
      label: module.label,
      name: module.name.trim() || null,
      items: module.lines.filter((line) => !isBlankLine(line)).map(itemInput),
    })),
  }
}

/**
 * The lines of a module that say what is trained. While a plan is filled in, a line can still be open
 * or name an exercise twice, and the hints go past it.
 */
export function countedLines(module: ModuleDraft): LineDraft[] {
  const seen = new Set<string>()
  return module.lines.filter((line) => {
    if (!isPicked(line) || (line.exercise_id !== null && seen.has(line.exercise_id))) return false
    if (line.exercise_id !== null) seen.add(line.exercise_id)
    return true
  })
}

/**
 * What the hints for a form are asked with. Null while a module of the order is still empty: they would
 * name what that module is going to train.
 */
export function hintsInput(draft: PlanDraft, planId: string | null, hidden: HiddenHint[] = [], keepHidden = true): PlanHintsInput | null {
  const modules = draft.modules.map((module) => ({ label: module.label, items: countedLines(module).map((line) => {
    const sets = Number(line.sets)
    return { exercise_id: line.exercise_id, muscle: line.muscle, sets: Number.isInteger(sets) && sets >= 1 && sets <= MAX_SETS ? sets : null }
  }) })).filter((module) => module.items.length > 0)
  const complete = draft.order.length > 0 && draft.order.every((label) => modules.some((module) => module.label === label))
  return complete ? { plan_id: planId, order: draft.order, modules, hidden, keep_hidden: keepHidden } : null
}

export type DraftProblem =
  | { code: 'order' }
  | { code: 'empty'; module: string }
  | { code: 'unpicked' | 'reps' | 'repeated'; module: string; line: string; text: string }

/** The first thing that keeps the plan from being saved, with the line to go to. */
export function draftProblem(draft: PlanDraft): DraftProblem | null {
  for (const module of draft.modules) {
    const lines = module.lines.filter((line) => !isBlankLine(line))
    if (lines.length === 0) return { code: 'empty', module: module.label }
    const seen = new Set<string>()
    for (const line of lines) {
      const at = { module: module.label, line: line.key, text: line.text.trim() }
      if (!isPicked(line)) return { code: 'unpicked', ...at }
      if (line.reps.trim() && !readReps(line.reps)) return { code: 'reps', ...at, text: line.reps.trim() }
      if (line.exercise_id !== null) {
        if (seen.has(line.exercise_id)) return { code: 'repeated', ...at }
        seen.add(line.exercise_id)
      }
    }
  }
  return draft.order.length === 0 ? { code: 'order' } : null
}

/** Whether two drafts say the same. The keys of their lines do not matter. */
export function sameDraft(first: PlanDraft, second: PlanDraft): boolean {
  const content = (draft: PlanDraft) => JSON.stringify([
    draft.name.trim(), draft.order,
    draft.modules.map((module) => [
      module.label, module.name.trim(),
      module.lines.filter((line) => !isBlankLine(line)).map((line) => [
        line.exercise_id, line.muscle, isPicked(line) ? '' : line.text.trim(), line.sets, shownReps(line.reps),
        line.target, line.target && line.by, line.start,
      ]),
    ]),
  ])
  return content(first) === content(second)
}

// Modules and their order.

export function freeLabel(modules: ModuleDraft[]): string {
  const used = new Set(modules.map((module) => module.label))
  return [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].find((letter) => !used.has(letter))!
}

export function withModule(draft: PlanDraft): PlanDraft {
  const module = newModule(freeLabel(draft.modules))
  return { ...draft, modules: [...draft.modules, module], order: [...draft.order, module.label].slice(0, MAX_PLACES) }
}

export function withoutModule(draft: PlanDraft, label: string): PlanDraft {
  return {
    ...draft,
    modules: draft.modules.filter((module) => module.label !== label),
    order: draft.order.filter((item) => item !== label),
  }
}

/** Moves one entry a place up or down. */
export function moved<T>(items: T[], from: number, to: number): T[] {
  if (to < 0 || to >= items.length) return items
  const result = [...items]
  const [item] = result.splice(from, 1)
  result.splice(to, 0, item)
  return result
}

/** The order without a repeated round: A, B, A, B is A, B. The server keeps it that way. */
export function oneRound(order: string[]): string[] {
  for (let length = 1; length < order.length; length += 1) {
    if (order.length % length === 0 && order.every((label, index) => label === order[index % length])) return order.slice(0, length)
  }
  return order
}

/**
 * The place that comes next after a change of the order: the same module, or the first later one that
 * is left. The server works it out by the same rule (`carried_place` in planning/own_plan.py), so the
 * form can say it before the plan is saved.
 */
export function carriedPlace(old: string[], place: number, order: string[]): number {
  for (let distance = 0; distance < old.length; distance += 1) {
    const label = old[(place + distance) % old.length]
    const found = order.flatMap((name, index) => name === label ? [index] : [])
    if (found.length === 0) continue
    if (distance > 0) return found[0]
    const before = old.slice(0, place).filter((name) => name === label).length
    return found[Math.min(before, found.length - 1)]
  }
  return 0
}

// The name field.

const undecomposed: Record<string, string> = { ł: 'l', đ: 'd', ø: 'o' }

/** Small letters without accents, words apart by one space, as the server compares names. */
export function nameKey(text: string): string {
  return text.toLowerCase().replace(/[łđø]/g, (letter) => undecomposed[letter]).normalize('NFKD')
    .replace(/\p{M}/gu, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim()
}

export interface LibraryEntry {
  id: string
  canonical_name: string
  aliases: { name: string }[]
  status: 'active' | 'pending'
  logged?: boolean
  added_later?: boolean
}

export type NameOption =
  | { kind: 'exercise'; id: string; name: string; pending: boolean }
  | { kind: 'muscle'; muscle: PlanMuscle; name: string }

const SHOWN_EXERCISES = 7
const SHOWN_MUSCLES = 2

/**
 * What a typed name can mean, the likeliest first. A muscle comes first only when its whole word is
 * typed, so "leg" and Enter gives Leg Press, and "legs" the muscle.
 */
export function nameOptions(text: string, library: LibraryEntry[]): NameOption[] {
  const typed = nameKey(text)
  if (!typed) return []
  const words = typed.split(' ')
  const ranked = library.flatMap((entry) => {
    const names = [entry.canonical_name, ...entry.aliases.map((alias) => alias.name)].map(nameKey)
    if (!words.every((word) => names.some((name) => name.includes(word)))) return []
    // The same name, then the exercises of the owner's workouts, and those that a later version of the catalog added last.
    const rank = [
      !names.includes(typed), !entry.logged, entry.added_later === true, !names.some((name) => name.startsWith(typed)),
    ].reduce((value, worse) => 2 * value + Number(worse), 0)
    return [{ rank, entry }]
  })
  ranked.sort((first, second) => first.rank - second.rank)
  const exercises = ranked.slice(0, SHOWN_EXERCISES).map(({ entry }): NameOption => ({
    kind: 'exercise', id: entry.id, name: entry.canonical_name, pending: entry.status === 'pending',
  }))
  const muscles = (test: (word: string) => boolean) => (Object.keys(planMuscleWords) as PlanMuscle[])
    .filter((muscle) => planMuscleWords[muscle].some((word) => test(nameKey(word))))
    .map((muscle): NameOption => ({ kind: 'muscle', muscle, name: planLabels.anyExercise(planLabels.muscle[muscle]) }))
  const exact = muscles((word) => word === typed)
  const begun = typed.length < 3 ? [] : muscles((word) => word.startsWith(typed) && word !== typed)
    .filter((option) => !exact.some((other) => other.name === option.name)).slice(0, SHOWN_MUSCLES)
  return [...exact, ...exercises, ...begun]
}

/** The line with another name in its field. What was picked for the former one no longer applies. */
export function withText(line: LineDraft, text: string): LineDraft {
  return { ...line, text, exercise_id: null, muscle: null, convention: null }
}

export function withOption(line: LineDraft, option: NameOption): LineDraft {
  if (option.kind === 'muscle') {
    // A muscle has no load of its own.
    return { ...line, text: option.name, exercise_id: null, muscle: option.muscle, target: '', by: '', start: '', convention: null }
  }
  return {
    ...line, text: option.name, exercise_id: option.id, muscle: null,
    convention: option.id === line.exercise_id ? line.convention : null,
  }
}
