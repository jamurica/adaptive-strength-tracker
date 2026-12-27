import { formatDate } from './dates'
import { measuredSetText, noteText, paceText, reasonText } from './goals-format'
import { labels, messages } from './messages'
import { loadText } from './progression-format'
import type { GoalInput, OwnPlan, PlanTarget, ProgressionReason } from './types'

const text = messages.myPlan.targets

export const targetsPath = (planId: string) => `/plans/${encodeURIComponent(planId)}/targets`

export const hasTargets = (plan: OwnPlan) =>
  plan.modules.some((module) => module.items.some((item) => item.target_load_kg !== null))

export type StepState = 'done' | 'next' | 'open'
export type ShownStep = { load: string; state: StepState; note: string } | { hidden: number }

/** With more steps than this, the ones far from the next step are only counted. */
const SHOWN_STEPS = 8

/** The start and the steps: every done one, or the last of many, the next one, two more and the target. */
export function shownSteps(target: PlanTarget): ShownStep[] {
  const load = (value: number) => loadText(value, target.loading_convention)
  const all = target.steps.map((step): Exclude<ShownStep, { hidden: number }> => {
    if (step.done) return { load: load(step.load_kg), state: 'done', note: text.done(formatDate(step.done.performed_on)) }
    const next = step.load_kg === target.next_load_kg
    return { load: load(step.load_kg), state: next ? 'next' : 'open', note: next ? text.next : text.open }
  })
  if (target.start?.weight_kg !== undefined && target.start.weight_kg !== null) {
    all.unshift({ load: load(target.start.weight_kg), state: 'done', note: text.start(formatDate(target.start.performed_on)) })
  }
  if (all.length <= SHOWN_STEPS) return all
  const at = all.findIndex((step) => step.state === 'next')
  const near = at < 0 ? all.length - 1 : at
  const kept = (index: number) => (index >= near - 2 && index <= near + 2) || index === 0 || index === all.length - 1
  const found: ShownStep[] = []
  all.forEach((step, index) => {
    const last = found.at(-1)
    if (kept(index)) found.push(step)
    else if (last && 'hidden' in last) last.hidden += 1
    else found.push({ hidden: 1 })
  })
  return found
}

/**
 * What a done target says about today. A result counts for good, so the page also says when the next
 * workout is not there: any lighter load, and in more words one that is clearly below the result.
 */
function levelToday(target: PlanTarget): string[] {
  const proposed = target.proposed_load_kg
  if (proposed === null) return []
  const load = loadText(proposed, target.loading_convention)
  if (target.now_lower) return [text.lowerThanDone(load)]
  const easier = target.loading_convention === 'assistance' ? proposed > target.target_load_kg : proposed < target.target_load_kg
  return easier ? [text.proposed(load)] : []
}

/** What to know beside the steps: the next one and today's load, or why there are none. */
export function targetNotes(target: PlanTarget): string[] {
  const load = (value: number) => loadText(value, target.loading_convention)
  switch (target.state) {
    case 'no_history': return [text.noHistory]
    case 'not_comparable': {
      const logged = target.group?.loading_convention
      if (!logged || logged === 'unknown') return [text.unknownWay]
      return [text.otherWay(labels.convention[target.loading_convention], labels.convention[logged])]
    }
    case 'done_before': return target.reached ? [text.doneBefore(measuredSetText(target.reached, target.loading_convention)), ...levelToday(target)] : []
    case 'reached': return target.reached ? [text.reached(measuredSetText(target.reached, target.loading_convention)), ...levelToday(target)] : []
    case 'underway': {
      const notes = []
      if (target.next_load_kg !== null) {
        const proposed = target.proposed_load_kg === null ? ''
          : target.proposed_load_kg === target.next_load_kg ? ` ${text.proposedNext}` : ` ${text.proposed(load(target.proposed_load_kg))}`
        notes.push(text.nextStep(load(target.next_load_kg)) + proposed)
      }
      if (target.now_lower && target.best) notes.push(text.lowerThanSteps(measuredSetText(target.best, target.loading_convention)))
      const last = target.steps.at(-1)?.load_kg ?? target.start?.weight_kg ?? null
      if (last !== null && target.ends_early) notes.push(text.endsEarly(load(last)))
      else if (last !== null && last !== target.target_load_kg) notes.push(text.between(load(target.target_load_kg), load(last)))
      return notes
    }
  }
}

function whyNoPace(reason: ProgressionReason): string {
  const { repetitions, max } = reason.params
  // The goals page would propose another type of goal here, and a plan has only this one.
  return reason.code === 'reps_above_estimation_range' ? text.pace.tooManyReps(Number(repetitions), Number(max)) : reasonText(reason)
}

/** The recent pace beside the needed one, in one sentence with its facts after it. */
export function targetPace(target: PlanTarget): { verdict: string; facts: string[] } | null {
  if (!target.pace || !target.target_by) return null
  const { state, needed, recent, reasons, notes } = target.pace
  const date = formatDate(target.target_by)
  const only = (verdict: string, facts: string[] = []) => ({ verdict, facts })
  switch (state) {
    case 'level_there': return only(text.pace.levelThere(date))
    case 'date_today': return only(text.pace.dateToday(date))
    case 'date_passed': return only(text.pace.datePassed(date))
    case 'not_measurable': return only(text.pace.notMeasurable(date), reasons.map(whyNoPace))
    case 'too_little_data': {
      const why = reasons.filter((reason) => reason.code === 'no_recent_session' || reason.code === 'rep_range_changed').map(whyNoPace)
      const { sessions_missing: missing, too_rare_days: rare } = target.pace
      return only(rare === null ? text.pace.tooLittle(date, missing ?? 1) : text.pace.tooRare(date, Math.round(rare)), why)
    }
    default: {
      const facts = needed && recent ? [text.pace.values(date, paceText(needed, 'kg'), paceText(recent, 'kg'))] : []
      return only(text.pace[state], [...facts, ...notes.map(noteText)])
    }
  }
}

/** The goal that "Save as goal" makes. Null: not offered, as without a date only the steps are shown. */
export function goalOf(target: PlanTarget): GoalInput | null {
  if (target.state !== 'underway' || !target.group || !target.target_by || target.goal_id !== null) return null
  if (target.pace?.state === 'date_passed' || target.pace?.state === 'date_today') return null
  return {
    exercise_id: target.exercise_id,
    equipment_id: target.group.equipment_id,
    loading_convention: target.group.loading_convention,
    execution: target.group.execution,
    goal_type: 'load_for_reps',
    target_load_kg: target.target_load_kg,
    target_repetitions: target.repetitions,
    deadline: target.target_by,
    priority: 2,
    planned_sessions_per_week: null,
    notes: null,
  }
}

/** One line for the exercise in the next workout: "Your target: 100 kg × 5 · next step 95 kg". */
export function targetBrief(target: PlanTarget): string {
  const load = (value: number) => loadText(value, target.loading_convention)
  const brief = text.brief(load(target.target_load_kg), target.repetitions)
  if (target.reached) {
    const done = `${brief} · ${text.briefDone(formatDate(target.reached.performed_on))}`
    return target.now_lower ? `${done}, ${text.briefLower}` : done
  }
  return target.next_load_kg === null ? brief : `${brief} · ${text.briefNext(load(target.next_load_kg))}`
}
