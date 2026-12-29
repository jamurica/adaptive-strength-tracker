import { formatDate } from './dates'
import { labels, locale, messages } from './messages'
import { formatKg } from './records-format'
import type {
  GroupTarget, LoadingConvention, ProgressionAction, ProgressionReason, ProgressionSet, ProgressionTarget,
  RecommendationOutcome, WarmUp,
} from './types'

const copy = messages.progression
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const percentFormat = new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: 1 })

/** A load as its convention records it: per hand, added, assistance or the total. */
export function loadText(load: number | null, convention: LoadingConvention): string {
  if (load === null || convention === 'bodyweight') return copy.load.bodyweight
  const kg = formatKg(load)
  if (convention === 'added') return load === 0 ? copy.load.noAdded : copy.load.added(kg)
  if (convention === 'assistance') return load === 0 ? copy.load.noAssistance : copy.load.assistance(kg)
  if (convention === 'per_hand') return copy.load.per_hand(kg)
  if (convention === 'per_side') return copy.load.per_side(kg)
  return copy.load.total(kg)
}

/** "5–8", or "12" when the repetitions rise above the range, because the next load is very far away. */
export function repsText(
  target: { rep_low: number; rep_high: number; target_reps?: number | null; above_range?: boolean },
): string {
  const { rep_low: low, rep_high: high, target_reps: aim, above_range: above } = target
  return above && aim ? String(aim) : copy.repRange(low, high)
}

const aimsAbove = (target: ProgressionTarget, action: ProgressionAction) =>
  action !== 'hold_discomfort' && target.target_reps > target.rep_high

/** Why a target has more repetitions than its range, when no other reason says so: a load that is held before a very large step. */
export function aboveRangeText(
  target: ProgressionTarget | null, action: ProgressionAction, reasons: ProgressionReason[],
): string | null {
  if (!target || !aimsAbove(target, action) || reasons.some((item) => item.code === 'next_load_far')) return null
  return copy.reasons.above_range
}

/**
 * "3 sets × 5–8 reps · 82.5 kg". Only the way to a very large step asks for more repetitions than the range has.
 * After discomfort the aim is what was done last, whatever the range is.
 */
export function targetLine(
  target: ProgressionTarget, convention: LoadingConvention, action: ProgressionAction,
): string {
  return copy.targetLine(
    copy.sets(target.sets), repsText({ ...target, above_range: aimsAbove(target, action) }), loadText(target.load_kg, convention),
  )
}

/** "Aim 5 reps per set · RIR 2" */
export function aimLine(target: ProgressionTarget): string {
  return copy.aimLine(target.target_reps, numberFormat.format(target.target_rir))
}

/** "40 kg × 5 · 57.5 kg × 3", or null without warm-ups. Warm-ups are barbell totals. */
export function warmUpText(warmUps: WarmUp[]): string | null {
  if (warmUps.length === 0) return null
  return warmUps.map((item) => copy.warmUpSet(formatKg(item.load_kg), item.repetitions)).join(' · ')
}

function numberParam(reason: ProgressionReason, name: string): number {
  const value = reason.params[name]
  return typeof value === 'number' ? value : 0
}

/**
 * The text of one explanation step. Loads follow the group's convention. After a gap the rules keep
 * the step of the normal rule, so the action tells that a computed increase was held.
 */
export function reasonText(
  reason: ProgressionReason, convention: LoadingConvention, action?: ProgressionAction,
): string {
  const text = copy.reasons
  const n = (name: string) => numberParam(reason, name)
  const load = (name: string) => loadText(n(name), convention)
  const kg = (name: string) => formatKg(n(name))
  const days = (name: string) => numberFormat.format(n(name))
  const share = (name: string) => percentFormat.format(n(name))
  switch (reason.code) {
    case 'insufficient_sessions': return text.insufficient_sessions(n('sessions'), n('required'))
    case 'unknown_convention': return text.unknown_convention
    case 'discomfort_hold': return text.discomfort_hold(n('discomfort'))
    case 'break_days': return text.break_days(n('days'), days('rhythm_days'), days('gap_after'), days('break_after'))
    case 'break_reduction': return text.break_reduction(share('share'), reason.params.base === 'estimate')
    case 'range_changed':
      return text.range_changed(n('previous_low'), n('previous_high'), n('low'), n('high'))
    case 'history_above_range': return text.history_above_range(days('median'), n('high'))
    case 'history_below_range': return text.history_below_range(days('median'), n('low'))
    case 'e1rm_estimate': return text.e1rm_estimate(kg('e1rm_kg'), n('repetitions'), reason.params.confidence === 'low')
    case 'no_estimate': return text.no_estimate(String(reason.params.why))
    case 'top_reached': return text.top_reached(n('high'), n('sets'))
    case 'effort_caution': return text.effort_caution(numberFormat.format(n('rir_limit')))
    case 'effort_caution_repeated': return text.effort_caution_repeated
    case 'bodyweight_top': return text.bodyweight_top
    case 'no_heavier_load': return text.no_heavier_load(load('load_kg'))
    case 'next_load':
      return action === 'hold_after_gap'
        ? text.next_load_held(load('from_kg'), load('to_kg'))
        : reason.params.lightest === true
          ? text.next_load_lightest(load('from_kg'), load('to_kg'))
          : text.next_load(load('from_kg'), load('to_kg'), kg('min_step_kg'))
    case 'only_zeros':
      if (reason.params.from_kg === null) return text.only_zeros_bodyweight
      return text.only_zeros(load('from_kg'), reason.params.to_kg === null ? null : load('to_kg'))
    case 'large_step': return text.large_step(share('share'))
    case 'next_load_far':
      return text.next_load_far(load('load_kg'), share('share'), n('low'), n('repetitions'), reason.params.estimated !== false)
    case 'sustained_decline': return text.sustained_decline(n('low'), share('share'))
    case 'sets_reduced': return text.sets_reduced(n('sets'))
    case 'sets_typical': return text.sets_typical(n('sets'), n('sessions'))
    case 'single_weaker_session': return text.single_weaker_session(n('low'))
    case 'add_reps': return text.add_reps(n('aim'), n('high'), n('sessions_at_load'))
    case 'rise_limited': return text.rise_limited(load('load_kg'), share('share'))
    case 'capped_at_working_load': return text.capped_at_working_load(load('load_kg'))
    case 'no_body_mass_step': return text.no_body_mass_step(kg('step_kg'))
    case 'no_lighter_load': return text.no_lighter_load(load('load_kg'))
    case 'below_smallest_available': return text.below_smallest_available(load('load_kg'))
    case 'rir_ignored': return text.rir_ignored(n('sets'))
    case 'lighter_sessions': return text.lighter_sessions(n('sessions'))
    default: return text.unknown(reason.code)
  }
}

/** Notes that support the decision rather than explain it. */
const supporting = new Set(['sets_typical', 'rir_ignored', 'lighter_sessions'])

/** The reason codes that explain each action, in order of preference (user decision). */
const actionReasons: Record<ProgressionAction, string[]> = {
  unavailable: ['unknown_convention'],
  insufficient_data: ['no_estimate', 'insufficient_sessions'],
  hold_discomfort: ['discomfort_hold'],
  recalibrate_break: ['break_days'],
  recalibrate: ['range_changed', 'history_above_range', 'history_below_range'],
  hold_effort: ['effort_caution'],
  increase_load: ['top_reached'],
  top_no_load: ['no_heavier_load', 'bodyweight_top'],
  decrease_load: ['only_zeros', 'sustained_decline'],
  hold_decline: ['only_zeros', 'sustained_decline'],
  hold_single_weaker: ['single_weaker_session'],
  increase_reps: ['next_load_far', 'add_reps'],
  hold_after_gap: ['break_days'],
}

/**
 * The one-line reason shown next to a target: the step behind the chosen action, so a
 * recalibration after a gap names the recalibration, not the gap. "Why this target" lists all.
 */
export function mainReason(
  reasons: ProgressionReason[], convention: LoadingConvention, action: ProgressionAction,
): string | null {
  const find = (code: string) => reasons.find((item) => item.code === code)
  const gap = find('break_days')
  if (gap && action === 'recalibrate_break') {
    const cut = find('break_reduction')
    const held = find('no_lighter_load') !== undefined
    const exact = cut !== undefined && !held && !find('no_body_mass_step')
    return copy.main.recalibrate_break(
      numberParam(gap, 'days'),
      exact ? percentFormat.format(numberParam(cut, 'share')) : null,
      cut !== undefined && !held,
    )
  }
  if (gap && action === 'hold_after_gap') {
    return copy.main.hold_after_gap(numberParam(gap, 'days'), numberFormat.format(numberParam(gap, 'rhythm_days')))
  }
  const found = actionReasons[action].map(find).find((item) => item !== undefined)
    ?? reasons.find((item) => !supporting.has(item.code)) ?? reasons[0]
  if (!found) return null
  const step = action === 'increase_load' ? find('large_step') : undefined
  return [found, ...(step ? [step] : [])].map((item) => reasonText(item, convention, action)).join(' ')
}

export type ActionTone = 'increase' | 'hold' | 'decrease' | 'recalibrate' | 'none'

/** Groups actions for the badge. The badge always carries its text, never color alone. */
export function actionTone(action: ProgressionAction): ActionTone {
  switch (action) {
    case 'increase_load':
    case 'increase_reps':
      return 'increase'
    case 'decrease_load':
      return 'decrease'
    case 'recalibrate':
    case 'recalibrate_break':
      return 'recalibrate'
    case 'unavailable':
    case 'insufficient_data':
      return 'none'
    default:
      return 'hold'
  }
}

/** Working and AMRAP sets by consecutive weight, e.g. "80 kg × 8, 8, 7"; other sets are counted. */
export function setsText(sets: ProgressionSet[], convention: LoadingConvention): string {
  const judged = sets.filter((item) => (item.set_type === 'working' || item.set_type === 'amrap')
    && (item.status === 'completed' || item.status === 'failed'))
  const parts: { load: number | null; reps: number[] }[] = []
  for (const item of judged) {
    const last = parts.at(-1)
    if (last && last.load === item.weight_kg) last.reps.push(item.repetitions)
    else parts.push({ load: item.weight_kg, reps: [item.repetitions] })
  }
  const text = parts.map((part) => `${loadText(part.load, convention)} × ${part.reps.join(', ')}`).join(' · ')
  const others = sets.length - judged.length
  if (!text) return others ? copy.otherSets(others) : copy.history.noWorkingSets
  return others ? `${text} (${copy.otherSets(others)})` : text
}

/** What was done in the next session, e.g. "Mon, Nov 16 · Upper A: 82.5 kg × 5, 5, 5". */
export function outcomeLine(outcome: RecommendationOutcome, convention: LoadingConvention): string | null {
  if (outcome.status === 'pending' || outcome.performed_on === null) return null
  const sets = outcome.sets
    ? `${loadText(outcome.load_kg, convention)} × ${outcome.repetitions.join(', ')}`
    : copy.history.noWorkingSets
  return copy.history.doneLine(formatDate(outcome.performed_on), outcome.workout_title, sets)
}

export interface TargetSection {
  title: string
  lastTrained: string
  groups: GroupTarget[]
}

/**
 * Groups by the title of the workout each one was last trained in, so a printed page follows the
 * notebook. Sections run from the longest ago, the session most likely due; within a section the
 * workout's exercise order applies.
 */
export function targetSections(groups: GroupTarget[]): TargetSection[] {
  const sections = new Map<string, TargetSection>()
  for (const group of groups) {
    const last = group.last_session
    const title = last?.workout_title?.trim() || copy.untitled
    const section = sections.get(title)
    const day = last?.performed_on ?? ''
    if (section) {
      section.groups.push(group)
      if (day > section.lastTrained) section.lastTrained = day
    } else {
      sections.set(title, { title, lastTrained: day, groups: [group] })
    }
  }
  const position = (group: GroupTarget) => group.last_session?.position ?? Number.MAX_SAFE_INTEGER
  const result = [...sections.values()]
  for (const section of result) {
    section.groups.sort((a, b) => position(a) - position(b)
      || (a.last_session?.performed_on ?? '').localeCompare(b.last_session?.performed_on ?? '')
      || a.group.exercise_name.localeCompare(b.group.exercise_name, locale))
  }
  return result.sort((a, b) => a.lastTrained.localeCompare(b.lastTrained) || a.title.localeCompare(b.title, locale))
}

/** Whether a saved target exists and still equals the computed one. */
export function savedNote(group: GroupTarget): { text: string; differs: boolean } | null {
  if (!group.saved) return null
  const date = formatDate(group.saved.generated_on)
  return group.saved.matches_live
    ? { text: copy.savedMatches(date), differs: false }
    : { text: copy.savedDiffers(date), differs: true }
}

export function actionLabel(action: ProgressionAction): string {
  return labels.progressionAction[action]
}
