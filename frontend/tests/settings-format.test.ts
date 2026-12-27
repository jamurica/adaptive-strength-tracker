import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import {
  addedRows, dataLines, defaultText, limitsProblem, namesMatching, rangeChangeText, rangeSourceText, sameDraft, sameWorkout,
  settingsDraft, settingsInput, sourceText, valueText, weightGroups,
} from '../src/settings-format'
import type { DataImportResult, ProfilePreview, RememberedName, SettingsRead, SettingsValues, TrainingProfile } from '../src/types'

const unset: SettingsValues = {
  muscle_map_moderate_from: null, muscle_map_high_above: null, body_mass_max_age_days: null,
  default_exercises: null, default_sets: null, lighter_load_percent: null, lighter_sets_percent: null,
}
const settings: SettingsRead = {
  own: { ...unset, body_mass_max_age_days: 0 },
  inherited: { ...unset, muscle_map_moderate_from: 7.5, muscle_map_high_above: 20, body_mass_max_age_days: 30 },
  inherited_from: {
    muscle_map_moderate_from: 'default', muscle_map_high_above: 'default', body_mass_max_age_days: 'default',
    default_exercises: 'recent_workouts', default_sets: 'recent_workouts',
    lighter_load_percent: 'default', lighter_sets_percent: 'default',
  },
  profile: { name: 'hybrid', source: 'default' },
  profiles: [],
  updated_at: null,
}

describe('settings', () => {
  it('keeps an empty field apart from a zero', () => {
    const draft = settingsDraft(settings.own)
    expect(draft).toMatchObject({ body_mass_max_age_days: '0', default_sets: '' })
    expect(settingsInput(draft)).toEqual(settings.own)
    expect(settingsInput({ ...draft, body_mass_max_age_days: ' ' })).toEqual(unset)
  })

  it('sees a change of a value, not of how it is typed', () => {
    const draft = settingsDraft({ ...unset, muscle_map_moderate_from: 5 })
    expect(sameDraft(draft, { ...draft, muscle_map_moderate_from: '5.0' })).toBe(true)
    expect(sameDraft(draft, { ...draft, muscle_map_moderate_from: '' })).toBe(false)
  })

  it('needs both limits of the map in the right order', () => {
    const limits = (from: number | null, above: number | null) => (
      limitsProblem({ ...unset, muscle_map_moderate_from: from, muscle_map_high_above: above })
    )
    expect([limits(null, null), limits(5, 5), limits(5, 9)]).toEqual([null, null, null])
    expect([limits(5, null), limits(null, 5)]).toEqual([messages.settings.map.pair, messages.settings.map.pair])
    expect(limits(9, 5)).toBe(messages.settings.map.order)
  })

  it('says what an empty field gives', () => {
    expect(defaultText(settings, 'muscle_map_moderate_from')).toBe('Default: 7.5')
    expect(defaultText(settings, 'body_mass_max_age_days')).toBe('Default: 30')
    expect(defaultText(settings, 'default_sets')).toBe('Usual, from your last workouts')
  })

  it('names the source of every value', () => {
    const strength: SettingsRead = {
      ...settings,
      profile: { name: 'strength', source: 'own' },
      inherited: { ...settings.inherited, default_sets: 4, default_exercises: 6 },
      inherited_from: { ...settings.inherited_from, default_sets: 'profile', default_exercises: 'environment' },
    }
    expect(defaultText(strength, 'default_sets')).toBe('Profile Strength: 4')
    expect(defaultText(strength, 'default_exercises')).toBe('Set for this installation: 6')
    expect(sourceText(strength, 'default_sets', '')).toBe('Profile Strength: 4')
    expect(sourceText(strength, 'default_sets', '3')).toBe('Your value, in place of “Profile Strength: 4”')
    // A zero is a value.
    expect(sourceText(strength, 'body_mass_max_age_days', '0')).toBe('Your value, in place of “Default: 30”')
    expect(rangeSourceText('own', 'strength')).toBe('Your range')
    expect(rangeSourceText('profile', 'strength')).toBe('Profile Strength')
    expect(rangeSourceText('default', 'strength')).toBe('Default')
  })
})

describe('training profiles', () => {
  it('groups the regions by weight, the heaviest first', () => {
    const profile: TrainingProfile = {
      name: 'strength', version: 'strength-v2', sets: 4, map_limits: [5, 10], low: 8, high: 10, ranges: [], max_rise: 0.05,
      weights: [
        { region: 'forearms', weight: 0.25 }, { region: 'chest', weight: 1 }, { region: 'biceps', weight: 0.5 },
        { region: 'lats', weight: 1 },
      ],
    }
    expect(weightGroups(profile)).toEqual([
      { weight: '1.0', regions: 'Chest, Lats' }, { weight: '0.5', regions: 'Biceps' }, { weight: '0.25', regions: 'Forearms' },
    ])
  })

  it('shows a change with both values and their source', () => {
    expect(valueText({ value: null, source: 'recent_workouts' })).toBe('Usual (from your last workouts)')
    expect(valueText({ value: 4, source: 'profile' })).toBe('4 (profile)')
    const change: ProfilePreview['ranges'][number] = {
      exercise_id: 'bench', exercise_name: 'Barbell Bench Press', now: { low: 5, high: 8 }, then: { low: 3, high: 6 },
    }
    expect(rangeChangeText(change)).toBe('5–8 → 3–6 reps')
  })

  it('sees a workout with other sets as another workout', () => {
    const one = { exercise_name: 'Barbell Bench Press', sets: 3 }
    const preview = { workout_now: [one], workout_then: [{ ...one }] } as ProfilePreview
    const other = { ...preview, workout_then: [{ ...one, sets: 4 }] } as ProfilePreview
    expect([sameWorkout(preview), sameWorkout(other)]).toEqual([true, false])
  })

  it('names what stays only when there is something', () => {
    const copy = messages.settings.profile
    expect(copy.staysSaved(0, 0)).toBeNull()
    expect(copy.staysSaved(1, 1)).toBe(
      'Also unchanged: 1 saved target and the workout that waits on Next workout, as they were saved.',
    )
  })
})

describe('remembered names', () => {
  const named = (name: string, exercise: string): RememberedName => (
    { id: name, name, exercise: { id: exercise, name: exercise }, catalog_exercise: null, updated_at: '' }
  )
  const names = [named('Synthetic press', 'Barbell Bench Press'), named('Synthetic row', 'Seated Cable Row')]
  const found = (query: string) => namesMatching(names, query).map((item) => item.name)

  it('finds by the name and by the exercise, in any order of words', () => {
    expect(found('')).toHaveLength(2)
    expect(found('  BENCH synth ')).toEqual(['Synthetic press'])
    expect(found('cable')).toEqual(['Synthetic row'])
    expect(found('cable press')).toEqual([])
  })
})

describe('the file with everything', () => {
  const result: DataImportResult = {
    exported_at: '2026-12-25T10:00:00Z',
    other_names: [],
    other_muscles: [],
    tables: [
      { table: 'exercises', rows: 3, added: 0, present: 3, different: 0 },
      { table: 'gyms', rows: 0, added: 0, present: 0, different: 0 },
      { table: 'workouts', rows: 3, added: 1, present: 1, different: 1 },
      { table: 'readiness_logs', rows: 1, added: 1, present: 0, different: 0 },
      { table: 'a_later_table', rows: 1, added: 1, present: 0, different: 0 },
    ],
  }

  it('shows what the owner knows and leaves out empty lines and parts', () => {
    expect(dataLines(result).map((line) => [line.label, line.rows, line.added, line.different])).toEqual([
      ['Workouts', 3, 1, 1], ['Exercises of the library', 3, 0, 0],
    ])
  })

  it('counts every added row, also one without a line', () => {
    expect(addedRows(result)).toBe(3)
  })
})
