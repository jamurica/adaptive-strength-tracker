import { entriesIn } from './comparison-groups'
import { labels } from './messages'
import type { Equipment, EquipmentHistory, EquipmentSuggestion } from './types'
import { loadingWith, withEquipment } from './workout-draft'
import type { ExerciseDraft } from './workout-draft'

/*
 * The gym is chosen once for a workout and only helps to find the equipment; it is not stored. The
 * server says what can be filled in (`ast_app.equipment`, the same rule as in the notebook import): the
 * only equipment used for the exercise at that gym, when that goes on with a comparison group. Several
 * are a question.
 */

export interface GymOption {
  id: string
  name: string
}

/** The gyms that have equipment. Another one could not help. */
export function gymsOf(equipment: Equipment[]): GymOption[] {
  const gyms = new Map<string, string>()
  for (const item of equipment) if (item.gym_id !== null) gyms.set(item.gym_id, item.gym_name ?? '')
  return [...gyms].map(([id, name]) => ({ id, name })).sort((a, b) => a.name.localeCompare(b.name))
}

/** The gym of a saved workout, as its equipment tells it. Equipment of two gyms tells none. */
export function savedGym(exercises: Pick<ExerciseDraft, 'equipment_id'>[], equipment: Equipment[]): string | null {
  const used = new Set(exercises.map((exercise) => exercise.equipment_id))
  const gyms = new Set(equipment.filter((item) => used.has(item.id) && item.gym_id !== null).map((item) => item.gym_id))
  return gyms.size === 1 ? [...gyms][0] : null
}

export interface UsedEquipment {
  equipment: Equipment
  last_used_on: string
}

/** What was used for the exercise at the gym, the last used first. */
export function usedAt(
  exercise: Pick<ExerciseDraft, 'exercise_id'>, gym: string | null, suggestions: EquipmentSuggestion[], equipment: Equipment[],
): UsedEquipment[] {
  const found = suggestions.find((item) => item.gym_id === gym && item.exercise_id === exercise.exercise_id)
  return (found?.used ?? []).flatMap(({ equipment_id, last_used_on }) => {
    const item = equipment.find((device) => device.id === equipment_id)
    return item ? [{ equipment: item, last_used_on }] : []
  })
}

/** How this equipment is used and how the sets of the exercise were typed, or null when that is the same. */
export function loadingDifference(exercise: ExerciseDraft, equipment: Equipment): { equipment: string; entered: string } | null {
  if (!exercise.sets.length) return null
  const { loading_convention, execution } = loadingWith(exercise, equipment)
  if (loading_convention !== exercise.loading_convention) {
    return { equipment: labels.convention[loading_convention], entered: labels.convention[exercise.loading_convention] }
  }
  if (execution !== exercise.execution) return { equipment: labels.execution[execution], entered: labels.execution[exercise.execution] }
  return null
}

/** The exercise at another gym: a suggestion follows the gym, the user's own choice stays. */
export function atGym(
  exercise: ExerciseDraft, gym: string | null, history: EquipmentHistory, equipment: Equipment[],
): ExerciseDraft {
  if (exercise.equipmentChoice === 'own') return exercise
  const suggestion = history.suggestions.find((item) => item.gym_id === gym && item.exercise_id === exercise.exercise_id)
  const device = equipment.find((item) => item.id === suggestion?.equipment_id)
  if (device && !loadingDifference(exercise, device)) {
    const filled = withEquipment(exercise, device)
    // A draft can have its own loading, which the server does not know.
    if (entriesIn(history, filled)) return { ...filled, equipmentChoice: 'suggested' }
  }
  return exercise.equipmentChoice === 'open' ? exercise : { ...withEquipment(exercise, null), equipmentChoice: 'open' }
}
