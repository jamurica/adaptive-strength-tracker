import { labels, messages } from './messages'
import type { LoadingConvention, NotationIssue, NotationSetsResult, ParsedSet } from './types'
import type { SetDraft } from './workout-draft'

const copy = messages.notation

function kilograms(value: number): string {
  return String(Number(value.toFixed(3)))
}

/** The load of a parsed set as the convention means it. */
export function loadText(weight: number | null, convention: LoadingConvention): string {
  if (weight === null) return copy.bodyweight
  const kg = kilograms(weight)
  if (convention === 'assistance') return copy.assistance(kg)
  if (convention === 'added') return copy.added(kg)
  return copy.kilograms(kg)
}

export function issueText(issue: NotationIssue): string {
  return copy.issue(copy.issues[issue.code], issue.token.trim(), issue.line)
}

export function setTypeText(set: ParsedSet): string {
  return labels.setType[set.set_type]
}

export function previewStatus(result: NotationSetsResult): string {
  const quick = messages.workout.quickEntry
  if (result.has_errors) {
    return quick.problems(result.issues.filter((issue) => issue.severity === 'error').length)
  }
  return quick.ready(result.sets.length)
}

/** Parsed sets as rows of the workout editor, appended after the exercise's existing sets. */
export function draftSets(sets: ParsedSet[]): SetDraft[] {
  return sets.map((set) => ({
    key: crypto.randomUUID(),
    set_type: set.set_type,
    status: set.status,
    weight_kg: set.weight_kg === null ? '' : String(set.weight_kg),
    repetitions: String(set.repetitions),
    rir: set.rir === null ? '' : String(set.rir),
    muscular_failure: set.muscular_failure,
    notes: set.notes,
  }))
}
