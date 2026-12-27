import { messages, planLabels } from './messages'
import { MAX_LINES, countedLines, isBlankLine, newLine, shownReps } from './plan-draft'
import type { LineDraft, PlanDraft } from './plan-draft'
import type { PlanHint, PlanHintKey, PlanHintOption, PlanHintShare } from './types'

const text = messages.myPlan.hints
const oneDecimal = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 })

const muscleName = (hint: PlanHint) => {
  const name = planLabels.muscle[hint.muscle!]
  return name[0].toUpperCase() + name.slice(1)
}

export const sameKey = (one: PlanHintKey, other: PlanHintKey) =>
  one.muscle === other.muscle && one.module === other.module && one.exercise_id === other.exercise_id

/** What a hint is about, for the names of its buttons. */
export const hintSubject = (hint: PlanHint) => hint.kind === 'swapped' ? hint.exercise_name ?? '' : planLabels.muscle[hint.muscle!]

export function hintText(hint: PlanHint): string {
  if (hint.kind === 'swapped') return text.swapped(hint.module!, hint.exercise_name ?? '', hint.instead_name ?? '', hint.workouts.length)
  if (hint.kind === 'left_out') return text.leftOut(muscleName(hint), hint.sets_missing!)
  return text.few(muscleName(hint), oneDecimal.format(hint.now!.sets), oneDecimal.format(hint.now!.share), hint.sets_missing!)
}

const filled = (lines: LineDraft[]) => lines.filter((line) => !isBlankLine(line))

/** The line that an option changes. Its number is among the lines that the server was asked about. */
function lineOf(draft: PlanDraft, option: PlanHintOption): LineDraft | undefined {
  const module = draft.modules.find((item) => item.label === option.module)
  return module && option.line !== null ? countedLines(module)[option.line] : undefined
}

export function optionText(draft: PlanDraft, hint: PlanHint, option: PlanHintOption): string {
  if (option.kind === 'new_line') return text.option.new_line(option.module, planLabels.anyExercise(planLabels.muscle[hint.muscle!]), option.sets!)
  const line = lineOf(draft, option)
  if (option.kind === 'replace') return text.option.replace(option.module, line?.text ?? '', option.new_exercise_name ?? '')
  return text.option.more_sets(option.module, line?.text ?? '', line?.sets || text.setsByAst, option.sets!)
}

/** What the change does to the share of the muscle. */
export function afterText(hint: PlanHint, after: PlanHintShare): string {
  const number = (value: number) => oneDecimal.format(value)
  return text.after(muscleName(hint), number(hint.now!.sets), number(hint.now!.share), number(after.sets), number(after.share))
}

/** The plan with the change that was chosen, and the line that it is about. */
export function withHint(draft: PlanDraft, hint: PlanHint, option: PlanHintOption): { draft: PlanDraft; line: LineDraft } | null {
  const module = draft.modules.find((item) => item.label === option.module)
  if (!module) return null
  let line: LineDraft
  let lines: LineDraft[]
  if (option.kind === 'new_line') {
    const kept = filled(module.lines)
    if (kept.length >= MAX_LINES) return null
    line = { ...newLine(), text: planLabels.anyExercise(planLabels.muscle[hint.muscle!]), muscle: hint.muscle, sets: String(option.sets) }
    lines = [...kept, line]
  } else {
    const old = lineOf(draft, option)
    if (!old) return null
    line = option.kind === 'more_sets' ? { ...old, sets: String(option.sets) }
      // The loads belong to the exercise that was there.
      : { ...old, text: option.new_exercise_name ?? '', exercise_id: option.new_exercise_id, muscle: null, target: '', by: '', start: '', convention: null }
    lines = module.lines.map((item) => item.key === old.key ? line : item)
  }
  return { draft: { ...draft, modules: draft.modules.map((item) => item.key === module.key ? { ...module, lines } : item) }, line }
}

export interface PreviewLine {
  key: string
  name: string
  detail: string
  /** What the line was before, or that it is new. Null for a line that stays. */
  change: string | null
}

/** The module as it is after the change, with what the changed line was before. */
export function previewLines(draft: PlanDraft, hint: PlanHint, option: PlanHintOption): PreviewLine[] {
  const changed = withHint(draft, hint, option)
  const module = changed?.draft.modules.find((item) => item.label === option.module)
  if (!changed || !module) return []
  const old = lineOf(draft, option)
  const sets = (line: LineDraft) => line.sets ? text.sets(line.sets) : text.openSets
  return filled(module.lines).map((line) => ({
    key: line.key,
    name: line.text,
    detail: [sets(line), ...(line.reps.trim() ? [text.reps(shownReps(line.reps))] : [])].join(' · '),
    change: line.key !== changed.line.key ? null
      : option.kind === 'new_line' ? text.added
        : text.was(option.kind === 'replace' ? old?.text ?? '' : old ? sets(old) : ''),
  }))
}
