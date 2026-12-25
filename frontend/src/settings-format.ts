import { messages } from './messages'
import type { RememberedName, SettingsRead, SettingsValues } from './types'

const copy = messages.settings

/** The fields as typed. An empty one is not set and follows the default. */
export type SettingsDraft = Record<keyof SettingsValues, string>

const textOf = (value: number | null) => value === null ? '' : String(value)

export function settingsDraft(values: SettingsValues): SettingsDraft {
  return {
    muscle_map_moderate_from: textOf(values.muscle_map_moderate_from),
    muscle_map_high_above: textOf(values.muscle_map_high_above),
    body_mass_max_age_days: textOf(values.body_mass_max_age_days),
    default_exercises: textOf(values.default_exercises),
    default_sets: textOf(values.default_sets),
  }
}

const valueOf = (text: string) => text.trim() === '' ? null : Number(text)

export function settingsInput(draft: SettingsDraft): SettingsValues {
  return {
    muscle_map_moderate_from: valueOf(draft.muscle_map_moderate_from),
    muscle_map_high_above: valueOf(draft.muscle_map_high_above),
    body_mass_max_age_days: valueOf(draft.body_mass_max_age_days),
    default_exercises: valueOf(draft.default_exercises),
    default_sets: valueOf(draft.default_sets),
  }
}

export const sameDraft = (one: SettingsDraft, other: SettingsDraft) => (
  JSON.stringify(settingsInput(one)) === JSON.stringify(settingsInput(other))
)

/** What is wrong with the two limits of the map, or null. The server checks the same. */
export function limitsProblem(values: SettingsValues): string | null {
  const { muscle_map_moderate_from: from, muscle_map_high_above: above } = values
  if ((from === null) !== (above === null)) return copy.map.pair
  return from !== null && above !== null && above < from ? copy.map.order : null
}

/** "Default: 10", also beside an own value, so it is clear what an empty field gives. */
export function defaultText(settings: SettingsRead, field: keyof SettingsValues): string {
  const value = settings.installation[field]
  return value === null ? copy.workout.usualDefault : copy.defaultValue(String(value))
}

/** The remembered names whose own text or exercise contains every typed word. */
export function namesMatching(names: RememberedName[], query: string): RememberedName[] {
  const words = query.toLocaleLowerCase().split(/\s+/).filter(Boolean)
  return names.filter((name) => {
    const text = `${name.name} ${name.exercise.name}`.toLocaleLowerCase()
    return words.every((word) => text.includes(word))
  })
}
