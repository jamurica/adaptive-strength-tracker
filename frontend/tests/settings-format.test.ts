import { describe, expect, it } from 'vitest'
import { messages } from '../src/messages'
import { defaultText, limitsProblem, namesMatching, sameDraft, settingsDraft, settingsInput } from '../src/settings-format'
import type { RememberedName, SettingsRead, SettingsValues } from '../src/types'

const unset: SettingsValues = {
  muscle_map_moderate_from: null, muscle_map_high_above: null, body_mass_max_age_days: null,
  default_exercises: null, default_sets: null,
}
const settings: SettingsRead = {
  own: { ...unset, body_mass_max_age_days: 0 },
  installation: { ...unset, muscle_map_moderate_from: 7.5, muscle_map_high_above: 20, body_mass_max_age_days: 30 },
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
    expect(defaultText({ ...settings, installation: { ...settings.installation, default_sets: 3 } }, 'default_sets')).toBe('Default: 3')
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
