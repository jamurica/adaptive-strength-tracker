import { formatDate } from './dates'
import { measuredSetText } from './goals-format'
import { labels, messages } from './messages'
import { loadText } from './progression-format'
import type { OwnPlan, PlanTarget } from './types'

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
    all.unshift({ load: load(target.start.weight_kg), state: 'done', note: text.start })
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
    case 'done_before': return target.reached ? [text.doneBefore(measuredSetText(target.reached, target.loading_convention))] : []
    case 'reached': return target.reached ? [text.reached(measuredSetText(target.reached, target.loading_convention))] : []
    case 'underway': {
      const notes = []
      if (target.next_load_kg !== null) {
        const proposed = target.proposed_load_kg === null ? ''
          : target.proposed_load_kg === target.next_load_kg ? ` ${text.proposedNext}` : ` ${text.proposed(load(target.proposed_load_kg))}`
        notes.push(text.nextStep(load(target.next_load_kg)) + proposed)
      }
      const last = target.steps.at(-1)?.load_kg ?? target.start?.weight_kg ?? null
      if (last !== null && target.ends_early) notes.push(text.endsEarly(load(last)))
      else if (last !== null && last !== target.target_load_kg) notes.push(text.between(load(target.target_load_kg), load(last)))
      return notes
    }
  }
}

/** One line for the exercise in the next workout: "Your target: 100 kg × 5 · next step 95 kg". */
export function targetBrief(target: PlanTarget): string {
  const load = (value: number) => loadText(value, target.loading_convention)
  const brief = text.brief(load(target.target_load_kg), target.repetitions)
  if (target.reached) return `${brief} · ${text.briefDone(formatDate(target.reached.performed_on))}`
  return target.next_load_kg === null ? brief : `${brief} · ${text.briefNext(load(target.next_load_kg))}`
}
