import type { BodyRegion } from './body-shapes'
import { labels, locale, messages } from './messages'
import type {
  DataImportResult, DataTableResult, ProfilePreview, RangeInUse, RememberedName, SettingsRead, SettingsValues,
  TrainingProfile,
} from './types'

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
    lighter_load_percent: textOf(values.lighter_load_percent),
    lighter_sets_percent: textOf(values.lighter_sets_percent),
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
    lighter_load_percent: valueOf(draft.lighter_load_percent),
    lighter_sets_percent: valueOf(draft.lighter_sets_percent),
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

/** What an empty field gives and where it comes from: "Default: 10", "Profile Strength: 5". */
export function defaultText(settings: SettingsRead, field: keyof SettingsValues): string {
  const value = settings.inherited[field]
  if (value === null) return copy.workout.usualDefault
  switch (settings.inherited_from[field]) {
    case 'profile': return copy.profileValue(labels.trainingProfile[settings.profile.name], String(value))
    case 'environment': return copy.installationValue(String(value))
    default: return copy.defaultValue(String(value))
  }
}

/** The source of the value of a field as typed: the owner's, or what an empty field gives. */
export function sourceText(settings: SettingsRead, field: keyof SettingsValues, typed: string): string {
  const inherited = defaultText(settings, field)
  return valueOf(typed) === null ? inherited : copy.ownValue(inherited)
}

const weightFormat = new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 2 })

const shareFormat = new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: 1 })
export const formatShare = (value: number) => shareFormat.format(value)

/** The regions of a profile by weight, the heaviest first. */
export function weightGroups(profile: TrainingProfile): { weight: string; regions: string }[] {
  const groups = new Map<number, BodyRegion[]>()
  for (const { region, weight } of profile.weights) groups.set(weight, [...(groups.get(weight) ?? []), region])
  return [...groups].sort(([one], [other]) => other - one).map(([weight, regions]) => (
    { weight: weightFormat.format(weight), regions: regions.map((region) => labels.bodyRegion[region]).join(', ') }
  ))
}

const rangeText = ({ low, high }: { low: number; high: number }) => `${low}–${high}`

/** "5–8 → 3–6 reps" */
export const rangeChangeText = ({ now, then }: ProfilePreview['ranges'][number]) => (
  copy.profile.rangeChange(rangeText(now), rangeText(then))
)

/** "4 (profile)"; without a number the size follows the last workouts. */
export function valueText({ value, source }: ProfilePreview['values'][number]['now']): string {
  return `${value ?? copy.profile.usual} (${copy.profile.from[source]})`
}

export const sameWorkout = ({ workout_now: now, workout_then: then }: ProfilePreview) => JSON.stringify(now) === JSON.stringify(then)

export const rangeSourceText = (source: RangeInUse['source'], profile: SettingsRead['profile']['name']) => (
  source === 'profile' ? copy.ranges.fromProfile(labels.trainingProfile[profile]) : copy.ranges.source[source]
)

/** The remembered names whose own text or exercise contains every typed word. */
export function namesMatching(names: RememberedName[], query: string): RememberedName[] {
  const words = query.toLocaleLowerCase().split(/\s+/).filter(Boolean)
  return names.filter((name) => {
    const text = `${name.name} ${name.exercise.name}`.toLocaleLowerCase()
    return words.every((word) => text.includes(word))
  })
}

export type DataLine = DataTableResult & { label: string }

/**
 * The lines of an import that say something to the owner. Parts of other lines, such as the
 * readiness of a workout, are left out, and so is what the file does not hold.
 */
export function dataLines(result: DataImportResult): DataLine[] {
  const labels: Record<string, string> = copy.data.tables
  const found = new Map(result.tables.map((item) => [item.table, item]))
  return Object.entries(labels).flatMap(([table, label]) => {
    const item = found.get(table)
    return item && item.rows > 0 ? [{ ...item, label }] : []
  })
}

/** Every added row counts, also of a table without a line. */
export const addedRows = (result: DataImportResult) => result.tables.reduce((sum, item) => sum + item.added, 0)
