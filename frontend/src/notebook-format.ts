import type { GymOption } from './gym-equipment'
import { messages } from './messages'
import { loadText } from './notation-format'
import type {
  LoadingConvention, NotebookCardioChoice, NotebookCardioPreview, NotebookEquipmentChoice, NotebookEquipmentGroup, NotebookExercisePreview, NotebookInput,
  NotebookName, NotebookNameChoice, NotebookPreview, NotebookWorkoutChoice, NotebookWorkoutPreview, ParsedSet, Readiness,
} from './types'

const copy = messages.notebook

/** The select value that asks for a new provisional exercise. */
export const NEW_EXERCISE = '__new'

/** The user's choices in the preview, keyed so that a new preview of the same text keeps them. */
export interface NotebookChoices {
  /** The gym of the workouts whose date line names none. */
  gym_id: string | null
  names: Record<string, NotebookNameChoice>
  equipment: Record<string, NotebookEquipmentChoice>
  workouts: Record<number, NotebookWorkoutChoice>
  cardio: Record<number, NotebookCardioChoice>
}

export function noChoices(): NotebookChoices {
  return { gym_id: null, names: {}, equipment: {}, workouts: {}, cardio: {} }
}

export function groupKey(group: Pick<NotebookEquipmentGroup, 'key' | 'gym'>): string {
  return `${group.key}\u0000${group.gym ?? ''}`
}

/** A four-digit year that the API accepts. */
export function validYear(year: string): boolean {
  const number = Number(year)
  return /^\d{4}$/.test(year.trim()) && number >= 1900 && number <= 2100
}

/** The request of both the preview and the import, or null while there is nothing to read. */
export function requestBody(text: string, year: string, today: string, choices: NotebookChoices): NotebookInput | null {
  if (!text.trim() || !validYear(year)) return null
  return {
    text,
    year: Number(year),
    today,
    gym_id: choices.gym_id,
    names: Object.values(choices.names),
    equipment: Object.values(choices.equipment),
    // A title being typed may be blank for a moment; the server keeps the default title then.
    workouts: Object.values(choices.workouts).map(({ title, ...rest }) => title?.trim() ? { ...rest, title } : rest),
    cardio: Object.values(choices.cardio),
  }
}

/** A new choice for a name: '' keeps the match, NEW_EXERCISE asks for a new exercise, else an ID. */
export function chooseName(choices: NotebookChoices, name: NotebookName, value: string): NotebookChoices {
  const names = { ...choices.names }
  if (value === '') delete names[name.key]
  else if (value === NEW_EXERCISE) names[name.key] = { name: name.key, new: true, remember: false }
  else names[name.key] = { name: name.key, exercise_id: value, remember: choices.names[name.key]?.remember ?? true }
  return { ...choices, names }
}

export function rememberName(choices: NotebookChoices, name: NotebookName, remember: boolean): NotebookChoices {
  const current = choices.names[name.key]
  if (!current?.exercise_id) return choices
  return { ...choices, names: { ...choices.names, [name.key]: { ...current, remember } } }
}

export function nameValue(choice: NotebookNameChoice | undefined): string {
  if (choice?.new) return NEW_EXERCISE
  return choice?.exercise_id ?? ''
}

export function chooseEquipment(
  choices: NotebookChoices,
  group: NotebookEquipmentGroup,
  change: Omit<NotebookEquipmentChoice, 'name' | 'gym'>,
): NotebookChoices {
  const key = groupKey(group)
  const current = choices.equipment[key] ?? { name: group.key, gym: group.gym }
  return { ...choices, equipment: { ...choices.equipment, [key]: { ...current, ...change } } }
}

export function chooseWorkout(
  choices: NotebookChoices,
  index: number,
  change: Omit<NotebookWorkoutChoice, 'index'>,
): NotebookChoices {
  const current = choices.workouts[index] ?? { index }
  return { ...choices, workouts: { ...choices.workouts, [index]: { ...current, ...change } } }
}

export function chooseCardio(
  choices: NotebookChoices, index: number, change: Omit<NotebookCardioChoice, 'index'>,
): NotebookChoices {
  const current = choices.cardio[index] ?? { index }
  return { ...choices, cardio: { ...choices.cardio, [index]: { ...current, ...change } } }
}

/** The values shown for a cardio line: the user's, before the next preview confirms them, else what was read. */
export function cardioValues(entry: NotebookCardioPreview, choices: NotebookChoices) {
  const choice = choices.cardio[entry.index]
  return {
    kind: choice?.kind ?? entry.kind,
    duration_s: choice?.duration_s !== undefined ? choice.duration_s : entry.duration_s,
    distance_m: choice?.distance_m !== undefined ? choice.distance_m : entry.distance_m,
  }
}

/** The user's own equipment goes with its workouts to another gym, as in the workout form. */
function carryEquipment(choices: NotebookChoices, workouts: NotebookWorkoutPreview[], gym: GymOption | null): NotebookChoices {
  const equipment = { ...choices.equipment }
  for (const workout of workouts) {
    for (const { key } of workout.exercises) {
      const own = choices.equipment[groupKey({ key, gym: workout.gym })]
      const target = groupKey({ key, gym: gym?.name ?? null })
      if (own && !(target in equipment)) equipment[target] = { ...own, gym: gym?.name ?? null }
    }
  }
  return { ...choices, equipment }
}

/** The gym of every workout that has none on its date line and no choice of its own. */
export function chooseGym(choices: NotebookChoices, workouts: NotebookWorkoutPreview[], gym: GymOption | null): NotebookChoices {
  const moved = workouts.filter((workout) => !workout.written_gym && choices.workouts[workout.index]?.gym_id === undefined)
  return { ...carryEquipment(choices, moved, gym), gym_id: gym?.id ?? null }
}

/** The gym of one workout. Null is a choice too: no gym. */
export function chooseWorkoutGym(choices: NotebookChoices, workout: NotebookWorkoutPreview, gym: GymOption | null): NotebookChoices {
  return chooseWorkout(carryEquipment(choices, [workout], gym), workout.index, { gym_id: gym?.id ?? null })
}

/**
 * After an import without an answer the workouts may be stored already. A tick made before that must not
 * import them again, so the next preview decides, and it leaves out what the history has.
 */
export function withoutTicks(choices: NotebookChoices): NotebookChoices {
  const withoutTick = <Choice extends { include?: boolean }>(kept: Record<number, Choice>) =>
    Object.fromEntries(Object.entries(kept).map(([index, choice]) => {
      const { include, ...rest } = choice
      return [index, include === false ? choice : rest]
    })) as Record<number, Choice>
  return { ...choices, workouts: withoutTick(choices.workouts), cardio: withoutTick(choices.cardio) }
}

/** A set in canonical words, as in the notation guide: 80 kg × 8 · RIR 1 · failure · drop · note “belt”. */
export function setText(set: ParsedSet, convention: LoadingConvention): string {
  const parts = [copy.times(loadText(set.weight_kg, convention), set.repetitions)]
  if (set.rir !== null) parts.push(copy.rir(set.rir))
  if (set.muscular_failure) parts.push(copy.failure)
  if (set.set_type === 'drop') parts.push(copy.drop)
  if (set.notes) parts.push(copy.note(set.notes))
  return parts.join(' · ')
}

/** The values of the readiness line: sleep 7.5 h · energy 3 · soreness 2. Only what was written. */
export function readinessText(readiness: Readiness): string {
  const { sleep_hours: sleep, energy, soreness } = readiness
  return [
    sleep !== null && copy.sleep(sleep), energy !== null && copy.energy(energy), soreness !== null && copy.soreness(soreness),
  ].filter(Boolean).join(' · ')
}

/** The exercise an entry will be stored as, or why it has none yet. */
export function exerciseText(exercise: NotebookExercisePreview, name: NotebookName | undefined): string {
  if (exercise.exercise_name) return exercise.exercise_name
  if (name?.new) return copy.newPending(name.name)
  return copy.unresolvedExercise
}

/** The lines of the preview status: what was found, then what blocks the import or that it is ready. */
export function statusLines(preview: NotebookPreview): string[] {
  const { summary } = preview
  const lines = [copy.summary(summary.workouts, summary.included, summary.exercises, summary.sets)]
  if (summary.cardio) lines.push(copy.cardio.summary(summary.cardio, summary.cardio_included))
  const { errors, unresolved_names: names, equipment_questions: equipment, cardio_questions: cardio } = summary
  if (errors || names || equipment || cardio) lines.push(copy.blocking(errors, names, equipment, cardio))
  else if (summary.included + summary.cardio_included === 0) lines.push(copy.nothingIncluded)
  else lines.push(copy.ready)
  if (summary.same_date) lines.push(copy.sameDateSummary(summary.same_date))
  if (summary.warnings) lines.push(copy.warnings(summary.warnings))
  return lines
}

/** What the status says before any preview: no text, or a year the dates cannot be read with. */
export function inputStatus(text: string, year: string): string | null {
  if (!text.trim()) return copy.empty
  if (!validYear(year)) return copy.invalidYear
  return null
}

/** The equipment, convention and execution shown for a group: the user's choice, else the preview's. */
export function groupValues(group: NotebookEquipmentGroup, choices: NotebookChoices) {
  const choice = choices.equipment[groupKey(group)]
  return {
    equipment_id: choice && 'equipment_id' in choice ? choice.equipment_id ?? null : group.equipment_id,
    /** Several were used at the gym, and the user has not said which one it was. */
    asking: group.ask && !(choice && 'equipment_id' in choice),
    /** The user has said which equipment it was, or that it was none. */
    chosen: Boolean(choice && 'equipment_id' in choice),
    loading_convention: choice?.loading_convention ?? group.loading_convention,
    execution: choice?.execution ?? group.execution,
  }
}
