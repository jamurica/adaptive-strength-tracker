import { formatDate } from './dates'
import { labels, locale, messages, planLabels } from './messages'
import { loadText } from './progression-format'
import type {
  PlanChange, PlanItem, PlannedExercise, PlanOutcome, ProgressionAction, ProgressionReason, WorkoutProposal,
} from './types'

const copy = messages.planning
const numberFormat = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })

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
}

export const noChoice: PlanChoice = { asOf: null, gym: null, exercises: null, sets: null, currentProfile: false }

export function nextWorkoutPath(choice: PlanChoice): string {
  const query = new URLSearchParams()
  if (choice.asOf) query.set('as_of', choice.asOf)
  if (choice.gym) query.set('gym', choice.gym)
  if (choice.exercises !== null) query.set('exercises', String(choice.exercises))
  if (choice.sets !== null) query.set('sets', String(choice.sets))
  if (choice.currentProfile) query.set('profile', 'current')
  const text = query.toString()
  return `/planning/next-workout${text ? `?${text}` : ''}`
}

/**
 * One changed control keeps the others as they are on the page. Without this, a new gym would drop
 * the size that a saved proposal brought with it.
 */
export function withChoice(current: PlanChoice, shown: WorkoutProposal, change: Partial<PlanChoice>): PlanChoice {
  if ('asOf' in change && Object.keys(change).length === 1) return { ...current, ...change }
  return {
    asOf: current.asOf,
    currentProfile: current.currentProfile,
    gym: shown.gym?.id ?? 'any',
    exercises: shown.size.exercises_chosen ? shown.size.exercises : null,
    sets: shown.size.sets_chosen ? shown.size.sets : null,
    ...change,
  }
}

/** A new proposal with the profile in use, for the day of the shown one unless that day has passed. */
export function withCurrentProfile(current: PlanChoice, shown: WorkoutProposal, today: string): PlanChoice {
  const kept = withChoice(current, shown, { currentProfile: true })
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
  }
}

/** "3 sets × 5–8 reps · 82.5 kg". A missing load is said, never shown as body weight; `short` says it briefly. */
export function plannedLine(
  item: Pick<PlannedExercise, 'sets' | 'rep_low' | 'rep_high' | 'load_kg' | 'needs_own_load' | 'target_rir'>
    & { group: Pick<PlannedExercise['group'], 'loading_convention'> },
  short = false,
): string {
  const load = item.needs_own_load
    ? (short ? copy.ownLoadShort : copy.ownLoad)(numberFormat.format(item.target_rir))
    : loadText(item.load_kg, item.group.loading_convention)
  return copy.line(messages.progression.sets(item.sets), item.rep_low, item.rep_high, load)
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

/** Why an exercise is in the workout. */
export function planReasonText(reason: ProgressionReason): string {
  const text = copy.reasons
  const sets = (name: string) => formatSets(numberOf(reason, name))
  switch (reason.code) {
    case 'direct_rotation': return text.direct_rotation(regionOf(reason).toLowerCase(), daysOf(reason))
    case 'region_untrained': return text.region_untrained(regionOf(reason), daysOf(reason))
    case 'careful_start': return text.careful_start(numberOf(reason, 'sets'), sets('target_rir'))
    case 'below_target': return text.below_target(regionOf(reason), sets('weekly_sets'), sets('weekly_target'))
    case 'spread': return text.spread(regionOf(reason), sets('weekly_sets'), sets('weekly_target'))
    case 'v03_target':
      return text.v03_target(labels.progressionAction[reason.params.action as ProgressionAction] ?? String(reason.params.action))
    case 'no_target_yet': return text.no_target_yet(numberOf(reason, 'sessions'))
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
