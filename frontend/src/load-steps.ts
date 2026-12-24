import type { Equipment, EquipmentType, LoadingConvention } from './types'

// The loads of the V0.3 rules when no device says otherwise. tests/test_load_steps.py compares them
// with the configuration of the API.
export const dumbbellLadder = [
  1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
  12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48, 50,
]
export const kettlebellLadder = [4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32, 36, 40, 44, 48]
export const defaultStep = 2.5

/** What one press of "+" or "−" may choose from, taken from the equipment of the exercise. */
export interface LoadSteps {
  type: EquipmentType
  increment: number | null
  loads: number[]
}

export function loadSteps(equipment: Equipment | null, exerciseType: EquipmentType): LoadSteps {
  return {
    type: equipment && equipment.equipment_type !== 'unknown' ? equipment.equipment_type : exerciseType,
    increment: equipment?.load_increment_kg ?? null,
    loads: equipment?.available_loads_kg ?? [],
  }
}

const rounded = (value: number) => Math.max(0, Math.round(value * 1000) / 1000)

/**
 * The next load up or down: from the list of the device, else by its increment, else from the usual
 * dumbbells or kettlebells, else by 2.5 kg. Null when there is none in that direction.
 */
export function nextLoad(
  value: number | null, direction: 1 | -1, steps: LoadSteps, convention: LoadingConvention,
): number | null {
  const current = value ?? 0
  if (direction < 0 && current <= 0) return null
  const fixed = steps.loads.length > 0
  const ladders: Partial<Record<EquipmentType, number[]>> = { dumbbell: dumbbellLadder, kettlebell: kettlebellLadder }
  // Added load and assistance are small plates or pins, not a row of dumbbells.
  const ladder = steps.increment === null && convention !== 'added' && convention !== 'assistance' ? ladders[steps.type] : undefined
  const list = fixed ? steps.loads : ladder
  if (list) {
    const found = direction > 0
      ? list.find((item) => item > current)
      : [...list].reverse().find((item) => item < current)
    if (found !== undefined) return found
    if (fixed) return null
    if (direction < 0) return null
    return rounded(current + list[list.length - 1] - list[list.length - 2])
  }
  return rounded(current + direction * (steps.increment ?? defaultStep))
}
