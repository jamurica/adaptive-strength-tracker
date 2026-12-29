import { formatDate } from './dates'
import { labels, locale, messages, planLabels } from './messages'
import { loadText, reasonText, repsText, setsText } from './progression-format'
import type {
  PlanChange, PlanItem, PlanMuscle, PlannedExercise, PlanOutcome, ProgressionAction, ProgressionReason, SimilarResult,
  WorkoutProposal,
} from './types'

const copy = messages.planning
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
const percentFormat = new Intl.NumberFormat(locale, { style: 'percent' })

export const formatSets = (value: number) => numberFormat.format(value)

/** The sizes that the server accepts. */
export const exerciseCounts = Array.from({ length: 10 }, (_, index) => index + 1)
export const setCounts = exerciseCounts.slice(0, 6)

/** The first option of a size control: the default of the owner or the profile, or the usual size, with its number. */
export function sizeOption({ size, profile }: Pick<WorkoutProposal, 'size' | 'profile'>, part: 'exercises' | 'sets'): string {
  if (size[`${part}_from_settings`]) return copy.ownDefault(size[part])
  if (part === 'sets' && size.sets_from_profile) return copy.profileDefault(labels.trainingProfile[profile], size.sets)
  return copy.usual(size[`${part}_chosen`] ? null : size[part])
}

/** The notes that still apply. A size given by the owner is not the default for a short history. */
export function shownNotes(proposal: WorkoutProposal): ProgressionReason[] {
  const { size } = proposal
  const given = (size.exercises_chosen || size.exercises_from_settings)
    && (size.sets_chosen || size.sets_from_settings || size.sets_from_profile)
  return given ? proposal.notes.filter((note) => note.code !== 'default_size') : proposal.notes
}

/** The owner's choices. Null leaves the date, gym or size to the server. */
export interface PlanChoice {
  asOf: string | null
  /** A gym ID, or `any` for no gym on purpose. */
  gym: string | null
  exercises: number | null
  sets: number | null
  /** A new proposal with the training profile in use, in place of a saved one of another profile. */
  currentProfile: boolean
  /** A module of the own plan. Null is the next one. */
  module: string | null
  /** `off` is a workout without the plan that is on, and `on` goes back to it. */
  plan: 'on' | 'off' | null
}

export const noChoice: PlanChoice = {
  asOf: null, gym: null, exercises: null, sets: null, currentProfile: false, module: null, plan: null,
}

export function nextWorkoutPath(choice: PlanChoice): string {
  const query = new URLSearchParams()
  if (choice.asOf) query.set('as_of', choice.asOf)
  if (choice.gym) query.set('gym', choice.gym)
  if (choice.exercises !== null) query.set('exercises', String(choice.exercises))
  if (choice.sets !== null) query.set('sets', String(choice.sets))
  if (choice.currentProfile) query.set('profile', 'current')
  if (choice.module) query.set('module', choice.module)
  if (choice.plan) query.set('plan', choice.plan)
  const text = query.toString()
  return `/planning/next-workout${text ? `?${text}` : ''}`
}

/**
 * One changed control keeps the others as they are on the page. Without this, a new gym would drop
 * the size that a saved proposal brought with it. `planOn` says that an own plan is on, so that the
 * page stays with the module, or with the workout without the plan, that it shows.
 */
export function withChoice(
  current: PlanChoice, shown: WorkoutProposal, change: Partial<PlanChoice>, planOn = false,
): PlanChoice {
  const place: Pick<PlanChoice, 'module' | 'plan'> = {
    module: planOn ? shown.plan?.module ?? null : null,
    plan: planOn && !shown.plan ? 'off' : null,
  }
  if ('asOf' in change && Object.keys(change).length === 1) return { ...current, ...place, ...change }
  return {
    ...place,
    asOf: current.asOf,
    currentProfile: current.currentProfile,
    gym: shown.gym?.id ?? 'any',
    exercises: shown.size.exercises_chosen ? shown.size.exercises : null,
    sets: shown.size.sets_chosen ? shown.size.sets : null,
    ...change,
  }
}

/** A new proposal with the profile in use, for the day of the shown one unless that day has passed. */
export function withCurrentProfile(
  current: PlanChoice, shown: WorkoutProposal, today: string, planOn = false,
): PlanChoice {
  const kept = withChoice(current, shown, { currentProfile: true }, planOn)
  return { ...kept, asOf: shown.as_of >= today ? shown.as_of : current.asOf }
}

/** The body that stores exactly the proposal on the page; another result is refused by the server. */
export function saveInput(proposal: WorkoutProposal, accept: boolean) {
  return {
    as_of: proposal.as_of,
    gym_id: proposal.gym?.id ?? null,
    exercises: proposal.size.exercises_chosen ? proposal.size.exercises : null,
    sets: proposal.size.sets_chosen ? proposal.size.sets : null,
    expected: proposal.items.map((item) => item.group.exercise_id),
    accept,
    ...(proposal.plan && { module: proposal.plan.module }),
  }
}

/** "3 sets × 5–8 reps · 82.5 kg". A missing load is said, never shown as body weight; `short` says it briefly. */
export function plannedLine(
  item: Pick<PlannedExercise, 'sets' | 'rep_low' | 'rep_high' | 'load_kg' | 'needs_own_load' | 'target_rir'>
    & { group: Pick<PlannedExercise['group'], 'loading_convention'>; target_reps?: number | null; above_range?: boolean },
  short = false,
): string {
  const load = item.needs_own_load
    ? (short ? copy.ownLoadShort : copy.ownLoad)(numberFormat.format(item.target_rir))
    : loadText(item.load_kg, item.group.loading_convention)
  return messages.progression.targetLine(messages.progression.sets(item.sets), repsText(item), load)
}

/** "Aim 6 reps per set · RIR 2", or null when the line above already says everything. */
export function plannedAim(item: PlannedExercise): string | null {
  if (item.needs_own_load && item.target_reps === null) return null
  return copy.aim(item.target_reps, numberFormat.format(item.target_rir))
}

function numberOf(reason: ProgressionReason, name: string): number {
  const value = reason.params[name]
  return typeof value === 'number' ? value : 0
}

function daysOf(reason: ProgressionReason): number | null {
  const value = reason.params.days_since
  return typeof value === 'number' ? value : null
}

function regionOf(reason: ProgressionReason): string {
  const slug = String(reason.params.region)
  return (labels.bodyRegion as Record<string, string>)[slug] ?? slug
}

function muscleOf(reason: ProgressionReason): string {
  return planLabels.muscle[reason.params.muscle as PlanMuscle] ?? String(reason.params.muscle)
}

/** "B Leg day", or only "B". */
export const moduleTitle = (label: string, name: string | null) => name ? `${label} ${name}` : label

/** What the owner has to see before the workout, whatever else is written about an exercise. */
export const isWarning = (reason: ProgressionReason) => reason.code === 'plan_discomfort' || reason.code === 'plan_not_here'

/** "Barbell Bench Press: 80 kg × 8, 8, 7 (Dec 14, 2026)": recorded, with nothing worked out. Warm-ups say nothing here. */
export function similarText(result: SimilarResult): string {
  const working = result.sets.filter((item) => item.set_type === 'working' || item.set_type === 'amrap')
  const sets = setsText(working.length ? working : result.sets, result.group.loading_convention)
  return copy.plan.similarResult(result.group.exercise_name, sets, formatDate(result.performed_on))
}

/** What a load that waits for more repetitions waits for. A lighter workout has another load and only says why its repetitions are above the range. */
function farText(reason: ProgressionReason, item?: PlanItem): string {
  if (reason.params.far_load_kg === undefined) return item?.above_range ? ` ${copy.reasons.above_range}` : ''
  if (item?.ordinary) return item.above_range ? ` ${copy.reasons.above_range}` : ''
  const params = Object.fromEntries(['load_kg', 'share', 'low', 'repetitions', 'estimated']
    .map((name) => [name, reason.params[`far_${name}`]]))
  return ` ${reasonText({ code: 'next_load_far', params }, item?.group.loading_convention ?? 'total')}`
}

/** After sessions of nothing but zeros. A lighter workout has another load, so it does not name this one. */
function zerosText(reason: ProgressionReason, item?: PlanItem): string {
  if (reason.params.zeros_from_kg === undefined || item?.ordinary) return ''
  const params = { from_kg: reason.params.zeros_from_kg, to_kg: reason.params.zeros_to_kg ?? null }
  return ` ${reasonText({ code: 'only_zeros', params }, item?.group.loading_convention ?? 'total')}`
}

/** Why an exercise is in the workout. `item` names the exercises that a reason of an own plan is about. */
export function planReasonText(reason: ProgressionReason, item?: PlanItem): string {
  const text = copy.reasons
  const sets = (name: string) => formatSets(numberOf(reason, name))
  switch (reason.code) {
    case 'plan_discomfort': {
      const other = item?.plan && reason.params.exercise_id !== item.group.exercise_id ? item.plan.planned_name : null
      return text.plan_discomfort(numberOf(reason, 'discomfort'), daysOf(reason), other)
    }
    case 'plan_not_here': return text.plan_not_here
    case 'plan_instead': return text.plan_instead(item?.plan?.planned_name ?? '', String(reason.params.why))
    case 'plan_trained_recently': return text.plan_trained_recently(regionOf(reason), daysOf(reason))
    case 'plan_sets_kept': return text.plan_sets_kept(numberOf(reason, 'sets'), numberOf(reason, 'suggested'))
    case 'plan_careful_start': return text.plan_careful_start(regionOf(reason), daysOf(reason), sets('target_rir'))
    case 'plan_muscle_kept': return text.plan_muscle_kept(muscleOf(reason))
    case 'plan_muscle_chosen': return text.plan_muscle_chosen(muscleOf(reason))
    case 'plan_start_load': return text.plan_start_load
    case 'plan_line_start': return text.plan_line_start(formatDate(String(reason.params.performed_on)))
    case 'plan_second_session': return text.plan_second_session(daysOf(reason)) + farText(reason, item)
    case 'direct_rotation': return text.direct_rotation(regionOf(reason).toLowerCase(), daysOf(reason))
    case 'region_untrained': return text.region_untrained(regionOf(reason), daysOf(reason))
    case 'careful_start': return text.careful_start(numberOf(reason, 'sets'), sets('target_rir'))
    case 'below_target': return text.below_target(regionOf(reason), sets('weekly_sets'), sets('weekly_target'))
    case 'spread': return text.spread(regionOf(reason), sets('weekly_sets'), sets('weekly_target'))
    case 'v03_target': {
      const action = labels.progressionAction[reason.params.action as ProgressionAction] ?? String(reason.params.action)
      const share = reason.params.large_step
      // A lighter workout has a lower load, so the step is not taken.
      const step = share === undefined || item?.ordinary ? '' : ` ${messages.progression.reasons.large_step(percentFormat.format(Number(share)))}`
      return text.v03_target(action) + step + zerosText(reason, item) + farText(reason, item)
    }
    case 'no_target_yet': return text.no_target_yet(numberOf(reason, 'sessions'), reason.params.why === 'no_repetitions')
    case 'no_history': return text.no_history
    case 'no_history_here': return text.no_history_here
    case 'in_previous_proposal': return text.in_previous_proposal
    default: return text.unknown(reason.code)
  }
}

/** A note on the whole workout: empty places, limits and what was left out. */
export function planNoteText(note: ProgressionReason): string {
  const text = copy.notes
  const why = () => text.why[String(note.params.why)] ?? String(note.params.why)
  const exercises = numberOf(note, 'exercises')
  switch (note.code) {
    case 'place_unfilled': {
      const slug = String(note.params.place)
      return text.place_unfilled((planLabels.place as Record<string, string>)[slug] ?? slug, why())
    }
    case 'rotation_passed': return text.rotation_passed(regionOf(note).toLowerCase(), why())
    case 'fewer_exercises': return text.fewer_exercises(exercises, numberOf(note, 'wanted'))
    case 'default_size': return text.default_size
    case 'left_out_discomfort': return text.left_out_discomfort(exercises)
    case 'left_out_trained_recently': return text.left_out_trained_recently(exercises)
    case 'left_out_repeated': return text.left_out_repeated(exercises)
    case 'no_substitute': return text.no_substitute(exercises)
    case 'plan_muscle_empty': return text.plan_muscle_empty(muscleOf(note))
    default: return copy.reasons.unknown(note.code)
  }
}

/** What differs from the last saved proposal; kept exercises are not listed. */
export function changeLines(changes: PlanChange[]): string[] {
  const text = copy.regenerated
  if (changes.length === 0) return []
  const lines = changes.flatMap((item) => {
    if (item.change === 'added') return [text.added(item.exercise_name)]
    if (item.change === 'removed') return [text.removed(item.exercise_name, text.why[item.why ?? 'replaced'] ?? String(item.why))]
    return []
  })
  return lines.length ? lines : [text.same]
}

/** "Dec 24, 2026 · Upper A: 3 trained, 1 substituted, 1 not trained. Also trained: Pull-Up." */
export function planOutcomeText(outcome: PlanOutcome): string {
  const text = copy.history
  const counts = text.counts(outcome.trained, outcome.substituted, outcome.not_trained)
  const line = `${text.line(formatDate(outcome.performed_on), outcome.workout_title)}: ${counts}.`
  return outcome.added.length ? `${line} ${text.added(outcome.added.join(', '))}` : line
}

export function itemOutcomeText(item: PlanItem): string | null {
  if (!item.outcome) return null
  return copy.history.item(planLabels.outcome[item.outcome], item.trained_instead)
}
