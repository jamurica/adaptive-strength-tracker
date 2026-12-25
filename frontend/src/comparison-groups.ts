import { messages } from './messages'
import type { ComparisonGroupEntries, EquipmentHistory, Workout } from './types'

/*
 * Results are compared only within one group: the same exercise, equipment, loading and execution.
 * The choice of equipment decides about the group, so the forms say what it means before saving.
 */

export type GroupKey = Pick<ComparisonGroupEntries, 'exercise_id' | 'equipment_id' | 'loading_convention' | 'execution'>

const isSame = (a: GroupKey, b: GroupKey) => a.exercise_id === b.exercise_id && a.equipment_id === b.equipment_id
  && a.loading_convention === b.loading_convention && a.execution === b.execution

const total = (groups: ComparisonGroupEntries[]) => groups.reduce((sum, group) => sum + group.entries, 0)

/** The entries of exactly this group in the history. */
export function entriesIn(history: EquipmentHistory | null, key: GroupKey): number {
  return total(history?.groups.filter((group) => isSame(group, key)) ?? [])
}

/** The history without the finished workout that is being edited: its entries are not earlier ones. */
export function historyBeside(history: EquipmentHistory, workout: Workout | undefined): EquipmentHistory {
  if (workout?.status !== 'completed') return history
  const groups = history.groups.map((group) => ({
    ...group, entries: group.entries - workout.exercises.filter((entry) => isSame(entry, group)).length,
  }))
  return { ...history, groups: groups.filter((group) => group.entries > 0) }
}

export interface GroupNote {
  /** Nothing in the history belongs to this group yet. */
  starts: boolean
  text: string
}

/** What saving with this equipment and loading means for records and targets, or null when nothing is left behind. */
export function groupNote(history: EquipmentHistory | null, key: GroupKey): GroupNote | null {
  const others = history?.groups.filter((group) => group.exercise_id === key.exercise_id && !isSame(group, key)) ?? []
  const elsewhere = total(others)
  const unequipped = total(others.filter((group) => group.equipment_id === null))
  const here = entriesIn(history, key)
  if (!here) return elsewhere ? { starts: true, text: messages.comparison.starts(elsewhere, unequipped) } : null
  if (key.equipment_id === null || !unequipped) return null
  return { starts: false, text: messages.comparison.separate(here, unequipped) }
}
