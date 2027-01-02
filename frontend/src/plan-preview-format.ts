import { locale, messages } from './messages'
import type { PlanDraft } from './plan-draft'
import { planInput } from './plan-draft'
import { moduleTitle, planNoteText, planReasonText } from './planning-format'
import { loadText } from './progression-format'
import type { PlanPreview, PlanPreviewInput, PreviewItem, PreviewScenario, PreviewWorkout } from './types'

const text = messages.myPlan.preview
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })

export const perWeekChoices = [2, 3, 4]
export const scenarios: PreviewScenario[] = ['as_aimed', 'missed_reps', 'week_off']

/** What the preview is made of, before its two choices. */
export interface PreviewSubject {
  name: string
  /** The number of workouts a week to begin with. */
  perWeek: number
  plan: Omit<PlanPreviewInput, 'per_week' | 'scenario'>
}

/** A saved plan, a plan in the form or a template. `days` is how many workouts it has in a week, when that is known. */
export function previewOf(draft: PlanDraft, planId: string | null, nextPlace: number | null, days = 3): PreviewSubject {
  const { name, order, modules, next_place } = planInput(draft, nextPlace)
  return { name, perWeek: Math.min(4, Math.max(2, days)), plan: { plan_id: planId, next_place, order, modules } }
}

export interface PreviewCell {
  workout: number
  value: string
  change: PreviewItem['change']
  /** What is unlike the rest of the row: another number of sets, a lighter week, a set that is short. */
  notes: string[]
}

export interface PreviewRow {
  key: string
  name: string
  /** "4 × 5–8, kg per hand", as in most of its workouts. */
  size: string
  /** One list for each week, since a module can come more than once. */
  weeks: PreviewCell[][]
}

export interface PreviewModule {
  label: string
  title: string
  rows: PreviewRow[]
}

interface Place { workout: PreviewWorkout; item: PreviewItem }

/** A line has a row of its own for each exercise, as another one can take its place. */
const rowKey = ({ workout, item }: Place) =>
  [workout.module, item.line, item.group.exercise_id, item.group.equipment_id, item.group.loading_convention, item.group.execution].join('|')

function rowsOf(preview: PlanPreview): Map<string, Place[]> {
  const found = new Map<string, Place[]>()
  for (const workout of preview.workouts) {
    for (const item of workout.items) {
      const place = { workout, item }
      found.set(rowKey(place), [...found.get(rowKey(place)) ?? [], place])
    }
  }
  return found
}

function mostCommon(values: string[]): string {
  const times = (value: string) => values.filter((item) => item === value).length
  return values.reduce((best, value) => times(value) > times(best) ? value : best)
}

const rangeText = (item: PreviewItem) => messages.progression.repRange(item.rep_low, item.rep_high)

function cellValue(item: PreviewItem): string {
  if (item.needs_own_load) return text.noLoad
  // A first session with a start load has only a range to aim at.
  const reps = item.target_reps === null ? rangeText(item) : String(item.target_reps)
  return item.load_kg === null ? text.bodyweight(reps) : text.cell(numberFormat.format(item.load_kg), reps)
}

/** The tables: a module each, in the order in which they come, with its exercises by week. */
export function previewModules(preview: PlanPreview): PreviewModule[] {
  const found = new Map<string, PreviewModule>()
  const rows = [...rowsOf(preview).values()].sort((one, two) => one[0].item.line - two[0].item.line)
  for (const { module, module_name } of preview.workouts) {
    if (!found.has(module)) found.set(module, { label: module, title: moduleTitle(module, module_name), rows: [] })
  }
  for (const places of rows) {
    const { workout: first, item: { group } } = places[0]
    const sets = mostCommon(places.map(({ item }) => String(item.sets)))
    const range = mostCommon(places.map(({ item }) => rangeText(item)))
    const weeks: PreviewCell[][] = Array.from({ length: preview.weeks }, () => [])
    for (const { workout, item } of places) {
      weeks[workout.week - 1].push({
        workout: workout.number,
        value: cellValue(item),
        change: item.change,
        notes: [
          ...workout.lighter ? [text.lighter] : [],
          ...String(item.sets) === sets ? [] : [text.sets(item.sets)],
          ...rangeText(item) === range ? [] : [text.range(rangeText(item))],
          ...item.missed ? [text.short(preview.missed_reps)] : [],
        ],
      })
    }
    found.get(first.module)!.rows.push({
      key: rowKey(places[0]), name: group.exercise_name, size: text.size(Number(sets), range, text.unit[group.loading_convention]), weeks,
    })
  }
  return [...found.values()]
}

/** The weeks without any workout, by the scenario. */
export function weeksOff(preview: PlanPreview): number[] {
  return Array.from({ length: preview.weeks }, (_, index) => index + 1).filter((week) => preview.workouts.every((workout) => workout.week !== week))
}

export interface LoadChanges {
  lines: { key: string; name: string; steps: string[] }[]
  /** The exercises with one load from the first workout to the last. */
  unchanged: string[]
  /** A lighter week of the owner has other loads, also for those. */
  lighter: boolean
}

/** When each load rises or drops. A lighter week is no change, and its loads stand in the tables. */
export function loadChanges(preview: PlanPreview): LoadChanges {
  const lines: LoadChanges['lines'] = []
  const unchanged: string[] = []
  for (const [key, places] of rowsOf(preview)) {
    const { workout: first, item: { group } } = places[0]
    const name = text.missingIn(group.exercise_name, first.module)
    const steps = places.filter(({ item }) => item.change !== null).map(({ workout, item }) => (
      item.change === 'harder' ? text.rises : text.drops
    )(loadText(item.load_kg, group.loading_convention), workout.week, workout.number))
    if (steps.length > 0) lines.push({ key, name, steps })
    else if (places.every(({ item }) => item.load_kg !== null)) unchanged.push(name)
  }
  return { lines, unchanged, lighter: preview.workouts.some((workout) => workout.lighter) }
}

export function targetLines(preview: PlanPreview): { aim: string; result: string }[] {
  return preview.targets.map((target) => ({
    aim: text.aim(target.module, target.exercise_name, loadText(target.target_load_kg, target.loading_convention), target.repetitions),
    result: target.result === 'in_preview' ? text.result.in_preview(target.week!, target.workout!) : text.result[target.result],
  }))
}

/** The exercises without a load, with the reason that Next workout gives, and the lines without an exercise. */
export function missingLines(preview: PlanPreview): { name: string; why: string }[] {
  return preview.missing.map(({ exercise_name, modules, reason }) => ({
    name: text.missingIn(exercise_name, modules.join(', ')), why: reason ? planReasonText(reason) : '',
  }))
}

export const emptyLines = (preview: PlanPreview) => preview.empty.map(({ module, reason }) => text.emptyIn(module, planNoteText(reason)))

export const previewSentence = (preview: PlanPreview) =>
  text.sentence(preview.per_week, text.assumption[preview.scenario](preview.missed_reps))

/** "Nothing is saved. The workouts are on days 1, 3 and 5 of each week…" */
export function basisText(preview: PlanPreview): string {
  const days = preview.workouts.filter((workout) => workout.week === 1).map((workout) => String(workout.day + 1))
  const basis = text.basis(new Intl.ListFormat(locale).format(days), preview.gym?.name ?? null)
  const ranges = preview.workouts.some(({ items }) => items.some((item) => !item.needs_own_load && item.target_reps === null))
  return ranges ? `${basis} ${text.rangeBasis}` : basis
}
