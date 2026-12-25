import { describe, expect, it } from 'vitest'
import { atGym, gymsOf, loadingDifference, savedGym, usedAt } from '../src/gym-equipment'
import type { Equipment, EquipmentHistory } from '../src/types'
import { emptySet, newExercise, withEquipment } from '../src/workout-draft'

function device(id: string, gym: string | null, changes: Partial<Equipment> = {}): Equipment {
  return {
    id, name: `Synthetic ${id}`, gym_id: gym, gym_name: gym && `Gym ${gym}`, manufacturer: null, model: null,
    equipment_type: 'machine', mechanical_ratio: null, load_increment_kg: null, available_loads_kg: [],
    loading_convention: 'per_side', execution: 'bilateral', ...changes,
  }
}

const press = newExercise({
  id: 'press', canonical_name: 'Synthetic press', aliases: [], loading_convention: 'total', execution: 'bilateral',
}, 'press')
const equipment = [device('a', 'north'), device('b', 'south'), device('c', 'south'), device('loose', null)]
const used = (...ids: string[]) => ids.map((equipment_id) => ({ equipment_id, last_used_on: '2026-11-05' }))
const group = {
  exercise_id: 'press', equipment_id: 'a', loading_convention: 'per_side', execution: 'bilateral', entries: 2, last_used_on: '2026-11-05',
} as const
const history: EquipmentHistory = {
  groups: [group],
  suggestions: [
    { exercise_id: 'press', gym_id: 'north', equipment_id: 'a', used: used('a') },
    { exercise_id: 'press', gym_id: 'south', equipment_id: null, used: used('c', 'b') },
  ],
}

describe('a gym for the workout', () => {
  it('lists the gyms that have equipment, by name', () => {
    expect(gymsOf([...equipment].reverse())).toEqual([{ id: 'north', name: 'Gym north' }, { id: 'south', name: 'Gym south' }])
    expect(gymsOf([device('loose', null)])).toEqual([])
  })

  it('reads the gym of a saved workout only when its equipment agrees', () => {
    expect(savedGym([{ equipment_id: 'b' }, { equipment_id: 'c' }, { equipment_id: null }], equipment)).toBe('south')
    expect(savedGym([{ equipment_id: 'a' }, { equipment_id: 'b' }], equipment)).toBeNull()
    expect(savedGym([{ equipment_id: null }, { equipment_id: 'loose' }], equipment)).toBeNull()
  })

  it('fills in what the server suggests, with its way of loading', () => {
    const suggested = atGym(press, 'north', history, equipment)
    expect(suggested).toMatchObject({ equipment_id: 'a', equipmentChoice: 'suggested', loading_convention: 'per_side' })
    // It follows the gym, and without a gym it goes together with its loading.
    expect(atGym(suggested, null, history, equipment)).toMatchObject({
      equipment_id: null, equipmentChoice: 'open', loading_convention: 'total',
    })
  })

  it('fills in nothing that the server does not suggest, or that would start a group', () => {
    const [north, south] = history.suggestions
    // The only equipment used there, but the exercise went on without equipment since.
    expect(atGym(press, 'north', { ...history, suggestions: [{ ...north, equipment_id: null }, south] }, equipment)).toBe(press)
    expect(atGym(press, 'north', { ...history, groups: [] }, equipment)).toBe(press)
    expect(atGym(press, 'north', { ...history, groups: [{ ...group, loading_convention: 'total' }] }, equipment)).toBe(press)
  })

  it('leaves several, none and an own choice to the user', () => {
    expect(atGym(press, 'south', history, equipment)).toBe(press)
    expect(usedAt(press, 'south', history.suggestions, equipment).map((item) => item.equipment.id)).toEqual(['c', 'b'])
    expect(usedAt({ exercise_id: 'other' }, 'south', history.suggestions, equipment)).toEqual([])
    expect(usedAt(press, null, history.suggestions, equipment)).toEqual([])
    for (const own of [withEquipment(press, equipment[1]), withEquipment(press, null)]) {
      expect(atGym(own, 'north', history, equipment)).toBe(own)
    }
  })

  it('fills in nothing when the sets were typed with another way of loading', () => {
    const typed = { ...press, sets: [{ ...emptySet(), weight_kg: '80', repetitions: '8' }] }
    expect(loadingDifference(press, equipment[0])).toBeNull()
    expect(loadingDifference(typed, equipment[0])).toEqual({ equipment: 'Per side', entered: 'Total load' })
    expect(loadingDifference(typed, device('d', null, { loading_convention: 'total', execution: 'unilateral' })))
      .toEqual({ equipment: 'Unilateral', entered: 'Bilateral' })
    // Unknown equipment says nothing against the loads.
    expect(loadingDifference(typed, device('d', null, { loading_convention: 'unknown', execution: 'unknown' }))).toBeNull()
    expect(atGym(typed, 'north', history, equipment)).toBe(typed)
    const same = equipment.map((item) => ({ ...item, loading_convention: 'total' as const }))
    const alike = { ...history, groups: [{ ...group, loading_convention: 'total' as const }] }
    expect(atGym(typed, 'north', alike, same)).toMatchObject({ equipment_id: 'a', equipmentChoice: 'suggested' })
  })
})
